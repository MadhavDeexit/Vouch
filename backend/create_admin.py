import getpass

from sqlalchemy import select

import models
from database import SessionLocal
from security import hash_password


def main():
    name = input("Admin name: ").strip()
    email = input("Admin email: ").strip().lower()
    password = getpass.getpass("Password (min 10 characters): ")
    if len(password) < 10:
        raise SystemExit("Password too short.")
    with SessionLocal() as db:
        if db.scalar(select(models.User).where(models.User.email == email)):
            raise SystemExit("A user with that email already exists.")
        db.add(
            models.User(
                name=name,
                email=email,
                role="admin",
                password_hash=hash_password(password),
            )
        )
        db.commit()
    print("Admin created.")


if __name__ == "__main__":
    main()