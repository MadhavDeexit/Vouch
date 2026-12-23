import getpass

from sqlalchemy import select

import models
from database import SessionLocal
from security import hash_password


def main():
    with SessionLocal() as db:
        admins = db.scalars(
            select(models.User).where(models.User.role == "admin")
        ).all()
        print("Admin accounts:", ", ".join(u.email for u in admins) or "none")

        email = input("Email to reset: ").strip().lower()
        user = db.scalar(select(models.User).where(models.User.email == email))
        if user is None:
            raise SystemExit("No user with that email.")

        password = getpass.getpass("New password (min 10 characters): ")
        if len(password) < 10:
            raise SystemExit("Password too short.")
        if password != getpass.getpass("Type it again: "):
            raise SystemExit("Passwords don't match.")

        user.password_hash = hash_password(password)
        db.commit()
    print("Password updated.")


if __name__ == "__main__":
    main()