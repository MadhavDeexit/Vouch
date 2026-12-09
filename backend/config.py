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