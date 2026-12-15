"""API: ritos abertos, tokens, auditoria e arquivos lidos.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-11
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

# `prumo_somente_acrescimo()` vem da 0001.
SOMENTE_ACRESCIMO = ("rito", "auditoria", "arquivo")

TRAVAS_SQL = (
    *(
        f"CREATE TRIGGER {t}_somente_acrescimo BEFORE UPDATE OR DELETE ON {t} "
        "FOR EACH ROW EXECUTE FUNCTION prumo_somente_acrescimo()"
        for t in SOMENTE_ACRESCIMO
    ),
    """
    CREATE FUNCTION prumo_token_so_revoga() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF TG_OP = 'DELETE' THEN
            RAISE EXCEPTION 'prumo: token não se apaga — revoga-se'
                USING ERRCODE = 'restrict_violation';
        END IF;
        IF OLD.revogado_em IS NOT NULL THEN
            RAISE EXCEPTION 'prumo: token % já está revogado', OLD.prefixo
                USING ERRCODE = 'restrict_violation';
        END IF;
        IF NEW.revogado_em IS NULL
           OR (NEW.prefixo, NEW.hash, NEW.nome, NEW.tipo, NEW.escopos, NEW.criado_por,
               NEW.criado_em)
              IS DISTINCT FROM
              (OLD.prefixo, OLD.hash, OLD.nome, OLD.tipo, OLD.escopos, OLD.criado_por,
               OLD.criado_em) THEN
            RAISE EXCEPTION 'prumo: token só muda para ser revogado'
                USING ERRCODE = 'restrict_violation';
        END IF;
        RETURN NEW;
    END $$
    """,
    "CREATE TRIGGER token_api_so_revoga BEFORE UPDATE OR DELETE ON token_api "
    "FOR EACH ROW EXECUTE FUNCTION prumo_token_so_revoga()",
)

REMOVER_TRAVAS_SQL = (
    "DROP TRIGGER token_api_so_revoga ON token_api",
    "DROP FUNCTION prumo_token_so_revoga()",
    *(f"DROP TRIGGER {t}_somente_acrescimo ON {t}" for t in SOMENTE_ACRESCIMO),
)


def upgrade() -> None:
    op.create_table(
        "rito",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("tipo", sa.Text, nullable=False),
        sa.Column("projeto", sa.Text, nullable=False),
        sa.Column("criado_por", sa.Text, nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("tipo IN ('entrada', 'pedido')", name="ck_rito_tipo"),
    )
    op.create_index("ix_rito_projeto", "rito", ["projeto"])
    op.create_table(
        "token_api",
        sa.Column("prefixo", sa.Text, primary_key=True),
        sa.Column("hash", sa.Text, nullable=False, unique=True),
        sa.Column("nome", sa.Text, nullable=False),
        sa.Column("tipo", sa.Text, nullable=False),
        sa.Column("escopos", JSONB, nullable=False),
        sa.Column("criado_por", sa.Text, nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revogado_em", sa.DateTime(timezone=True)),
        sa.CheckConstraint("tipo IN ('pessoa', 'servico')", name="ck_token_tipo"),
    )
    op.create_table(
        "auditoria",
        sa.Column("seq", sa.BigInteger, sa.Identity(), primary_key=True),
        sa.Column("em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("principal", sa.Text),
        sa.Column("nome", sa.Text),
        sa.Column("origem", sa.Text),
        sa.Column("metodo", sa.Text, nullable=False),
        sa.Column("caminho", sa.Text, nullable=False),
        sa.Column("status", sa.Integer, nullable=False),
        sa.Column("corpo_sha256", sa.Text),
        sa.Column("rito_id", sa.Text),
        sa.Column("detalhe", JSONB),
    )
    op.create_index("ix_auditoria_rito", "auditoria", ["rito_id"])
    op.create_table(
        "arquivo",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("nome_arquivo", sa.Text, nullable=False),
        sa.Column("tipo", sa.Text, nullable=False),
        sa.Column("sha256", sa.Text, nullable=False),
        sa.Column("tamanho", sa.BigInteger, nullable=False),
        sa.Column("paginas", sa.Integer),
        sa.Column("conteudo", sa.Text),
        sa.Column("motivo", sa.Text),
        sa.Column("avisos", JSONB, nullable=False),
        sa.Column("enviado_por", sa.Text, nullable=False),
        sa.Column("enviado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(conteudo IS NULL) <> (motivo IS NULL)", name="ck_arquivo_lido_ou_motivo"
        ),
    )
    for sql in TRAVAS_SQL:
        op.execute(sql)


def downgrade() -> None:
    for sql in REMOVER_TRAVAS_SQL:
        op.execute(sql)
    for tabela in ("arquivo", "auditoria", "token_api", "rito"):
        op.drop_table(tabela)
