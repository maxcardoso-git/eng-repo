"""Quórum do CCB: quantos membros a ata da reunião precisa nomear para a decisão valer.

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-12
"""

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "quorum_ccb",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("projeto", sa.Text, nullable=False),
        sa.Column("versao", sa.Integer, nullable=False),
        sa.Column("quorum", sa.Integer, nullable=False),
        sa.Column("vigente_desde", sa.Date, nullable=False),
        sa.Column("fonte", sa.Text, nullable=False),
        sa.Column("motivo", sa.Text, nullable=False),
        sa.Column("registrado_por", sa.Text, nullable=False),
        sa.Column("registrado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("versao >= 1 AND quorum BETWEEN 1 AND 9", name="ck_quorum_ccb_valores"),
        sa.UniqueConstraint("projeto", "versao", name="uq_quorum_ccb_versao"),
    )
    # `prumo_somente_acrescimo()` vem da 0001: mudar o quórum é registrar a versão seguinte.
    op.execute(
        "CREATE TRIGGER quorum_ccb_somente_acrescimo BEFORE UPDATE OR DELETE ON quorum_ccb "
        "FOR EACH ROW EXECUTE FUNCTION prumo_somente_acrescimo()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER quorum_ccb_somente_acrescimo ON quorum_ccb")
    op.drop_table("quorum_ccb")
