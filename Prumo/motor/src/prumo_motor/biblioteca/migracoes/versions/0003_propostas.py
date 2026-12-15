"""Propostas de mudança no método, feitas pelo admin dos grafos.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-12
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

TRAVAS_SQL = (
    """
    CREATE FUNCTION prumo_proposta_so_avanca() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF TG_OP = 'DELETE' THEN
            RAISE EXCEPTION 'prumo: proposta não se apaga — recusa-se'
                USING ERRCODE = 'restrict_violation';
        END IF;
        IF (NEW.id, NEW.arquivo, NEW.base_sha256, NEW.base, NEW.texto, NEW.motivo, NEW.autor,
            NEW.autor_id, NEW.criado_em)
           IS DISTINCT FROM
           (OLD.id, OLD.arquivo, OLD.base_sha256, OLD.base, OLD.texto, OLD.motivo, OLD.autor,
            OLD.autor_id, OLD.criado_em) THEN
            RAISE EXCEPTION 'prumo: o texto e o motivo da proposta % não mudam', OLD.id
                USING ERRCODE = 'restrict_violation';
        END IF;
        IF NOT ((OLD.estado = 'aberta' AND NEW.estado IN ('aprovada', 'recusada')
                 AND NEW.decidido_por IS NOT NULL AND NEW.decidido_em IS NOT NULL)
             OR (OLD.estado = 'aprovada' AND NEW.estado = 'publicada'
                 AND (NEW.decidido_por, NEW.decidido_por_id, NEW.decidido_em, NEW.motivo_decisao)
                     IS NOT DISTINCT FROM
                     (OLD.decidido_por, OLD.decidido_por_id, OLD.decidido_em, OLD.motivo_decisao)
                 AND NEW.publicado_em IS NOT NULL AND NEW.commit IS NOT NULL)) THEN
            RAISE EXCEPTION 'prumo: a proposta % não volta nem pula etapa (% -> %)',
                OLD.id, OLD.estado, NEW.estado
                USING ERRCODE = 'restrict_violation';
        END IF;
        RETURN NEW;
    END $$
    """,
    "CREATE TRIGGER proposta_metodo_so_avanca BEFORE UPDATE OR DELETE ON proposta_metodo "
    "FOR EACH ROW EXECUTE FUNCTION prumo_proposta_so_avanca()",
)


def upgrade() -> None:
    op.create_table(
        "proposta_metodo",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("arquivo", sa.Text, nullable=False),
        sa.Column("base_sha256", sa.Text, nullable=False),
        sa.Column("base", sa.Text, nullable=False),
        sa.Column("texto", sa.Text, nullable=False),
        sa.Column("motivo", sa.Text, nullable=False),
        sa.Column("autor", sa.Text, nullable=False),
        sa.Column("autor_id", sa.Text, nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("estado", sa.Text, nullable=False),
        sa.Column("decidido_por", sa.Text),
        sa.Column("decidido_por_id", sa.Text),
        sa.Column("decidido_em", sa.DateTime(timezone=True)),
        sa.Column("motivo_decisao", sa.Text),
        sa.Column("publicado_em", sa.DateTime(timezone=True)),
        sa.Column("ramo", sa.Text),
        sa.Column("commit", sa.Text),
        sa.CheckConstraint(
            "estado IN ('aberta', 'aprovada', 'recusada', 'publicada')",
            name="ck_proposta_estado",
        ),
    )
    op.create_index("ix_proposta_arquivo", "proposta_metodo", ["arquivo"])
    for sql in TRAVAS_SQL:
        op.execute(sql)


def downgrade() -> None:
    op.execute("DROP TRIGGER proposta_metodo_so_avanca ON proposta_metodo")
    op.execute("DROP FUNCTION prumo_proposta_so_avanca()")
    op.drop_table("proposta_metodo")
