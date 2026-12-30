from datetime import date, timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import models
from config import DATABASE_URL
from database import Base, get_db
from main import app
from security import create_access_token, hash_password

# A separate database: these tests delete everything in it.
engine = create_engine(DATABASE_URL.set(database="vouch_test"))
TestSession = sessionmaker(bind=engine, autoflush=False)
PASSWORD = "Test-Pass-2026"


@pytest.fixture
def db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestSession() as session:
        yield session


@pytest.fixture
def client(db, monkeypatch, tmp_path):
    def test_db():
        with TestSession() as session:
            yield session

    app.dependency_overrides[get_db] = test_db
    monkeypatch.setattr("routers.evidence_files.UPLOAD_DIR", tmp_path)
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def world(db):
    def user(name, role):
        u = models.User(name=name, email=f"{name}@example.com", role=role,
                        password_hash=hash_password(PASSWORD))
        db.add(u)
        db.flush()
        return u

    admin, owner = user("admin", "admin"), user("owner", "owner")
    other, reviewer = user("other", "owner"), user("reviewer", "reviewer")
    audit = models.Audit(name="Test audit", company="Fictional", framework="ISO 27001")
    db.add(audit)
    db.flush()
    control = models.Control(audit_id=audit.id, code="A.1", title="MFA")
    db.add(control)
    db.flush()
    req = models.EvidenceRequest(
        control_id=control.id, owner_id=owner.id, reviewer_id=reviewer.id,
        title="Proof", due_date=date.today() - timedelta(days=1))
    db.add(req)
    db.commit()

    def headers(u):
        return {"Authorization": f"Bearer {create_access_token(u.id)}"}

    return SimpleNamespace(
        url=f"/requests/{req.id}", password=PASSWORD,
        admin=headers(admin), owner=headers(owner),
        other=headers(other), reviewer=headers(reviewer))