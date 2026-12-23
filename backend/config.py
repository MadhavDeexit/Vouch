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
    host="127.0.0.1",
    port=5432,
    database=os.getenv("POSTGRES_DB"),
)


UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS = {
    ".pdf", ".png", ".jpg", ".jpeg", ".txt", ".csv", ".log", ".docx", ".xlsx",
}


JWT_SECRET = os.getenv("JWT_SECRET")
if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET is not set. Add it to your .env file.")
ACCESS_TOKEN_MINUTES = 30