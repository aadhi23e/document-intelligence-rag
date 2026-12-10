from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application configuration."""

    app_name: str = "Document Intelligence RAG"
    app_version: str = "0.1.0"
    api_v1_prefix: str = "/api/v1"

    environment: Literal["development", "test", "production"] = "development"
    debug: bool = False

    database_path: Path = Path("data/documents.db")
    upload_dir: Path = Path("data/uploads")

    # Document chunking
    chunk_size_words: int = Field(default=500, gt=0)
    chunk_overlap_words: int = Field(default=75, ge=0)

    # Embedding configuration
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_device: Literal["auto", "cuda", "cpu"] = "auto"
    embedding_batch_size: int = Field(default=16, gt=0)

    # Vector database
    chroma_persist_dir: Path = Path("data/chroma")
    chroma_collection_name: str = "document_chunks"

    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    allowed_hosts: list[str] = Field(default_factory=lambda: ["*"])

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    max_upload_size_bytes: int = Field(
        default=20 * 1024 * 1024,
        gt=0,
    )

    # Gemini generation
    gemini_api_key: SecretStr | None = None
    gemini_model_name: str = "gemini-2.5-flash"
    gemini_max_output_tokens: int = Field(default=1200, gt=0)

    min_retrieval_similarity: float = Field(default=0.25, ge=-1.0, le=1.0)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("api_v1_prefix")
    @classmethod
    def validate_api_prefix(cls, value: str) -> str:
        """Ensure API prefixes have a consistent format."""

        value = value.strip()

        if not value.startswith("/"):
            raise ValueError("API prefix must start with '/'")

        return value.rstrip("/")


@lru_cache
def get_settings() -> Settings:
    """Return a cached application settings instance."""

    return Settings()
