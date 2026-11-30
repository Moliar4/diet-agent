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
    TOP_K: int = 5

    UPLOAD_MAX_MB: int = 10

    @field_validator(
        "LLM_API_KEY", "EMBEDDING_API_KEY",
        mode="before",
    )
    @classmethod
    def treat_placeholder_as_empty(cls, value):
        if isinstance(value, str) and value.strip().lower() in PLACEHOLDER_KEYS:
            return ""
        return value

    model_config = SettingsConfigDict(
        env_file=("backend/.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
