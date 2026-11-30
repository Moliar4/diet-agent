"""体检报告图片识别。

复用与餐食图片分析相同的智谱视觉模型（LLM_API_KEY + VISION_MODEL）：
1. 图片直接转成 data URL；
2. 扫描版 PDF 先用 PyMuPDF 逐页渲染成图片；
3. 让视觉模型直接按固定 JSON 提取 5 项指标，交给 health.py 做范围校验。

未配置视觉模型、图片无法读取或调用失败时返回 None，调用方给出明确提示。
"""

import base64
from typing import Optional

try:
    import fitz  # PyMuPDF
except ImportError:  # 未安装时仅支持有文字层的 PDF
    fitz = None

from . import llm_client
from .config import settings

MAX_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 6
PDF_RENDER_ZOOM = 2.0
MAX_PAGE_BYTES = 8 * 1024 * 1024

_REPORT_PROMPT = (
    "你是体检报告指标提取助手。请从图片中读取以下指标，只返回一个 JSON 对象，"
    "不要输出 Markdown 或解释：\n"
    '{"blood_glucose": 血糖 mmol/L, "systolic_bp": 收缩压 mmHg, '
    '"diastolic_bp": 舒张压 mmHg, "uric_acid": 尿酸 μmol/L, '
    '"cholesterol": 总胆固醇 mmol/L}\n'
    "规则：\n"
    "1. 只填图片中明确出现的数值，没有出现的指标填 null；\n"
    "2. 血压可能是 117/76mmHg 的写法，分别填收缩压和舒张压；\n"
    "3. 尿常规里的“尿葡萄糖”不是血糖，不要填；\n"
    "4. 如果图片不是检验单或没有这些指标，返回 {}；\n"
    "5. 数值只写数字，不要带单位。"
)

_SIGNATURES = (
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"GIF87a", "image/gif"),
    (b"GIF89a", "image/gif"),
)


def configured() -> bool:
    """视觉模型和 Key 是否已配置。"""
    return bool(settings.LLM_API_KEY and settings.VISION_MODEL)


def _detect_mime(content: bytes, mime_type: Optional[str]) -> str:
    if mime_type and mime_type.startswith("image/"):
        return mime_type
    for signature, mime in _SIGNATURES:
        if content.startswith(signature):
            return mime
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "image/webp"
    return "image/jpeg"


def _clean(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
        if cleaned.rstrip().endswith("```"):
            cleaned = cleaned.rsplit("```", 1)[0]
    return cleaned.strip()


async def _vision_text(content: bytes, mime: str) -> Optional[str]:
    encoded = base64.b64encode(content).decode("ascii")
    reply = await llm_client.chat_vision(
        [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": _REPORT_PROMPT},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime};base64,{encoded}"},
                    },
                ],
            }
        ]
    )
    return _clean(reply or "") or None


async def extract_text(content: bytes, mime_type: Optional[str] = None) -> Optional[str]:
    """识别报告图片中的文字；未配置、格式不支持或调用失败时返回 None。"""
    if not configured() or not content or len(content) > MAX_BYTES:
        return None
    return await _vision_text(content, _detect_mime(content, mime_type))


async def extract_pdf_pages(content: bytes) -> list[str]:
    """扫描版 PDF：逐页渲染成图片后交给视觉模型，返回每页的原始结果。"""
    if not configured() or fitz is None or not content or len(content) > MAX_BYTES:
        return []

    try:
        doc = fitz.open(stream=content, filetype="pdf")
    except Exception:
        return []

    texts = []
    try:
        for index, page in enumerate(doc):
            if index >= MAX_PDF_PAGES:
                break
            try:
                pix = page.get_pixmap(
                    matrix=fitz.Matrix(PDF_RENDER_ZOOM, PDF_RENDER_ZOOM),
                    alpha=False,
                )
                image = pix.tobytes("jpeg")
            except Exception:
                continue
            if len(image) > MAX_PAGE_BYTES:
                continue
            text = await _vision_text(image, "image/jpeg")
            if text:
                texts.append(text)
    finally:
        doc.close()

    return texts


async def extract_pdf_text(content: bytes) -> Optional[str]:
    """扫描版 PDF 的合并文本，便于调试与兜底解析。"""
    pages = await extract_pdf_pages(content)
    return "\n".join(pages).strip() or None
