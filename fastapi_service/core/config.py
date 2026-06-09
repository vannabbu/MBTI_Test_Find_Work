from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import os
from urllib.parse import quote_plus


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(slots=True)
class Settings:
    app_name: str = field(default_factory=lambda: os.getenv("FASTAPI_APP_NAME", "MBTI ML Service"))
    app_version: str = field(default_factory=lambda: os.getenv("FASTAPI_APP_VERSION", "1.0.0"))
    api_prefix: str = field(default_factory=lambda: os.getenv("FASTAPI_API_PREFIX", ""))
    cors_origins: list[str] = field(default_factory=lambda: _split_csv(os.getenv("CORS_ORIGINS", "*")))
    default_age: int = field(default_factory=lambda: int(os.getenv("DEFAULT_AGE", "24")))
    default_gender: str = field(default_factory=lambda: os.getenv("DEFAULT_GENDER", "Other"))
    model_dir: Path = field(default_factory=lambda: Path(os.getenv("MODEL_ARTIFACT_DIR", "ml/artifacts")))
    model_version: str | None = field(default_factory=lambda: os.getenv("MODEL_VERSION") or None)
    database_url: str | None = field(default_factory=lambda: os.getenv("DATABASE_URL") or None)
    db_user: str = field(default_factory=lambda: os.getenv("DB_USER", "root"))
    db_password: str = field(default_factory=lambda: os.getenv("DB_PASSWORD", ""))
    db_host: str = field(default_factory=lambda: os.getenv("DB_HOST", "localhost"))
    db_port: str = field(default_factory=lambda: os.getenv("DB_PORT", "3306"))
    db_name: str = field(default_factory=lambda: os.getenv("DB_NAME", "mbti"))

    @property
    def database_dsn(self) -> str:
        if self.database_url:
            return self.database_url
        encoded_password = quote_plus(self.db_password)
        return f"mysql+pymysql://{self.db_user}:{encoded_password}@{self.db_host}:{self.db_port}/{self.db_name}"



settings = Settings()
