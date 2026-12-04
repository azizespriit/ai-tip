"""Bind chat sessions to architecture document.

Revision ID: c1d2e3f4a5b6
Revises: b8f2a3c7d9e1
Create Date: 2026-04-12

"""
from typing import Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision: str = "c1d2e3f4a5b6"
down_revision: Union[str, None] = "b8f2a3c7d9e1"
branch_labels: Union[str, None] = None
depends_on: Union[str, None] = None


def upgrade() -> None:
    op.add_column(
        "chat_sessions",
        sa.Column("document_id", UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "chat_sessions",
        sa.Column("document_hash", sa.String(64), nullable=True),
    )
    op.create_foreign_key(
        "fk_chat_sessions_document_id",
        "chat_sessions",
        "architecture_documents",
        ["document_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_chat_sessions_document", "chat_sessions", ["document_id"])


def downgrade() -> None:
    op.drop_index("ix_chat_sessions_document", table_name="chat_sessions")
    op.drop_constraint("fk_chat_sessions_document_id", "chat_sessions", type_="foreignkey")
    op.drop_column("chat_sessions", "document_hash")
    op.drop_column("chat_sessions", "document_id")
