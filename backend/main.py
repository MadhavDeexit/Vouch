from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

import models  # noqa: F401  (loads the table definitions)
from database import Base, engine, get_db

# Create any missing tables. We'll replace this with Alembic migrations later.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Vouch API")

from routers import audits, evidence_requests, users, evidence_files, reviews
app.include_router(audits.router)
app.include_router(evidence_requests.router)
app.include_router(users.router)
app.include_router(evidence_files.router)
app.include_router(reviews.router)


@app.get("/")
def root():
    return {"message": "Vouch API is running"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/db")
def health_db(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"database": "ok"}