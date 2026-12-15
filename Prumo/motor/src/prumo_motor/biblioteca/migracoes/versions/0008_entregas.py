"""Entregas e aceite: a regra de medição do VA e a cadeia 8.3 → 5.5, passo a passo.

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-12
"""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "entrega_evento",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("projeto", sa.Text, nullable=False),
        sa.Column("codigo", sa.Text, nullable=False),
        sa.Column("evento", sa.Text, nullable=False),
        sa.Column("data", sa.Date, nullable=False),
        sa.Column("fonte", sa.Text, nullable=False),
        sa.Column("nome", sa.Text),
        sa.Column("valor", sa.Float),
        sa.Column("regra", sa.Text),
        sa.Column("percentual", sa.Float),
        sa.Column("quem", sa.Text),
        sa.Column("decisao", sa.Text),
        sa.Column("observacao", sa.Text),
        sa.Column("registrado_por", sa.Text, nullable=False),
        sa.Column("registrado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "evento IN ('planejada', 'iniciada', 'percentual', 'verificada', 'aceita')",
            name="ck_entrega_evento",
        ),
        sa.CheckConstraint(
            "regra IS NULL OR regra IN ('0/100', '50/50', 'percentual')", name="ck_entrega_regra"
        ),
        sa.CheckConstraint(
            "(valor IS NULL OR valor > 0) AND (percentual IS NULL OR "
            "(percentual >= 0 AND percentual <= 1))",
            name="ck_entrega_valores",
        ),
    )
    op.create_index("ix_entrega_projeto", "entrega_evento", ["projeto", "codigo"])
    # `prumo_somente_acrescimo()` vem da 0001: passo registrado não se reescreve.
    op.execute(
        "CREATE TRIGGER entrega_evento_somente_acrescimo BEFORE UPDATE OR DELETE ON "
        "entrega_evento FOR EACH ROW EXECUTE FUNCTION prumo_somente_acrescimo()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER entrega_evento_somente_acrescimo ON entrega_evento")
    op.drop_table("entrega_evento")
