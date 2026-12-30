"""card notes and brand state

Revision ID: a7b8c9d0e1f2
Revises: f1a2b3c4d5e6
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a7b8c9d0e1f2"
down_revision: str | None = "f1a2b3c4d5e6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("cards", sa.Column("notes", sa.Text(), nullable=True))
    op.add_column("cards", sa.Column("brand_domain", sa.String(200), nullable=True))
    op.add_column(
        "cards",
        sa.Column("logo_pending", sa.Boolean(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    with op.batch_alter_table("cards") as batch:
        batch.drop_column("notes")
        batch.drop_column("brand_domain")
        batch.drop_column("logo_pending")
