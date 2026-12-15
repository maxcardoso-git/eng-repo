"""Biblioteca do projeto: catálogo, versões, linhagem, histórico, pendências e varreduras.

Revision ID: 0001
Revises:
Create Date: 2026-12-11
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

# Travas congeladas aqui: migração não importa o esquema vivo, senão muda quando ele muda.
SOMENTE_ACRESCIMO = ("versao", "base", "aprovacao", "evento", "avaliacao", "varredura")

TRAVAS_SQL = (
    """
    CREATE FUNCTION prumo_somente_acrescimo() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        RAISE EXCEPTION 'prumo: % é somente acréscimo — versões e histórico são imutáveis',
            TG_TABLE_NAME USING ERRCODE = 'restrict_violation';
    END $$
    """,
    *(
        f"CREATE TRIGGER {t}_somente_acrescimo BEFORE UPDATE OR DELETE ON {t} "
        "FOR EACH ROW EXECUTE FUNCTION prumo_somente_acrescimo()"
        for t in SOMENTE_ACRESCIMO
    ),
    """
    CREATE FUNCTION prumo_artefato_nao_se_apaga() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        RAISE EXCEPTION 'prumo: artefato não se apaga — arquive ou supere'
            USING ERRCODE = 'restrict_violation';
    END $$
    """,
    "CREATE TRIGGER artefato_nao_se_apaga BEFORE DELETE ON artefato "
    "FOR EACH ROW EXECUTE FUNCTION prumo_artefato_nao_se_apaga()",
    """
    CREATE FUNCTION prumo_pendencia_so_encerra() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF TG_OP = 'DELETE' THEN
            RAISE EXCEPTION 'prumo: pendência não se apaga — encerra-se com resolução'
                USING ERRCODE = 'restrict_violation';
        END IF;
        IF OLD.estado <> 'aberta' THEN
            RAISE EXCEPTION 'prumo: pendência #% já está encerrada', OLD.numero
                USING ERRCODE = 'restrict_violation';
        END IF;
        IF (NEW.projeto_id, NEW.numero, NEW.tipo, NEW.descricao, NEW.por_que_importa,
            NEW.consequencia, NEW.dono, NEW.prazo, NEW.aberta_em, NEW.gate, NEW.ref_id,
            NEW.ref_versao, NEW.caminho_esperado)
           IS DISTINCT FROM
           (OLD.projeto_id, OLD.numero, OLD.tipo, OLD.descricao, OLD.por_que_importa,
            OLD.consequencia, OLD.dono, OLD.prazo, OLD.aberta_em, OLD.gate, OLD.ref_id,
            OLD.ref_versao, OLD.caminho_esperado) THEN
            RAISE EXCEPTION 'prumo: pendência só muda para ser encerrada'
                USING ERRCODE = 'restrict_violation';
        END IF;
        RETURN NEW;
    END $$
    """,
    "CREATE TRIGGER pendencia_so_encerra BEFORE UPDATE OR DELETE ON pendencia "
    "FOR EACH ROW EXECUTE FUNCTION prumo_pendencia_so_encerra()",
)

REMOVER_TRAVAS_SQL = (
    "DROP FUNCTION IF EXISTS prumo_somente_acrescimo() CASCADE",
    "DROP FUNCTION IF EXISTS prumo_artefato_nao_se_apaga() CASCADE",
    "DROP FUNCTION IF EXISTS prumo_pendencia_so_encerra() CASCADE",
)


def _gravado_em() -> sa.Column:
    return sa.Column(
        "gravado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    )


def upgrade() -> None:
    op.create_table(
        "projeto",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("slug", sa.Text, nullable=False, unique=True),
        sa.Column("nome", sa.Text, nullable=False),
        sa.Column("curador", sa.Text, nullable=False),
        sa.Column("criado_em", sa.Date, nullable=False),
    )
    op.create_table(
        "artefato",
        sa.Column("projeto_id", sa.Integer, sa.ForeignKey("projeto.id"), primary_key=True),
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("tipo", sa.Text, nullable=False),
        sa.Column("estado", sa.Text, nullable=False),
        sa.Column("superado_por_id", sa.Text),
        sa.Column("superado_por_versao", sa.Integer),
        sa.Column("saida_em", sa.Date),
        sa.Column("motivo_saida", sa.Text),
        sa.CheckConstraint(
            "estado IN ('Rascunho', 'Em revisão', 'Aprovado', 'Superado', 'Arquivado')",
            name="ck_artefato_estado",
        ),
    )
    op.create_table(
        "versao",
        sa.Column("projeto_id", sa.Integer, primary_key=True),
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("numero", sa.Integer, primary_key=True),
        sa.Column("documento", sa.Text, nullable=False),
        sa.Column("tipo", sa.Text, nullable=False),
        sa.Column("data_inclusao", sa.Date, nullable=False),
        sa.Column("motivador_categoria", sa.Text, nullable=False),
        sa.Column("motivador_descricao", sa.Text, nullable=False),
        sa.Column("autor", sa.Text, nullable=False),
        sa.Column("classificacao", sa.Text, nullable=False),
        sa.Column("conteudo", sa.Text, nullable=False),
        sa.Column("gate", sa.Text),
        sa.Column("data_evento", sa.Date),
        sa.Column("data_inferida", sa.Text),
        sa.Column("base_nao_rastreada", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("precedencia", sa.Text),
        sa.Column("ponteiro_onde_esta", sa.Text),
        sa.Column("ponteiro_quem_da_acesso", sa.Text),
        sa.Column("ponteiro_data_consulta", sa.Date),
        sa.Column("ponteiro_resumo", sa.Text),
        _gravado_em(),
        sa.ForeignKeyConstraint(["projeto_id", "id"], ["artefato.projeto_id", "artefato.id"]),
    )
    op.create_table(
        "base",
        sa.Column("projeto_id", sa.Integer, primary_key=True),
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("numero", sa.Integer, primary_key=True),
        sa.Column("ordem", sa.Integer, primary_key=True),
        sa.Column("base_id", sa.Text, nullable=False),
        sa.Column("base_versao", sa.Integer, nullable=False),
        sa.ForeignKeyConstraint(
            ["projeto_id", "id", "numero"], ["versao.projeto_id", "versao.id", "versao.numero"]
        ),
    )
    op.create_table(
        "aprovacao",
        sa.Column("projeto_id", sa.Integer, primary_key=True),
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("numero", sa.Integer, primary_key=True),
        sa.Column("aprovador", sa.Text, nullable=False),
        _gravado_em(),
        sa.ForeignKeyConstraint(
            ["projeto_id", "id", "numero"], ["versao.projeto_id", "versao.id", "versao.numero"]
        ),
    )
    op.create_table(
        "evento",
        sa.Column("seq", sa.BigInteger, sa.Identity(), primary_key=True),
        sa.Column("projeto_id", sa.Integer, sa.ForeignKey("projeto.id"), nullable=False),
        sa.Column("data", sa.Date, nullable=False),
        sa.Column("tipo", sa.Text, nullable=False),
        sa.Column("id", sa.Text),
        sa.Column("versao", sa.Integer),
        sa.Column("motivador", sa.Text, nullable=False),
        sa.Column("bases", sa.Text, nullable=False),
        sa.Column("solicitado_por", sa.Text, nullable=False),
        sa.Column("gate", sa.Text),
        _gravado_em(),
    )
    op.create_index("ix_evento_projeto", "evento", ["projeto_id", "seq"])
    op.create_table(
        "avaliacao",
        sa.Column("seq", sa.BigInteger, sa.Identity(), primary_key=True),
        sa.Column("projeto_id", sa.Integer, sa.ForeignKey("projeto.id"), nullable=False),
        sa.Column("data", sa.Date, nullable=False),
        sa.Column("derivado_id", sa.Text, nullable=False),
        sa.Column("derivado_versao", sa.Integer, nullable=False),
        sa.Column("base_id", sa.Text, nullable=False),
        sa.Column("base_versao", sa.Integer, nullable=False),
        sa.Column("classificacao", sa.Text, nullable=False),
        sa.Column("avaliado_por", sa.Text, nullable=False),
        _gravado_em(),
    )
    op.create_index("ix_avaliacao_projeto", "avaliacao", ["projeto_id", "seq"])
    op.create_table(
        "pendencia",
        sa.Column("projeto_id", sa.Integer, sa.ForeignKey("projeto.id"), primary_key=True),
        sa.Column("numero", sa.Integer, primary_key=True),
        sa.Column("tipo", sa.Text, nullable=False),
        sa.Column("descricao", sa.Text, nullable=False),
        sa.Column("por_que_importa", sa.Text, nullable=False),
        sa.Column("consequencia", sa.Text, nullable=False),
        sa.Column("dono", sa.Text, nullable=False),
        sa.Column("prazo", sa.Date, nullable=False),
        sa.Column("aberta_em", sa.Date),
        sa.Column("gate", sa.Text),
        sa.Column("ref_id", sa.Text),
        sa.Column("ref_versao", sa.Integer),
        sa.Column("caminho_esperado", sa.Text),
        sa.Column("estado", sa.Text, nullable=False),
        sa.Column("resolucao", sa.Text),
        sa.Column("encerrada_em", sa.Date),
        sa.CheckConstraint(
            "estado IN ('aberta', 'resolvida', 'não reconstituível')", name="ck_pendencia_estado"
        ),
        sa.CheckConstraint(
            "estado = 'aberta' OR (resolucao IS NOT NULL AND encerrada_em IS NOT NULL)",
            name="ck_pendencia_encerrada_com_resolucao",
        ),
    )
    op.create_table(
        "varredura",
        sa.Column("seq", sa.BigInteger, sa.Identity(), primary_key=True),
        sa.Column("projeto_id", sa.Integer, sa.ForeignKey("projeto.id"), nullable=False),
        sa.Column("data", sa.Date, nullable=False),
        sa.Column("gate", sa.Text, nullable=False),
        sa.Column("conclusao", sa.Text, nullable=False),
        sa.Column("vigentes", sa.Integer, nullable=False),
        sa.Column("pendencias_abertas", sa.Integer, nullable=False),
        sa.Column("verificacoes", JSONB, nullable=False),
        _gravado_em(),
    )
    op.create_index("ix_varredura_projeto", "varredura", ["projeto_id", "seq"])
    for sql in TRAVAS_SQL:
        op.execute(sql)


def downgrade() -> None:
    for sql in REMOVER_TRAVAS_SQL:
        op.execute(sql)
    for tabela in (
        "varredura",
        "pendencia",
        "avaliacao",
        "evento",
        "aprovacao",
        "base",
        "versao",
        "artefato",
        "projeto",
    ):
        op.drop_table(tabela)
