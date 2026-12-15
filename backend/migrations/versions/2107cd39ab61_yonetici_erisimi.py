"""Mevcut hesaplara yeni yetki vermeden yönetici davetlerini ekle."""

import sqlalchemy as sa
from alembic import op

revision = "2107cd39ab61"
down_revision = "f6c1b8d4a903"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for name in ("ek_yonetici", "yonetim_sahibi"):
        op.add_column(
            "kullanicilar",
            sa.Column(
                name, sa.Boolean(), nullable=False, server_default=sa.false()
            ),
        )
    op.create_table(
        "yonetici_davetleri",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("token_ozeti", sa.String(64), nullable=False, unique=True),
        sa.Column(
            "sahip_id",
            sa.String(),
            sa.ForeignKey("kullanicilar.id"),
            nullable=False,
        ),
        sa.Column("bitis", sa.Integer(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("yonetici_davetleri")
    op.drop_column("kullanicilar", "yonetim_sahibi")
    op.drop_column("kullanicilar", "ek_yonetici")
