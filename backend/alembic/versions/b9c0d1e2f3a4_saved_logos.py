"""logos chosen by the family, per shop

Revision ID: b9c0d1e2f3a4
Revises: a7b8c9d0e1f2
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b9c0d1e2f3a4"
down_revision: str | None = "a7b8c9d0e1f2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "saved_logos",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("shop", sa.String(200), nullable=False),
        sa.Column("logo_file", sa.String(64), nullable=True),
        sa.Column("brand_domain", sa.String(200), nullable=True),
        sa.Column("color", sa.String(9), nullable=True),
        sa.UniqueConstraint("user_id", "shop"),
    )


def downgrade() -> None:
    op.drop_table("saved_logos")
