"""Marcos do cronograma: a posição de cada um a cada status, com a fonte.

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-12
"""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "marco",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("projeto", sa.Text, nullable=False),
        sa.Column("codigo", sa.Text, nullable=False),
        sa.Column("nome", sa.Text, nullable=False),
        sa.Column("contratual", sa.Boolean, nullable=False),
        sa.Column("data_base", sa.Date, nullable=False),
        sa.Column("previsto", sa.Date),
        sa.Column("concluido_em", sa.Date),
        sa.Column("data_corte", sa.Date, nullable=False),
        sa.Column("fonte", sa.Text, nullable=False),
        sa.Column("decisao", sa.Text),
        sa.Column("observacao", sa.Text),
        sa.Column("registrado_por", sa.Text, nullable=False),
        sa.Column("registrado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "previsto IS NULL OR concluido_em IS NULL", name="ck_marco_previsto_ou_concluido"
        ),
    )
    op.create_index("ix_marco_projeto", "marco", ["projeto", "codigo"])
    # `prumo_somente_acrescimo()` vem da 0001: posição registrada não se reescreve.
    op.execute(
        "CREATE TRIGGER marco_somente_acrescimo BEFORE UPDATE OR DELETE ON marco "
        "FOR EACH ROW EXECUTE FUNCTION prumo_somente_acrescimo()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER marco_somente_acrescimo ON marco")
    op.drop_table("marco")
