"""Add dart_corp_code column to stocks table

Revision ID: 0002_add_dart_corp_code
Revises: 0001_add_skill_tables
Create Date: 2026-04-13 00:00:00.000000
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_add_dart_corp_code"
down_revision: str | None = "0001_add_skill_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "stocks",
        sa.Column("dart_corp_code", sa.String(8), nullable=True),
    )
    op.create_index("idx_stocks_dart_corp_code", "stocks", ["dart_corp_code"])


def downgrade() -> None:
    op.drop_index("idx_stocks_dart_corp_code", table_name="stocks")
    op.drop_column("stocks", "dart_corp_code")
