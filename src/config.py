from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # LLM Provider
    llm_provider: str = "gemini"  # gemini|openai|local
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"  # or gemini-2.0-flash
    openai_api_key: str | None = None
    openai_model: str = "gpt-4"

    # Embedding Provider
    embedding_provider: str = "sentence_transformers"  # sentence_transformers|openai
    embedding_model: str = "all-MiniLM-L6-v2"

    # Data paths
    data_dir: Path = Path("./data")
    meta_db_path: Path = data_dir / "meta.db"
    vector_index_path: Path = data_dir / "faiss_index"

    # RAG settings
    top_k: int = 8
    chunk_min_size: int = 300
    chunk_max_size: int = 600

    # Whitelist domains
    whitelist_domains: list[str] = [
        "aws.amazon.com",
        "cloudflare.com",
        "netflixtechblog.com",
        "eng.uber.com",
        "stripe.com",
        "d2.naver.com",
        "tech.kakao.com",
        "engineering.linecorp.com",
    ]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.data_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
