from datetime import date, timedelta

from sqlalchemy import select

import models

TEXT = {"file": ("proof.txt", b"MFA is enforced", "text/plain")}


def test_login_is_required(client):
    assert client.get("/audits").status_code == 401


def test_owner_cannot_create_audit(client, world):
    body = {"name": "x", "company": "y", "framework": "z"}
    assert client.post("/audits", json=body, headers=world.owner).status_code == 403


def test_other_owner_cannot_see_request(client, world):
    assert client.get(world.url, headers=world.other).status_code == 404


def test_admin_cannot_upload(client, world):
    res = client.post(f"{world.url}/files", files=TEXT, headers=world.admin)
    assert res.status_code == 403


def test_fake_pdf_is_rejected(client, world):
    fake = {"file": ("fake.pdf", b"just text", "application/pdf")}
    res = client.post(f"{world.url}/files", files=fake, headers=world.owner)
    assert res.status_code == 400


def test_approved_evidence_is_locked(client, world):
    upload = f"{world.url}/files"
    assert client.post(upload, files=TEXT, headers=world.owner).status_code == 201
    res = client.post(f"{world.url}/review", json={"decision": "approved"},
                      headers=world.reviewer)
    assert res.status_code == 201
    assert client.post(upload, files=TEXT, headers=world.owner).status_code == 409


def test_account_locks_after_five_failures(client, world):
    good = {"username": "owner@example.com", "password": world.password}
    for _ in range(5):
        bad = {**good, "password": "wrong-password"}
        assert client.post("/auth/login", data=bad).status_code == 401
    assert client.post("/auth/login", data=good).status_code == 429


def test_log_tampering_is_detected(client, world, db):
    client.post("/auth/login", data={"username": "owner@example.com",
                                     "password": world.password})
    entry = db.scalar(select(models.AuditLog))
    entry.action = "nothing"
    db.commit()
    res = client.get("/activity/verify", headers=world.admin)
    assert res.json()["ok"] is False


def test_retention_purges_only_expired_files(client, world, db, tmp_path):
    client.post(f"{world.url}/files", files=TEXT, headers=world.owner)
    audit = db.scalar(select(models.Audit))
    url = f"/audits/{audit.id}/retention/purge"

    audit.end_date = date.today()
    db.commit()
    assert client.post(url, headers=world.admin).json()["purged"] == 0

    audit.end_date = date.today() - timedelta(days=400)
    db.commit()
    assert client.post(url, headers=world.owner).status_code == 403
    assert client.post(url, headers=world.admin).json()["purged"] == 1
    assert list(tmp_path.iterdir()) == []
    assert db.scalar(select(models.EvidenceFile)).purged_at is not None    