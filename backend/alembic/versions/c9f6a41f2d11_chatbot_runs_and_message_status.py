"""chatbot runs and message status hardening

Revision ID: c9f6a41f2d11
Revises: 9b5e28d6c5f1
Create Date: 2026-03-28 19:05:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "c9f6a41f2d11"
down_revision: Union[str, None] = "9b5e28d6c5f1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'chat_message_status') THEN
                CREATE TYPE chat_message_status AS ENUM ('pending', 'in_progress', 'completed', 'failed');
            END IF;
        END
        $$;
        """
    )

    op.add_column(
        "chat_messages",
        sa.Column(
            "status",
            sa.Enum("pending", "in_progress", "completed", "failed", name="chat_message_status"),
            server_default=sa.text("'completed'"),
            nullable=False,
        ),
    )
    op.add_column("chat_messages", sa.Column("idempotency_key", sa.String(length=128), nullable=True))
    op.add_column("chat_messages", sa.Column("run_id", sa.UUID(), nullable=True))
    op.add_column("chat_messages", sa.Column("model_name", sa.String(length=100), nullable=True))
    op.add_column("chat_messages", sa.Column("input_tokens", sa.Integer(), nullable=True))
    op.add_column("chat_messages", sa.Column("output_tokens", sa.Integer(), nullable=True))
    op.add_column("chat_messages", sa.Column("latency_ms", sa.Integer(), nullable=True))
    op.add_column("chat_messages", sa.Column("failure_code", sa.String(length=64), nullable=True))
    op.add_column("chat_messages", sa.Column("retrieval_trace_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column(
        "chat_messages",
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
    )

    op.create_index("ix_chat_messages_session_created", "chat_messages", ["session_id", "created_at"], unique=False)
    op.create_index("ix_chat_messages_status", "chat_messages", ["status"], unique=False)
    op.create_unique_constraint(
        "uq_chat_messages_session_idempotency",
        "chat_messages",
        ["session_id", "idempotency_key"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_chat_messages_session_idempotency", "chat_messages", type_="unique")
    op.drop_index("ix_chat_messages_status", table_name="chat_messages")
    op.drop_index("ix_chat_messages_session_created", table_name="chat_messages")

    op.drop_column("chat_messages", "updated_at")
    op.drop_column("chat_messages", "retrieval_trace_json")
    op.drop_column("chat_messages", "failure_code")
    op.drop_column("chat_messages", "latency_ms")
    op.drop_column("chat_messages", "output_tokens")
    op.drop_column("chat_messages", "input_tokens")
    op.drop_column("chat_messages", "model_name")
    op.drop_column("chat_messages", "run_id")
    op.drop_column("chat_messages", "idempotency_key")
    op.drop_column("chat_messages", "status")

    op.execute("DROP TYPE IF EXISTS chat_message_status")
