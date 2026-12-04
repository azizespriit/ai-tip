"""Seed default admin accounts.

Usage:
    python script/seed_admins.py
or:
    python -m script.seed_admins
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys

from sqlalchemy.exc import SQLAlchemyError

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.core.db.session import SessionLocal
from app.core.security import hash_password, verify_password
from app.slices.auth.repository import AuthRepository
from app.slices.auth.schema.constants import ROLE_ADMIN

def _load_admins() -> list[dict[str, str]]:
    """Read admin accounts from the environment, never from source code.

    Set SEED_ADMINS as a JSON list, for example:
        SEED_ADMINS='[{"email": "admin@example.com", "password": "<strong-password>", "full_name": "Admin"}]'
    """
    raw = os.getenv("SEED_ADMINS", "").strip()
    if not raw:
        raise SystemExit("SEED_ADMINS is not set. See backend/.env.example.")
    try:
        admins = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SystemExit("SEED_ADMINS must be valid JSON.") from exc
    for admin in admins:
        if not {"email", "password", "full_name"} <= admin.keys():
            raise SystemExit("Each SEED_ADMINS entry needs email, password and full_name.")
        if len(admin["password"]) < 12:
            raise SystemExit(f"Password for {admin['email']} must be at least 12 characters.")
    return admins


ADMINS = _load_admins()


def seed_admins() -> tuple[int, int, int]:
    created = 0
    updated = 0
    unchanged = 0

    db = SessionLocal()
    repository = AuthRepository(db)

    try:
        for admin in ADMINS:
            email = admin["email"].strip().lower()
            password = admin["password"]
            full_name = admin["full_name"]

            user = repository.get_user_by_email(email)
            if user is None:
                repository.create_user(
                    email=email,
                    hashed_password=hash_password(password),
                    full_name=full_name,
                    role=ROLE_ADMIN,
                )
                created += 1
                print(f"[CREATED] {email}")
                continue

            user_changed = False

            if user.full_name != full_name:
                user.full_name = full_name
                user_changed = True

            if user.role != ROLE_ADMIN:
                user.role = ROLE_ADMIN
                user_changed = True

            if not user.is_active:
                user.is_active = True
                user_changed = True

            if not verify_password(password, user.hashed_password):
                user.hashed_password = hash_password(password)
                user_changed = True

            if user_changed:
                db.add(user)
                db.commit()
                db.refresh(user)
                updated += 1
                print(f"[UPDATED] {email}")
            else:
                unchanged += 1
                print(f"[UNCHANGED] {email}")

        return created, updated, unchanged
    except SQLAlchemyError as exc:
        db.rollback()
        raise RuntimeError("Failed to seed admin users.") from exc
    finally:
        db.close()


def main() -> None:
    created, updated, unchanged = seed_admins()
    print(
        "Done. "
        f"created={created}, updated={updated}, unchanged={unchanged}, total={len(ADMINS)}"
    )


if __name__ == "__main__":
    main()
