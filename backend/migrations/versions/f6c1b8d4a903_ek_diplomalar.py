"""İlk diploma ve sertifikalar korunur, ek diplomalar sırayla saklanır."""

import sqlalchemy as sa
from alembic import op

revision = "f6c1b8d4a903"
down_revision = "bc42de56fa78"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "uzmanlar",
        sa.Column(
            "ek_diplomalar",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'[]'"),
        ),
    )


def downgrade() -> None:
    op.drop_column("uzmanlar", "ek_diplomalar")
