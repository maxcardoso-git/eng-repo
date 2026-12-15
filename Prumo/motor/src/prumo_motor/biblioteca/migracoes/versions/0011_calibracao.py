"""Calibração do G1 como dado: os limiares e a cadência de cada projeto, por versão.

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-12
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "calibracao",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("projeto", sa.Text, nullable=False),
        sa.Column("versao", sa.Integer, nullable=False),
        sa.Column("valores", JSONB, nullable=False),
        sa.Column("cadencia_dias", sa.Integer),
        sa.Column("vigente_desde", sa.Date, nullable=False),
        sa.Column("fonte", sa.Text, nullable=False),
        sa.Column("motivo", sa.Text, nullable=False),
        sa.Column("registrado_por", sa.Text, nullable=False),
        sa.Column("registrado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "versao >= 1 AND (cadencia_dias IS NULL OR cadencia_dias BETWEEN 7 AND 92)",
            name="ck_calibracao_valores",
        ),
        sa.UniqueConstraint("projeto", "versao", name="uq_calibracao_versao"),
    )
    # `prumo_somente_acrescimo()` vem da 0001: recalibrar é registrar a versão seguinte.
    op.execute(
        "CREATE TRIGGER calibracao_somente_acrescimo BEFORE UPDATE OR DELETE ON calibracao "
        "FOR EACH ROW EXECUTE FUNCTION prumo_somente_acrescimo()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER calibracao_somente_acrescimo ON calibracao")
    op.drop_table("calibracao")
