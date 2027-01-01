"""Application settings loaded from process environment and a local .env file."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)


@dataclass(frozen=True)
class Settings:
    database_url: str
    app_env: str
    upload_dir: Path
    max_upload_bytes: int = 5 * 1024 * 1024


def get_settings() -> Settings:
    return Settings(
        database_url=os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://postgres:postgres@localhost:5432/duck_code_academy",
        ),
        app_env=os.getenv("APP_ENV", "development"),
        upload_dir=Path(os.getenv("UPLOAD_DIR", str(PROJECT_ROOT / "data" / "uploads"))),
    )
