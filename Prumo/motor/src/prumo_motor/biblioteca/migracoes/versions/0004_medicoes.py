"""Medições do período, para os indicadores (valor agregado) do painel.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-12
"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "medicao",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("projeto", sa.Text, nullable=False),
        sa.Column("data_corte", sa.Date, nullable=False),
        sa.Column("vp", sa.Float, nullable=False),
        sa.Column("va", sa.Float, nullable=False),
        sa.Column("cr", sa.Float, nullable=False),
        sa.Column("ont", sa.Float, nullable=False),
        sa.Column("fonte", sa.Text, nullable=False),
        sa.Column("formula_ent", sa.Text, nullable=False),
        sa.Column("justificativa_ent", sa.Text, nullable=False),
        sa.Column("ept_bottom_up", sa.Float),
        sa.Column("observacao", sa.Text),
        sa.Column("registrado_por", sa.Text, nullable=False),
        sa.Column("registrado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "vp >= 0 AND va >= 0 AND cr >= 0 AND ont > 0", name="ck_medicao_valores"
        ),
    )
    op.create_index("ix_medicao_projeto", "medicao", ["projeto", "data_corte"])
    # `prumo_somente_acrescimo()` vem da 0001: medição registrada não se reescreve nem se apaga.
    op.execute(
        "CREATE TRIGGER medicao_somente_acrescimo BEFORE UPDATE OR DELETE ON medicao "
        "FOR EACH ROW EXECUTE FUNCTION prumo_somente_acrescimo()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER medicao_somente_acrescimo ON medicao")
    op.drop_table("medicao")
