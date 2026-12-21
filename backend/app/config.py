import secrets
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    data_dir: Path = Path(".runtime")
    database_url: str = "sqlite:///.runtime/documind.db"
    jwt_secret: str = Field(default_factory=lambda: secrets.token_urlsafe(48), min_length=32)
    origin: str = "http://localhost:5173"
    secure_cookie: bool = False
    redis_url: str = ""
    supabase_url: str = ""
    supabase_secret_key: str = Field(default="", repr=False)
    qdrant_url: str = ""
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_revision: str = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
    provider: Literal["extractive", "ollama", "openai", "gemini"] = "extractive"
    llm_model: str = ""
    ollama_url: str = "http://localhost:11434"
    openai_api_key: str = ""
    gemini_api_key: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "noreply@example.org"
    max_bytes: int = Field(15_000_000, ge=1)
    max_pages: int = Field(100, ge=1)
    chunk_size: int = Field(800, ge=100, le=4000)
    overlap: int = Field(140, ge=0)
    context_chars: int = Field(6000, ge=500, le=30000)
    model_dir: Path = Path("ml/models")

    @model_validator(mode="after")
    def check(self):
        if self.supabase_url and not (
            self.supabase_url.startswith("https://")
            and self.supabase_secret_key
            and self.database_url.startswith("postgresql+psycopg://")
            and self.embedding_model == "compact"
            and not self.redis_url
        ):
            raise ValueError("Invalid Supabase backend configuration")
        if self.overlap >= self.chunk_size:
            raise ValueError("Invalid overlap")
        if self.redis_url and not self.qdrant_url:
            raise ValueError("Workers require shared Qdrant")
        if self.provider != "extractive" and not self.llm_model:
            raise ValueError("Set LLM_MODEL")
        return self


cfg = Settings()
files = cfg.data_dir / "files"
files.mkdir(mode=0o700, parents=True, exist_ok=True)
