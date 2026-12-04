"""SQLAlchemy model for persisting Shuffle webhook events."""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base


class ShuffleEvent(Base):
    """Persisted record of every Shuffle webhook payload received."""

    __tablename__ = "shuffle_events"
    __table_args__ = (
        sa.Index("ix_shuffle_events_received_at", "received_at"),
        sa.Index("ix_shuffle_events_watch_id", "watch_id"),
    )

    # Primary key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=sa.text("gen_random_uuid()"),
    )

    # Minimum extracted attributes for filtering / display
    watch_id: Mapped[str | None] = mapped_column(
        sa.String(255),
        nullable=True,
        comment="exec.watch_id – Shuffle workflow/watch identifier",
    )
    triggered_time: Mapped[str | None] = mapped_column(
        sa.String(64),
        nullable=True,
        comment="exec.triggered_time – ISO timestamp from Shuffle",
    )
    alert_count: Mapped[int | None] = mapped_column(
        sa.Integer,
        nullable=True,
        comment="Total alert count from exec.count (sum over alert entries)",
    )
    threshold: Mapped[int | None] = mapped_column(
        sa.Integer,
        nullable=True,
        comment="exec.threshold – alert threshold that was crossed",
    )
    window: Mapped[str | None] = mapped_column(
        sa.String(64),
        nullable=True,
        comment="exec.window – time window for the alert",
    )

    # Full raw JSON payload – stores everything Shuffle sends
    payload: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        comment="Complete raw JSON body received from Shuffle",
    )

    # Audit
    received_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("NOW()"),
        comment="UTC timestamp when the event was received by this server",
    )
