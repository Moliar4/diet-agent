"""体检报告 OCR 识别服务。

支持两种识别通路：
1. PaddleOCR（本地开源，开箱即用，需 pip install paddlepaddle paddleocr）
2. 云厂商医疗检验单识别 API（可选，通过 OCR_CLOUD_API_KEY 配置）

核心职责：
- 对上传的图片/PDF 做文字识别
- 从识别文本中提取结构化检验指标（血糖、总胆固醇、尿酸等）
- 对无法识别的输入（CT/核磁影像、字迹模糊的图）返回明确的错误提示

防呆设计：
- 图片类型检测：CT/核磁/X光等影像类图片直接拒绝
- 指标匹配率检测：识别到文字但未匹配到任何常规检验指标时给出兜底提示
"""

import base64
import io
import logging
import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional

import httpx

from .config import settings

logger = logging.getLogger(__name__)


# ------------------------------------------------------------------
# 图片类型检测
# ------------------------------------------------------------------

# CT/核磁/X光等影像类图片的典型关键词（出现在 OCR 文本或文件名中）
IMAGING_KEYWORDS = [
    "CT", "MRI", "核磁", "X光", "X-ray", "DR", "PET", "超声", "B超",
    "影像", "放射", "断层", "扫描", "DICOM", "PACS",
    "头颅", "胸部", "腰椎", "关节", "骨骼",
]

# 检验单中应出现的典型指标关键词（用于判断是否为有效检验单）
LAB_REPORT_KEYWORDS = [
    "血糖", "葡萄糖", "胆固醇", "甘油三酯", "尿酸", "血压", "收缩压", "舒张压",
    "血红蛋白", "白细胞", "红细胞", "肝功能", "肾功能", "ALT", "AST",
    "肌酐", "尿素", "血常规", "生化", "检验", "参考值", "mmol", "μmol",
    "glucose", "cholesterol", "uric", "hemoglobin",
]


class OcrStatus(str, Enum):
    """OCR 识别结果状态。"""
    SUCCESS = "success"               # 成功提取到指标
    NO_INDICATORS = "no_indicators"   # 识别到文字但未匹配到检验指标
    IMAGING_DETECTED = "imaging"      # 检测到 CT/核磁等影像类内容
    LOW_CONFIDENCE = "low_confidence" # 文字识别置信度过低
    OCR_FAILED = "ocr_failed"         # OCR 引擎调用失败
    UNSUPPORTED = "unsupported"       # 不支持的文件类型


@dataclass
class OcrResult:
    """OCR 识别结果。"""
    status: OcrStatus
    text: str = ""                         # 全部识别文本
    extracted: dict = None                 # 提取到的结构化指标
    confidence: float = 0.0                # 平均置信度（0-1）
    error_message: str = ""                # 给前端的提示文案
    engine: str = ""                       # 使用的引擎名称

    def to_dict(self) -> dict:
        return {
            "status": self.status.value,
            "extracted": self.extracted or {},
            "confidence": round(self.confidence, 3),
            "error_message": self.error_message,
            "engine": self.engine,
            "recognized_text_preview": self.text[:200] if self.text else "",
        }


# ------------------------------------------------------------------
# 检验指标提取规则
# ------------------------------------------------------------------

# 结构化指标正则：字段名 -> (数据库字段, 正则, 类型转换)
INDICATOR_PATTERNS: dict[str, tuple[str, str, type]] = {
    r"(?:空腹血糖|血糖|葡萄糖|GLU)[^\d]{0,15}(\d{1,2}(?:\.\d+)?)": (
        "fasting_glucose", "空腹血糖", float,
    ),
    r"(?:餐后血糖|餐后2小时血糖|PBG)[^\d]{0,15}(\d{1,2}(?:\.\d+)?)": (
        "postprandial_glucose", "餐后血糖", float,
    ),
    r"(?:总胆固醇|胆固醇|TC|CHOL)[^\d]{0,15}(\d{1,2}(?:\.\d+)?)": (
        "total_cholesterol", "总胆固醇", float,
    ),
    r"(?:甘油三酯|TG|TRIG)[^\d]{0,15}(\d{1,2}(?:\.\d+)?)": (
        "triglycerides", "甘油三酯", float,
    ),
    r"(?:高密度脂蛋白|HDL|HDL-C)[^\d]{0,15}(\d{1,2}(?:\.\d+)?)": (
        "hdl_cholesterol", "HDL胆固醇", float,
    ),
    r"(?:低密度脂蛋白|LDL|LDL-C)[^\d]{0,15}(\d{1,2}(?:\.\d+)?)": (
        "ldl_cholesterol", "LDL胆固醇", float,
    ),
    r"收缩压[^\d]{0,15}(\d{2,3})": (
        "systolic_bp", "收缩压", int,
    ),
    r"舒张压[^\d]{0,15}(\d{2,3})": (
        "diastolic_bp", "舒张压", int,
    ),
    r"(?:尿酸|UA|URIC)[^\d]{0,15}(\d{2,4}(?:\.\d+)?)": (
        "uric_acid", "尿酸", float,
    ),
    r"(?:肌酐|CR|CREAT)[^\d]{0,15}(\d{2,4}(?:\.\d+)?)": (
        "creatinine", "肌酐", float,
    ),
    r"(?:尿素氮|尿素|BUN|UREA)[^\d]{0,15}(\d{1,2}(?:\.\d+)?)": (
        "bun", "尿素氮", float,
    ),
    r"(?:谷丙转氨酶|ALT|SGPT)[^\d]{0,15}(\d{1,3}(?:\.\d+)?)": (
        "alt", "谷丙转氨酶", float,
    ),
    r"(?:谷草转氨酶|AST|SGOT)[^\d]{0,15}(\d{1,3}(?:\.\d+)?)": (
        "ast", "谷草转氨酶", float,
    ),
    r"(?:血红蛋白|HB|HGB|Hb)[^\d]{0,15}(\d{2,3}(?:\.\d+)?)": (
        "hemoglobin", "血红蛋白", float,
    ),
}

# 提取到的指标中文名映射，给前端展示用
INDICATOR_LABELS = {
    info[0]: info[1] for info in INDICATOR_PATTERNS.values()
}


def extract_indicators(text: str) -> dict:
    """从纯文本中提取结构化检验指标。

    返回格式: {"fasting_glucose": 6.1, "uric_acid": 445, ...}
    """
    if not text:
        return {}
    extracted: dict = {}
    for pattern, (field, _label, cast) in INDICATOR_PATTERNS.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if not match:
            continue
        raw = match.group(1)
        try:
            extracted[field] = cast(float(raw))
        except (ValueError, TypeError):
            continue
    return extracted


def detect_image_type(text: str) -> bool:
    """检测文本中是否包含 CT/核磁等影像类关键词。

    返回 True 表示检测到影像类内容（应拒绝）。
    """
    if not text:
        return False
    text_lower = text.lower()
    for keyword in IMAGING_KEYWORDS:
        if keyword.lower() in text_lower:
            return True
    return False


def has_lab_keywords(text: str) -> bool:
    """检测文本中是否包含检验单典型关键词。

    返回 True 表示看起来像检验单。
    """
    if not text:
        return False
    text_lower = text.lower()
    for keyword in LAB_REPORT_KEYWORDS:
        if keyword.lower() in text_lower:
            return True
    return False


# ------------------------------------------------------------------
# PaddleOCR 引擎（懒加载，避免未安装时启动报错）
# ------------------------------------------------------------------

_paddle_ocr = None


def _get_paddle_ocr():
    """懒加载 PaddleOCR 实例。"""
    global _paddle_ocr
    if _paddle_ocr is not None:
        return _paddle_ocr
    try:
        from paddleocr import PaddleOCR

        _paddle_ocr = PaddleOCR(
            use_angle_cls=True,
            lang="ch",
            show_log=False,
        )
        logger.info("PaddleOCR 引擎初始化成功")
        return _paddle_ocr
    except ImportError:
        logger.info("未安装 paddleocr，图片 OCR 不可用")
        return None
    except Exception as exc:
        logger.warning("PaddleOCR 初始化失败：%s", exc)
        return None


def _ocr_with_paddle(image_bytes: bytes) -> tuple[str, float]:
    """使用 PaddleOCR 识别图片，返回 (文本, 平均置信度)。"""
    ocr = _get_paddle_ocr()
    if ocr is None:
        raise RuntimeError("PaddleOCR 未安装")

    import numpy as np
    from PIL import Image

    image = Image.open(io.BytesIO(image_bytes))
    if image.mode != "RGB":
        image = image.convert("RGB")
    img_array = np.array(image)

    result = ocr.ocr(img_array, cls=True)
    if not result or not result[0]:
        return "", 0.0

    texts = []
    scores = []
    for line in result[0]:
        if len(line) >= 2:
            text_info = line[1]
            if isinstance(text_info, (list, tuple)) and len(text_info) >= 2:
                texts.append(str(text_info[0]))
                scores.append(float(text_info[1]))

    full_text = "\n".join(texts)
    avg_confidence = sum(scores) / len(scores) if scores else 0.0
    return full_text, avg_confidence


# ------------------------------------------------------------------
# 云端医疗检验单识别 API（可选）
# ------------------------------------------------------------------


async def _ocr_with_cloud_api(image_bytes: bytes, filename: str) -> tuple[str, float]:
    """调用云厂商医疗检验单识别 API。

    当前以通用视觉大模型（复用 LLM VISION_MODEL）作为云端识别通路。
    如果配置了 OCR_CLOUD_API_URL，则走专用医疗 OCR API。
    """
    api_url = getattr(settings, "OCR_CLOUD_API_URL", "") or ""
    api_key = getattr(settings, "OCR_CLOUD_API_KEY", "") or ""

    # 通路 1：专用医疗 OCR API
    if api_url and api_key:
        try:
            image_b64 = base64.b64encode(image_bytes).decode("utf-8")
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.post(
                    api_url,
                    json={
                        "image": image_b64,
                        "filename": filename,
                        "type": "lab_report",
                    },
                    headers={"Authorization": f"Bearer {api_key}"},
                )
                response.raise_for_status()
                body = response.json()
            text = body.get("text", "")
            confidence = float(body.get("confidence", 0.9))
            return text, confidence
        except Exception as exc:
            logger.warning("云端医疗 OCR API 调用失败：%s", exc)
            raise RuntimeError(f"云端 OCR API 调用失败: {exc}")

    # 通路 2：复用视觉大模型做 OCR
    vision_model = getattr(settings, "VISION_MODEL", "") or ""
    llm_key = getattr(settings, "LLM_API_KEY", "") or ""
    if vision_model and llm_key:
        from . import llm_client

        image_b64 = base64.b64encode(image_bytes).decode("utf-8")
        suffix = "jpeg"
        if filename:
            lower = filename.lower()
            if lower.endswith(".png"):
                suffix = "png"
            elif lower.endswith(".webp"):
                suffix = "webp"

        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/{suffix};base64,{image_b64}",
                        },
                    },
                    {
                        "type": "text",
                        "text": (
                            "请识别这张体检检验单图片上的所有文字内容，"
                            "包括指标名称、数值和单位。请按原文逐行输出，"
                            "不要做任何解读或总结。如果这不是体检检验单"
                            "（如 CT 影像、风景照等），请只回复：非检验单图片。"
                        ),
                    },
                ],
            }
        ]
        text = await llm_client.chat_vision(messages, temperature=0.1)
        if text and "非检验单图片" in text:
            return "", 0.0
        return text or "", 0.85

    raise RuntimeError("未配置云端 OCR API 或视觉模型")


# ------------------------------------------------------------------
# PDF 文本提取
# ------------------------------------------------------------------


def _extract_pdf_text(content: bytes) -> str:
    """从 PDF 中提取纯文本。"""
    try:
        from pypdf import PdfReader
    except ImportError:
        return ""
    try:
        reader = PdfReader(io.BytesIO(content))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception:
        return ""


# ------------------------------------------------------------------
# 主入口：识别体检报告
# ------------------------------------------------------------------


async def recognize_report(
    content: bytes,
    filename: str,
    suffix: str,
) -> OcrResult:
    """识别体检报告图片/PDF，提取结构化指标。

    参数:
        content:  文件二进制内容
        filename: 原始文件名
        suffix:   小写后缀（如 .jpg, .pdf）

    返回 OcrResult，包含状态、提取的指标和给前端的提示。
    """
    is_pdf = suffix == ".pdf"
    text = ""
    confidence = 0.0
    engine = ""

    # ---- 步骤 1：获取文本 ----
    if is_pdf:
        text = _extract_pdf_text(content)
        engine = "pypdf"
        confidence = 0.9 if text else 0.0

        # PDF 如果提取不到文字（可能是扫描件），尝试用视觉模型
        if not text:
            vision_ok = bool(
                getattr(settings, "VISION_MODEL", "")
                and getattr(settings, "LLM_API_KEY", "")
            )
            if vision_ok:
                try:
                    text, confidence = await _ocr_with_cloud_api(content, filename)
                    engine = "vision_llm"
                except Exception as exc:
                    logger.warning("PDF 视觉识别失败：%s", exc)

    else:
        # 图片：优先 PaddleOCR，失败时走云端
        try:
            text, confidence = _ocr_with_paddle(content)
            engine = "paddleocr"
        except Exception as exc:
            logger.info("PaddleOCR 不可用，尝试云端识别：%s", exc)
            try:
                text, confidence = await _ocr_with_cloud_api(content, filename)
                engine = "vision_llm"
            except Exception as cloud_exc:
                logger.warning("云端 OCR 也失败：%s", cloud_exc)
                return OcrResult(
                    status=OcrStatus.OCR_FAILED,
                    error_message=(
                        "图片识别失败，当前环境未启用 OCR 引擎。"
                        "请手动录入体检指标，或检查后端是否已安装 paddleocr。"
                    ),
                    engine="none",
                )

    # ---- 步骤 2：图片类型检测 ----
    if detect_image_type(text):
        return OcrResult(
            status=OcrStatus.IMAGING_DETECTED,
            text=text,
            confidence=confidence,
            engine=engine,
            error_message=(
                "检测到影像类内容（CT/核磁/X光等），"
                "本系统仅支持血常规/生化检验单。"
                "请上传含有血糖、胆固醇、尿酸等数值的检验单。"
            ),
        )

    # ---- 步骤 3：低置信度检测 ----
    if confidence < 0.3 and not text:
        return OcrResult(
            status=OcrStatus.LOW_CONFIDENCE,
            text=text,
            confidence=confidence,
            engine=engine,
            error_message=(
                "图片文字识别置信度过低，可能是拍摄模糊或光线不足。"
                "请重新拍摄清晰的检验单照片后上传。"
            ),
        )

    # ---- 步骤 4：指标提取 ----
    extracted = extract_indicators(text)

    if extracted:
        return OcrResult(
            status=OcrStatus.SUCCESS,
            text=text,
            extracted=extracted,
            confidence=confidence,
            engine=engine,
            error_message="",
        )

    # ---- 步骤 5：未匹配到指标的兜底 ----
    # 识别到文字但不像检验单
    if text and not has_lab_keywords(text):
        return OcrResult(
            status=OcrStatus.NO_INDICATORS,
            text=text,
            confidence=confidence,
            engine=engine,
            error_message=(
                "未检测到常规检验单指标，请确认上传的是血常规/生化检验单。"
                "支持的指标包括：血糖、总胆固醇、甘油三酯、尿酸、血压、"
                "血红蛋白、肝肾功能等。"
            ),
        )

    # 有检验单关键词但没提取到具体数值
    return OcrResult(
        status=OcrStatus.NO_INDICATORS,
        text=text,
        confidence=confidence,
        engine=engine,
        error_message=(
            "已识别到检验单文字，但未能提取到具体指标数值。"
            "可能是表格格式复杂或拍摄角度导致，建议手动录入关键指标。"
        ),
    )


def get_supported_indicators() -> list[dict]:
    """返回支持的检验指标列表，给前端展示用。"""
    return [
        {"field": field, "label": label}
        for _pattern, (field, label, _cast) in INDICATOR_PATTERNS.items()
    ]
