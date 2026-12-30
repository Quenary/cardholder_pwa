"""card holders

Revision ID: f1a2b3c4d5e6
Revises: e7f8a9b0c1d2
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f1a2b3c4d5e6"
down_revision: str | None = "e7f8a9b0c1d2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "holders",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
    )
    op.create_index("ix_holders_user_id", "holders", ["user_id"])
    # No foreign key on purpose: SQLite would need a table rebuild, and the
    # delete endpoint clears the references itself.
    op.add_column("cards", sa.Column("holder_id", sa.Integer(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("cards") as batch:
        batch.drop_column("holder_id")
    op.drop_index("ix_holders_user_id", table_name="holders")
    op.drop_table("holders")
