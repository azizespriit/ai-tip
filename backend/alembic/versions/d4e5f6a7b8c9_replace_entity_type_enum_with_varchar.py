"""replace threat_entity_type enum with varchar

Revision ID: d4e5f6a7b8c9
Revises: b3a7d9f2c4e8
Create Date: 2026-04-04 00:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, None] = "b3a7d9f2c4e8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add a temporary VARCHAR column
    op.add_column(
        "threat_entities",
        sa.Column("entity_type_new", sa.String(50), nullable=True),
    )

    # 2. Copy existing enum values as text into the new column
    op.execute("UPDATE threat_entities SET entity_type_new = entity_type::text")

    # 3. Drop the old enum-backed column
    op.drop_constraint("uq_threat_entities_article_id", "threat_entities", type_="unique")
    op.drop_column("threat_entities", "entity_type")

    # 4. Rename the new column to entity_type
    op.alter_column("threat_entities", "entity_type_new", new_column_name="entity_type", nullable=False)

    # 5. Re-create the unique constraint
    op.create_unique_constraint(
        "uq_threat_entities_article_id",
        "threat_entities",
        ["article_id", "entity_type", "value"],
    )

    # 6. Drop the old PostgreSQL enum type (no longer used)
    op.execute("DROP TYPE IF EXISTS threat_entity_type")


def downgrade() -> None:
    # Recreate the enum type
    op.execute(
        "CREATE TYPE threat_entity_type AS ENUM ("
        "'malware', 'apt_group', 'tool', 'product', 'vendor', "
        "'indicator', 'vulnerability', 'mitigation')"
    )

    # Add temp column with enum type
    op.add_column(
        "threat_entities",
        sa.Column("entity_type_old", sa.Enum(name="threat_entity_type"), nullable=True),
    )

    # Copy valid values back (drop rows with unknown types)
    op.execute(
        "UPDATE threat_entities SET entity_type_old = entity_type::threat_entity_type "
        "WHERE entity_type IN ('malware','apt_group','tool','product','vendor','indicator','vulnerability','mitigation')"
    )
    op.execute("DELETE FROM threat_entities WHERE entity_type_old IS NULL")

    op.drop_constraint("uq_threat_entities_article_id", "threat_entities", type_="unique")
    op.drop_column("threat_entities", "entity_type")
    op.alter_column("threat_entities", "entity_type_old", new_column_name="entity_type", nullable=False)
    op.create_unique_constraint(
        "uq_threat_entities_article_id",
        "threat_entities",
        ["article_id", "entity_type", "value"],
    )
