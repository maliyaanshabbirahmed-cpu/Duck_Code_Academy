"""Application settings loaded from process environment and a local .env file."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)


def _streamlit_secret(key: str) -> str | None:
    """Return a Streamlit-managed secret when present, including on Community Cloud."""
    try:
        import streamlit as st

        value = st.secrets.get(key)
    except FileNotFoundError:
        # Streamlit raises StreamlitSecretNotFoundError when no local or cloud
        # secrets have been configured. Environment variables still work for CLI/Docker.
        return None
    return str(value).strip() if value else None


@dataclass(frozen=True)
class Settings:
    database_url: str
    app_env: str
    upload_dir: Path
    max_upload_bytes: int = 5 * 1024 * 1024


def get_settings() -> Settings:
    database_url = os.getenv("DATABASE_URL", "").strip() or _streamlit_secret("DATABASE_URL")
    return Settings(
        database_url=database_url
        or "postgresql+psycopg://postgres:postgres@localhost:5432/duck_code_academy",
        app_env=os.getenv("APP_ENV", "development"),
        upload_dir=Path(os.getenv("UPLOAD_DIR", str(PROJECT_ROOT / "data" / "uploads"))),
    )
