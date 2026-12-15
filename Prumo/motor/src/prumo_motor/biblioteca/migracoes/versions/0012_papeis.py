"""Papéis do projeto: quem é patrocinador, CCB, GP, PMO, aceitante — com a fonte.

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-12
"""

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "papel",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("projeto", sa.Text, nullable=False),
        sa.Column("papel", sa.Text, nullable=False),
        sa.Column("pessoa", sa.Text, nullable=False),
        sa.Column("ativo", sa.Boolean, nullable=False),
        sa.Column("desde", sa.Date, nullable=False),
        sa.Column("fonte", sa.Text, nullable=False),
        sa.Column("motivo", sa.Text),
        sa.Column("registrado_por", sa.Text, nullable=False),
        sa.Column("registrado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "papel IN ('patrocinador', 'ccb', 'gp', 'pmo', 'aceitante', 'parte_interessada')",
            name="ck_papel_papel",
        ),
    )
    op.create_index("ix_papel_projeto", "papel", ["projeto", "papel"])
    # `prumo_somente_acrescimo()` vem da 0001: retirar um papel é registrar a retirada.
    op.execute(
        "CREATE TRIGGER papel_somente_acrescimo BEFORE UPDATE OR DELETE ON papel "
        "FOR EACH ROW EXECUTE FUNCTION prumo_somente_acrescimo()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER papel_somente_acrescimo ON papel")
    op.drop_table("papel")
