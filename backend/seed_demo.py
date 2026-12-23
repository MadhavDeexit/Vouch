from datetime import date, timedelta

from sqlalchemy import select

import models
from database import SessionLocal
from security import hash_password

# Demo-only password for fictional accounts. Never reuse it anywhere real.
DEMO_PASSWORD = "DemoPass#2026"

CONTROLS = [
    ("A.5.17", "Multi-factor authentication for all staff", -12),
    ("A.8.13", "Backups are tested monthly", -3),
    ("A.8.15", "Security logs are retained and reviewed", 7),
    ("A.5.15", "Access to systems is reviewed quarterly", 21),
]


def main():
    with SessionLocal() as db:
        name = "ISO 27001 Surveillance Audit"
        if db.scalar(select(models.Audit).where(models.Audit.name == name)):
            raise SystemExit("Demo data already exists.")

        today = date.today()
        owner = models.User(
            name="Asha Verma",
            email="asha@fictionalcorp.com",
            role="owner",
            password_hash=hash_password(DEMO_PASSWORD),
        )
        reviewer = models.User(
            name="Rohit Sen",
            email="rohit@fictionalcorp.com",
            role="reviewer",
            password_hash=hash_password(DEMO_PASSWORD),
        )
        db.add_all([owner, reviewer])
        audit = models.Audit(
            name=name,
            company="Fictional Corp",
            framework="ISO 27001",
            start_date=today,
            end_date=today + timedelta(days=45),
        )
        db.add(audit)
        db.flush()

        for code, title, offset in CONTROLS:
            control = models.Control(audit_id=audit.id, code=code, title=title)
            db.add(control)
            db.flush()
            db.add(
                models.EvidenceRequest(
                    control_id=control.id,
                    owner_id=owner.id,
                    reviewer_id=reviewer.id,
                    title=f"Evidence for {code}",
                    due_date=today + timedelta(days=offset),
                )
            )
        db.commit()
    print("Demo data created. Demo users: asha@fictionalcorp.com (owner), "
          "rohit@fictionalcorp.com (reviewer).")


if __name__ == "__main__":
    main()