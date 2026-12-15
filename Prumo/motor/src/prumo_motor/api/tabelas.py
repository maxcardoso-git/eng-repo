"""Tabelas da API, no mesmo esquema e na mesma história de migrações da biblioteca.

- `rito`: quem abriu cada rito, de que tipo, em que projeto — somente acréscimo. O andamento do
  rito mora no checkpointer do LangGraph (esquema `langgraph`), não aqui.
- `token_api`: tokens de serviço e de pessoa. Guarda o SHA-256, nunca o token; só muda para ser
  revogado.
- `auditoria`: cada operação (o que não é leitura) e cada acesso negado — somente acréscimo.
  Guarda o SHA-256 do corpo, não o corpo.
- `arquivo`: o texto extraído de cada arquivo enviado, ou o motivo de não se ler — somente
  acréscimo. Os bytes originais não ficam; o SHA-256 os identifica.
- `proposta_metodo`: proposta de mudança num arquivo do método (um `SKILL.md`, a constituição,
  `comum/*.md`). O texto proposto e o motivo não mudam; o estado só avança (aberta → aprovada ou
  recusada; aprovada → publicada), cada passo com quem e quando (migração 0003).
- `medicao`: medição do período de um projeto (VP, VA, CR, ONT na data de corte), com o status
  (CTL) de onde os números saíram e a fórmula de ENT declarada — somente acréscimo; corrigir é
  registrar outra na mesma data de corte, que retifica a anterior (migração 0004).
- `papel`: quem tem qual papel em cada projeto (patrocinador, CCB, GP, PMO, aceitante, parte
  interessada) — atribuir e retirar, cada um com a fonte; o último de cada pessoa e papel vale —
  somente acréscimo.
- `quorum_ccb`: quantos membros do CCB precisam estar na ata para a decisão valer, por versão,
  com a fonte; sem registro, vale 1 e a ata diz que não está formalizado — somente acréscimo;
- `calibracao`: os limiares calibrados no G1 (ou ratificados na GA) por versão, com a cadência
  e a fonte — somente acréscimo; sem calibração, valem os defaults do framework.
- `risco_posicao`: cada reavaliação de um risco — notas de P e I, dono, resposta, situação
  (aberto, materializado, encerrado) — com a fonte; a última vale — somente acréscimo.
- `reserva_movimento`: cada uso de reserva — contingência (de um risco identificado) ou de
  gerenciamento (só com a decisão do patrocinador) —, com valor, justificativa e fonte.
- `entrega_evento`: a vida de cada entrega — planejada (valor e regra de medição do VA),
  iniciada, percentual físico, verificada (8.3), aceita (5.5) —, cada passo com a fonte; o VA
  reconhecido sai daqui pela regra — somente acréscimo.
- `marco`: a posição de cada marco do cronograma a cada status — data-base, previsto ou
  realizado, com a fonte; mudar a data-base pede a ata da decisão — somente acréscimo.
- `linha_de_base`: a linha de base de custo de cada projeto, por versão (ONT, contingência, desde
  quando vale), com o documento de custos aprovado de onde saiu e, da segunda versão em diante, a
  ata da decisão que a mudou — somente acréscimo.

Este módulo registra as tabelas no `metadata` da biblioteca ao ser importado; `migracoes/env.py`
e os testes o importam.
"""

from __future__ import annotations

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Float,
    Identity,
    Index,
    Integer,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB

from prumo_motor.biblioteca.postgres import metadata

rito = Table(
    "rito",
    metadata,
    Column("id", Text, primary_key=True),
    Column("tipo", Text, nullable=False),
    Column("projeto", Text, nullable=False),
    Column("criado_por", Text, nullable=False),
    Column("criado_em", DateTime(timezone=True), nullable=False),
    CheckConstraint(
        "tipo IN ('entrada', 'pedido', 'controle', 'encerramento')", name="ck_rito_tipo"
    ),
    Index("ix_rito_projeto", "projeto"),
)

token_api = Table(
    "token_api",
    metadata,
    Column("prefixo", Text, primary_key=True),
    Column("hash", Text, nullable=False, unique=True),
    Column("nome", Text, nullable=False),
    Column("tipo", Text, nullable=False),
    Column("escopos", JSONB, nullable=False),
    Column("criado_por", Text, nullable=False),
    Column("criado_em", DateTime(timezone=True), nullable=False),
    Column("revogado_em", DateTime(timezone=True)),
    CheckConstraint("tipo IN ('pessoa', 'servico')", name="ck_token_tipo"),
)

auditoria = Table(
    "auditoria",
    metadata,
    Column("seq", BigInteger, Identity(), primary_key=True),
    Column("em", DateTime(timezone=True), nullable=False),
    Column("principal", Text),
    Column("nome", Text),
    Column("origem", Text),
    Column("metodo", Text, nullable=False),
    Column("caminho", Text, nullable=False),
    Column("status", Integer, nullable=False),
    Column("corpo_sha256", Text),
    Column("rito_id", Text),
    Column("detalhe", JSONB),
    Index("ix_auditoria_rito", "rito_id"),
)

arquivo = Table(
    "arquivo",
    metadata,
    Column("id", Text, primary_key=True),
    Column("nome_arquivo", Text, nullable=False),
    Column("tipo", Text, nullable=False),
    Column("sha256", Text, nullable=False),
    Column("tamanho", BigInteger, nullable=False),
    Column("paginas", Integer),
    Column("conteudo", Text),
    Column("motivo", Text),
    Column("avisos", JSONB, nullable=False),
    Column("enviado_por", Text, nullable=False),
    Column("enviado_em", DateTime(timezone=True), nullable=False),
    CheckConstraint("(conteudo IS NULL) <> (motivo IS NULL)", name="ck_arquivo_lido_ou_motivo"),
)

proposta_metodo = Table(
    "proposta_metodo",
    metadata,
    Column("id", Integer, Identity(), primary_key=True),
    Column("arquivo", Text, nullable=False),
    Column("base_sha256", Text, nullable=False),
    Column("base", Text, nullable=False),
    Column("texto", Text, nullable=False),
    Column("motivo", Text, nullable=False),
    Column("autor", Text, nullable=False),
    Column("autor_id", Text, nullable=False),
    Column("criado_em", DateTime(timezone=True), nullable=False),
    Column("estado", Text, nullable=False),
    Column("decidido_por", Text),
    Column("decidido_por_id", Text),
    Column("decidido_em", DateTime(timezone=True)),
    Column("motivo_decisao", Text),
    Column("publicado_em", DateTime(timezone=True)),
    Column("ramo", Text),
    Column("commit", Text),
    CheckConstraint(
        "estado IN ('aberta', 'aprovada', 'recusada', 'publicada')", name="ck_proposta_estado"
    ),
    Index("ix_proposta_arquivo", "arquivo"),
)

medicao = Table(
    "medicao",
    metadata,
    Column("id", Integer, Identity(), primary_key=True),
    Column("projeto", Text, nullable=False),
    Column("data_corte", Date, nullable=False),
    Column("vp", Float, nullable=False),
    Column("va", Float, nullable=False),
    Column("cr", Float, nullable=False),
    Column("ont", Float, nullable=False),
    Column("fonte", Text, nullable=False),
    Column("formula_ent", Text, nullable=False),
    Column("justificativa_ent", Text, nullable=False),
    Column("ept_bottom_up", Float),
    Column("observacao", Text),
    Column("registrado_por", Text, nullable=False),
    Column("registrado_em", DateTime(timezone=True), nullable=False),
    CheckConstraint("vp >= 0 AND va >= 0 AND cr >= 0 AND ont > 0", name="ck_medicao_valores"),
    Index("ix_medicao_projeto", "projeto", "data_corte"),
)

linha_de_base = Table(
    "linha_de_base",
    metadata,
    Column("id", Integer, Identity(), primary_key=True),
    Column("projeto", Text, nullable=False),
    Column("versao", Integer, nullable=False),
    Column("ont", Float, nullable=False),
    Column("contingencia", Float),
    Column("vigente_desde", Date, nullable=False),
    Column("fonte", Text, nullable=False),
    Column("decisao", Text),
    Column("motivo", Text, nullable=False),
    Column("registrado_por", Text, nullable=False),
    Column("registrado_em", DateTime(timezone=True), nullable=False),
    CheckConstraint(
        "ont > 0 AND (contingencia IS NULL OR contingencia >= 0) AND versao >= 1",
        name="ck_linha_de_base_valores",
    ),
    CheckConstraint("versao = 1 OR decisao IS NOT NULL", name="ck_linha_de_base_decisao"),
    UniqueConstraint("projeto", "versao", name="uq_linha_de_base_versao"),
)

marco = Table(
    "marco",
    metadata,
    Column("id", Integer, Identity(), primary_key=True),
    Column("projeto", Text, nullable=False),
    Column("codigo", Text, nullable=False),
    Column("nome", Text, nullable=False),
    Column("contratual", Boolean, nullable=False),
    Column("data_base", Date, nullable=False),
    Column("previsto", Date),
    Column("concluido_em", Date),
    Column("data_corte", Date, nullable=False),
    Column("fonte", Text, nullable=False),
    Column("decisao", Text),
    Column("observacao", Text),
    Column("registrado_por", Text, nullable=False),
    Column("registrado_em", DateTime(timezone=True), nullable=False),
    CheckConstraint(
        "previsto IS NULL OR concluido_em IS NULL", name="ck_marco_previsto_ou_concluido"
    ),
    Index("ix_marco_projeto", "projeto", "codigo"),
)

entrega_evento = Table(
    "entrega_evento",
    metadata,
    Column("id", Integer, Identity(), primary_key=True),
    Column("projeto", Text, nullable=False),
    Column("codigo", Text, nullable=False),
    Column("evento", Text, nullable=False),
    Column("data", Date, nullable=False),
    Column("fonte", Text, nullable=False),
    Column("nome", Text),
    Column("valor", Float),
    Column("regra", Text),
    Column("percentual", Float),
    Column("quem", Text),
    Column("decisao", Text),
    Column("observacao", Text),
    Column("registrado_por", Text, nullable=False),
    Column("registrado_em", DateTime(timezone=True), nullable=False),
    CheckConstraint(
        "evento IN ('planejada', 'iniciada', 'percentual', 'verificada', 'aceita')",
        name="ck_entrega_evento",
    ),
    CheckConstraint(
        "regra IS NULL OR regra IN ('0/100', '50/50', 'percentual')", name="ck_entrega_regra"
    ),
    CheckConstraint(
        "(valor IS NULL OR valor > 0) AND (percentual IS NULL OR "
        "(percentual >= 0 AND percentual <= 1))",
        name="ck_entrega_valores",
    ),
    Index("ix_entrega_projeto", "projeto", "codigo"),
)

risco_posicao = Table(
    "risco_posicao",
    metadata,
    Column("id", Integer, Identity(), primary_key=True),
    Column("projeto", Text, nullable=False),
    Column("codigo", Text, nullable=False),
    Column("descricao", Text, nullable=False),
    Column("nota_p", Integer, nullable=False),
    Column("nota_i", Integer, nullable=False),
    Column("impacto", Float),
    Column("dono", Text),
    Column("estrategia", Text),
    Column("resposta", Text),
    Column("com_resposta", Boolean, nullable=False),
    Column("decisao_ccb", Text),
    Column("situacao", Text, nullable=False),
    Column("data", Date, nullable=False),
    Column("fonte", Text, nullable=False),
    Column("registrado_por", Text, nullable=False),
    Column("registrado_em", DateTime(timezone=True), nullable=False),
    CheckConstraint(
        "nota_p BETWEEN 1 AND 5 AND nota_i BETWEEN 1 AND 5 AND (impacto IS NULL OR impacto >= 0)",
        name="ck_risco_notas",
    ),
    CheckConstraint(
        "situacao IN ('aberto', 'materializado', 'encerrado')", name="ck_risco_situacao"
    ),
    Index("ix_risco_projeto", "projeto", "codigo"),
)

papel = Table(
    "papel",
    metadata,
    Column("id", Integer, Identity(), primary_key=True),
    Column("projeto", Text, nullable=False),
    Column("papel", Text, nullable=False),
    Column("pessoa", Text, nullable=False),
    Column("ativo", Boolean, nullable=False),
    Column("desde", Date, nullable=False),
    Column("fonte", Text, nullable=False),
    Column("motivo", Text),
    Column("registrado_por", Text, nullable=False),
    Column("registrado_em", DateTime(timezone=True), nullable=False),
    CheckConstraint(
        "papel IN ('patrocinador', 'ccb', 'gp', 'pmo', 'aceitante', 'parte_interessada')",
        name="ck_papel_papel",
    ),
    Index("ix_papel_projeto", "projeto", "papel"),
)

quorum_ccb = Table(
    "quorum_ccb",
    metadata,
    Column("id", Integer, Identity(), primary_key=True),
    Column("projeto", Text, nullable=False),
    Column("versao", Integer, nullable=False),
    Column("quorum", Integer, nullable=False),
    Column("vigente_desde", Date, nullable=False),
    Column("fonte", Text, nullable=False),
    Column("motivo", Text, nullable=False),
    Column("registrado_por", Text, nullable=False),
    Column("registrado_em", DateTime(timezone=True), nullable=False),
    CheckConstraint("versao >= 1 AND quorum BETWEEN 1 AND 9", name="ck_quorum_ccb_valores"),
    UniqueConstraint("projeto", "versao", name="uq_quorum_ccb_versao"),
)

calibracao = Table(
    "calibracao",
    metadata,
    Column("id", Integer, Identity(), primary_key=True),
    Column("projeto", Text, nullable=False),
    Column("versao", Integer, nullable=False),
    Column("valores", JSONB, nullable=False),
    Column("cadencia_dias", Integer),
    Column("vigente_desde", Date, nullable=False),
    Column("fonte", Text, nullable=False),
    Column("motivo", Text, nullable=False),
    Column("registrado_por", Text, nullable=False),
    Column("registrado_em", DateTime(timezone=True), nullable=False),
    CheckConstraint(
        "versao >= 1 AND (cadencia_dias IS NULL OR cadencia_dias BETWEEN 7 AND 92)",
        name="ck_calibracao_valores",
    ),
    UniqueConstraint("projeto", "versao", name="uq_calibracao_versao"),
)

reserva_movimento = Table(
    "reserva_movimento",
    metadata,
    Column("id", Integer, Identity(), primary_key=True),
    Column("projeto", Text, nullable=False),
    Column("data", Date, nullable=False),
    Column("valor", Float, nullable=False),
    Column("tipo", Text, nullable=False),
    Column("risco", Text),
    Column("justificativa", Text, nullable=False),
    Column("fonte", Text, nullable=False),
    Column("decisao", Text),
    Column("registrado_por", Text, nullable=False),
    Column("registrado_em", DateTime(timezone=True), nullable=False),
    CheckConstraint("valor > 0", name="ck_reserva_valor"),
    CheckConstraint("tipo IN ('contingencia', 'gerenciamento')", name="ck_reserva_tipo"),
    CheckConstraint("tipo = 'contingencia' OR decisao IS NOT NULL", name="ck_reserva_decisao"),
    Index("ix_reserva_projeto", "projeto", "data"),
)
