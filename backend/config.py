import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL

# .env lives in the project root, one folder above backend/
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

DATABASE_URL = URL.create(
    "postgresql+psycopg",
    username=os.getenv("POSTGRES_USER"),
    password=os.getenv("POSTGRES_PASSWORD"),
    host=os.getenv("DB_HOST", "127.0.0.1"),
    port=5432,
    database=os.getenv("POSTGRES_DB"),
)


UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS = {
    ".pdf", ".png", ".jpg", ".jpeg", ".txt", ".csv", ".log", ".docx", ".xlsx",
}


def required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} is not set. Add it to your .env file.")
    return value

ACCESS_TOKEN_MINUTES = 30
JWT_SECRET = required_env("JWT_SECRET")
MFA_KEY = required_env("MFA_KEY")