"""Repository layer for auth slice."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.slices.auth.models import RefreshToken, User


class AuthRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_user_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_user_by_id(self, user_id: UUID) -> User | None:
        stmt = select(User).where(User.id == user_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def create_user(self, *, email: str, hashed_password: str, full_name: str, role: str = "viewer") -> User:
        user = User(
            email=email,
            hashed_password=hashed_password,
            full_name=full_name,
            role=role,
            is_active=True,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def list_users(self) -> list[User]:
        stmt = select(User).order_by(User.created_at.desc())
        return list(self.db.execute(stmt).scalars().all())

    def list_users_by_ids(self, user_ids: list[UUID]) -> list[User]:
        if not user_ids:
            return []
        stmt = select(User).where(User.id.in_(user_ids))
        return list(self.db.execute(stmt).scalars().all())

    def stamp_last_login(self, user: User) -> None:
        user.last_login_at = datetime.now(UTC)
        self.db.add(user)
        self.db.commit()

    def update_user(self, user: User, *, role: str | None, is_active: bool | None) -> User:
        if role is not None:
            user.role = role
        if is_active is not None:
            user.is_active = is_active
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def delete_user(self, user: User) -> None:
        self.db.delete(user)
        self.db.commit()

    def delete_users(self, users: list[User]) -> int:
        if not users:
            return 0
        for user in users:
            self.db.delete(user)
        self.db.commit()
        return len(users)

    def create_refresh_token(self, *, user_id: UUID, token_hash: str, expires_at: datetime) -> RefreshToken:
        refresh_token = RefreshToken(user_id=user_id, token_hash=token_hash, expires_at=expires_at, revoked=False)
        self.db.add(refresh_token)
        self.db.commit()
        self.db.refresh(refresh_token)
        return refresh_token

    def get_refresh_token_by_hash(self, token_hash: str) -> RefreshToken | None:
        stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        return self.db.execute(stmt).scalar_one_or_none()

    def revoke_refresh_token(self, refresh_token: RefreshToken) -> None:
        refresh_token.revoked = True
        self.db.add(refresh_token)
        self.db.commit()

    def revoke_refresh_token_by_hash(self, token_hash: str) -> None:
        refresh_token = self.get_refresh_token_by_hash(token_hash)
        if refresh_token and not refresh_token.revoked:
            refresh_token.revoked = True
            self.db.add(refresh_token)
            self.db.commit()

    def revoke_all_refresh_tokens_for_user(self, user_id: UUID) -> None:
        stmt = select(RefreshToken).where(RefreshToken.user_id == user_id, RefreshToken.revoked.is_(False))
        refresh_tokens = list(self.db.execute(stmt).scalars().all())
        for token in refresh_tokens:
            token.revoked = True
            self.db.add(token)
        self.db.commit()
