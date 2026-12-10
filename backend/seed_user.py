"""Seed script to create an initial user account for development.

Usage:
    python seed_user.py
    python seed_user.py --email user@example.com --password mypassword
"""

import argparse
import sys

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models.user import UserModel

# Force settings to load so DB URL is resolved
get_settings()


def seed_user(email: str, password: str) -> None:
    session = SessionLocal()
    try:
        existing = session.query(UserModel).filter_by(email=email.lower()).first()
        if existing:
            print(f"User '{email}' already exists. Skipping.")
            return

        user = UserModel(
            email=email.strip().lower(),
            password_hash=hash_password(password),
            is_active=True,
        )
        session.add(user)
        session.commit()
        print(f"Created user '{email}' successfully.")
    except Exception as e:
        session.rollback()
        print(f"Error creating user: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        session.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed a development user account")
    parser.add_argument("--email", default="admin@research.dev", help="User email")
    parser.add_argument("--password", default="password123", help="User password")
    args = parser.parse_args()

    seed_user(args.email, args.password)
