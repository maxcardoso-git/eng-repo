"""Rito Encerramento (G4): mais um tipo de rito no registro.

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-12
"""

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("ck_rito_tipo", "rito", type_="check")
    op.create_check_constraint(
        "ck_rito_tipo", "rito", "tipo IN ('entrada', 'pedido', 'controle', 'encerramento')"
    )


def downgrade() -> None:
    op.drop_constraint("ck_rito_tipo", "rito", type_="check")
    op.create_check_constraint("ck_rito_tipo", "rito", "tipo IN ('entrada', 'pedido', 'controle')")
