"""cti source api subtype contract

Revision ID: be3e2c080d5b
Revises: dee88ef52986
Create Date: 2026-03-29 11:25:25.150003
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "be3e2c080d5b"
down_revision: Union[str, None] = "dee88ef52986"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("cti_sources", sa.Column("api_subtype", sa.String(length=32), nullable=True))
    op.execute(
        """
        UPDATE cti_sources
        SET api_subtype = 'kev'
        WHERE source_type = 'api'
          AND api_subtype IS NULL
          AND (name ILIKE '%kev%' OR url ILIKE '%kev%')
        """
    )
    op.execute(
        """
        UPDATE cti_sources
        SET api_subtype = 'epss'
        WHERE source_type = 'api'
          AND api_subtype IS NULL
          AND (name ILIKE '%epss%' OR url ILIKE '%epss%')
        """
    )
    op.execute(
        """
        DO $$
        BEGIN
          IF EXISTS (
            SELECT 1
            FROM cti_sources
            WHERE source_type = 'api' AND api_subtype IS NULL
          ) THEN
            RAISE EXCEPTION
              'cti_sources contains API rows without api_subtype; backfill api_subtype before applying strict constraints';
          END IF;
        END $$;
        """
    )
    op.create_check_constraint(
        "api_subtype_allowed_values",
        "cti_sources",
        "api_subtype IS NULL OR api_subtype IN ('kev','epss')",
    )
    op.create_check_constraint(
        "api_subtype_matches_source_type",
        "cti_sources",
        "((source_type = 'api' AND api_subtype IS NOT NULL) OR (source_type <> 'api' AND api_subtype IS NULL))",
    )


def downgrade() -> None:
    op.drop_constraint("api_subtype_matches_source_type", "cti_sources", type_="check")
    op.drop_constraint("api_subtype_allowed_values", "cti_sources", type_="check")
    op.drop_column("cti_sources", "api_subtype")
