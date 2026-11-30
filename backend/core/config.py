from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# .env 里常见的占位文本，按“未配置”处理，避免误发请求
PLACEHOLDER_KEYS = {"", "apikey", "your-api-key", "your_api_key", "replace-me", "xxx"}


class Settings(BaseSettings):
    APP_NAME: str = "AI 营养师 Agent"
    APP_VERSION: str = "1.0.0"

    # 默认 SQLite，开箱即用；改成 MySQL 时示例见 backend/.env.example
    DATABASE_URL: str = "sqlite:///./diet_agent.db"
    SECRET_KEY: str = "change-me-in-env"

    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # OpenAI 兼容接口；留空时使用内置的可复现营养建议
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.openai.com/v1"
    LLM_MODEL: str = "gpt-4o-mini"
    # 可选：视觉模型，复用同一个 LLM_API_KEY；用于餐食图片和体检报告识别
    VISION_MODEL: str = ""

    # 可选：Embedding + ChromaDB 向量检索；留空时使用内置关键词检索
    EMBEDDING_API_KEY: str = ""
    EMBEDDING_BASE_URL: str = ""  # 留空时复用 LLM_BASE_URL
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    CHROMA_PERSIST_DIR: str = "./.chroma"
    CHROMA_COLLECTION_NAME: str = "nutrition_knowledge"
    # 云端 ChromaDB：配置 CHROMA_HOST 后自动切换为远程连接模式
    CHROMA_HOST: str = ""
    CHROMA_PORT: int = 8000
    TOP_K: int = 5

    UPLOAD_MAX_MB: int = 10

    # ---- OCR 配置（体检报告识别）----
    # 可选：专用医疗检验单 OCR API（留空时优先用 PaddleOCR，再退回视觉大模型）
    OCR_CLOUD_API_URL: str = ""
    OCR_CLOUD_API_KEY: str = ""
    # PaddleOCR 最低置信度阈值，低于此值判定为模糊图片
    OCR_MIN_CONFIDENCE: float = 0.3

    # ---- 具象化分量映射（食谱份量）----
    # 是否在食谱中输出具象化描述（一拳头米饭、一个掌心鸡胸肉等）
    PORTION_VISUAL_ENABLED: bool = True

    # ---- 天气数据（和风天气 API，多源异构数据采集 · 外部 API 源）----
    # https://dev.qweather.com 免费注册；留空时运动建议接口优雅降级，不影响其它功能
    WEATHER_API_KEY: str = ""
    WEATHER_BASE_URL: str = "https://devapi.qweather.com"
    # 经纬度（"经度,纬度"），默认北京；换成自己城市见和风天气文档
    WEATHER_LOCATION: str = "116.41,39.92"

    # ---- 前端页面托管 ----
    # auto：存在 frontend/dist（执行过 npm run build）就由后端直接托管前端页面
    # true：强制托管（目录不存在时启动报错）
    # false：不托管，根路径保持返回 JSON
    SERVE_FRONTEND: str = "auto"

    @field_validator("LLM_API_KEY", "EMBEDDING_API_KEY", mode="before")
    @classmethod
    def treat_placeholder_as_empty(cls, value):
        if isinstance(value, str) and value.strip().lower() in PLACEHOLDER_KEYS:
            return ""
        return value

    @field_validator("OCR_CLOUD_API_KEY", mode="before")
    @classmethod
    def treat_ocr_placeholder_as_empty(cls, value):
        if isinstance(value, str) and value.strip().lower() in PLACEHOLDER_KEYS:
            return ""
        return value

    model_config = SettingsConfigDict(
        env_file=("backend/.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
