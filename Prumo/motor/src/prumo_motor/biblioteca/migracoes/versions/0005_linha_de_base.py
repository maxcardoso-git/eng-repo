"""Linha de base de custo por versão: o ONT só muda com a decisão registrada.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-12
"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "linha_de_base",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("projeto", sa.Text, nullable=False),
        sa.Column("versao", sa.Integer, nullable=False),
        sa.Column("ont", sa.Float, nullable=False),
        sa.Column("contingencia", sa.Float),
        sa.Column("vigente_desde", sa.Date, nullable=False),
        sa.Column("fonte", sa.Text, nullable=False),
        sa.Column("decisao", sa.Text),
        sa.Column("motivo", sa.Text, nullable=False),
        sa.Column("registrado_por", sa.Text, nullable=False),
        sa.Column("registrado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "ont > 0 AND (contingencia IS NULL OR contingencia >= 0) AND versao >= 1",
            name="ck_linha_de_base_valores",
        ),
        sa.CheckConstraint("versao = 1 OR decisao IS NOT NULL", name="ck_linha_de_base_decisao"),
        sa.UniqueConstraint("projeto", "versao", name="uq_linha_de_base_versao"),
    )
    # `prumo_somente_acrescimo()` vem da 0001: versão registrada não se reescreve nem se apaga —
    # mudar a linha de base é registrar a versão seguinte.
    op.execute(
        "CREATE TRIGGER linha_de_base_somente_acrescimo BEFORE UPDATE OR DELETE ON linha_de_base "
        "FOR EACH ROW EXECUTE FUNCTION prumo_somente_acrescimo()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER linha_de_base_somente_acrescimo ON linha_de_base")
    op.drop_table("linha_de_base")
