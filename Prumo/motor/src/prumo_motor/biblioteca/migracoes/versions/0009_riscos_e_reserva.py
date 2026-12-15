"""Riscos e reserva como dado: a reavaliação de cada risco e cada uso de reserva, com a fonte.

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-12
"""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "risco_posicao",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("projeto", sa.Text, nullable=False),
        sa.Column("codigo", sa.Text, nullable=False),
        sa.Column("descricao", sa.Text, nullable=False),
        sa.Column("nota_p", sa.Integer, nullable=False),
        sa.Column("nota_i", sa.Integer, nullable=False),
        sa.Column("impacto", sa.Float),
        sa.Column("dono", sa.Text),
        sa.Column("estrategia", sa.Text),
        sa.Column("resposta", sa.Text),
        sa.Column("com_resposta", sa.Boolean, nullable=False),
        sa.Column("decisao_ccb", sa.Text),
        sa.Column("situacao", sa.Text, nullable=False),
        sa.Column("data", sa.Date, nullable=False),
        sa.Column("fonte", sa.Text, nullable=False),
        sa.Column("registrado_por", sa.Text, nullable=False),
        sa.Column("registrado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "nota_p BETWEEN 1 AND 5 AND nota_i BETWEEN 1 AND 5 "
            "AND (impacto IS NULL OR impacto >= 0)",
            name="ck_risco_notas",
        ),
        sa.CheckConstraint(
            "situacao IN ('aberto', 'materializado', 'encerrado')", name="ck_risco_situacao"
        ),
    )
    op.create_index("ix_risco_projeto", "risco_posicao", ["projeto", "codigo"])
    op.create_table(
        "reserva_movimento",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("projeto", sa.Text, nullable=False),
        sa.Column("data", sa.Date, nullable=False),
        sa.Column("valor", sa.Float, nullable=False),
        sa.Column("tipo", sa.Text, nullable=False),
        sa.Column("risco", sa.Text),
        sa.Column("justificativa", sa.Text, nullable=False),
        sa.Column("fonte", sa.Text, nullable=False),
        sa.Column("decisao", sa.Text),
        sa.Column("registrado_por", sa.Text, nullable=False),
        sa.Column("registrado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("valor > 0", name="ck_reserva_valor"),
        sa.CheckConstraint("tipo IN ('contingencia', 'gerenciamento')", name="ck_reserva_tipo"),
        sa.CheckConstraint(
            "tipo = 'contingencia' OR decisao IS NOT NULL", name="ck_reserva_decisao"
        ),
    )
    op.create_index("ix_reserva_projeto", "reserva_movimento", ["projeto", "data"])
    # `prumo_somente_acrescimo()` vem da 0001: reavaliação e uso de reserva não se reescrevem.
    for tabela in ("risco_posicao", "reserva_movimento"):
        op.execute(
            f"CREATE TRIGGER {tabela}_somente_acrescimo BEFORE UPDATE OR DELETE ON {tabela} "
            "FOR EACH ROW EXECUTE FUNCTION prumo_somente_acrescimo()"
        )


def downgrade() -> None:
    for tabela in ("risco_posicao", "reserva_movimento"):
        op.execute(f"DROP TRIGGER {tabela}_somente_acrescimo ON {tabela}")
        op.drop_table(tabela)
