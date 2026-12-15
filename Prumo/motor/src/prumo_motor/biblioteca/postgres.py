"""Armazém Postgres da biblioteca.

O esquema guarda o que o método exige que não se perca e não se reescreva:

- `versao`, `base`, `aprovacao`, `evento`, `avaliacao` e `varredura` são **somente acréscimo** —
  trigger no banco recusa `UPDATE` e `DELETE`, inclusive de quem entra direto pelo `psql`
  (versões imutáveis, biblioteca §3; histórico somente acréscimo, template do histórico).
- `pendencia` só muda para ser encerrada, uma vez, com resolução (catálogo §4).
- `artefato` não se apaga; muda só o estado (a linha do catálogo).
- `base` **não** tem chave estrangeira para a versão citada: linhagem quebrada que vem de uma
  importação precisa caber no banco para a varredura poder apontá-la (§9).

As migrações ficam em `migracoes/` (Alembic). Este módulo descreve o esquema atual; um teste
confere que as migrações chegam exatamente nele.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    Connection,
    Date,
    DateTime,
    Engine,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    Integer,
    MetaData,
    Table,
    Text,
    create_engine,
    false,
    func,
    insert,
    select,
    update,
)
from sqlalchemy.dialects.postgresql import JSONB

from prumo_motor.biblioteca.armazem import ProjetoInexistente, ProjetoJaExiste
from prumo_motor.biblioteca.modelo import (
    Acervo,
    Artefato,
    AvaliacaoImpacto,
    CategoriaMotivador,
    Classificacao,
    ClassificacaoImpacto,
    Conclusao,
    Estado,
    EstadoPendencia,
    Evento,
    ItemSaude,
    Motivador,
    Pendencia,
    Ponteiro,
    Precedencia,
    Projeto,
    RefVersao,
    ResultadoVarredura,
    TipoEvento,
    TipoPendencia,
    Verificacao,
    Versao,
)
from prumo_motor.biblioteca.operacoes import (
    Delta,
    EncerramentoPendencia,
    MudancaEstado,
    NovaAprovacao,
    NovaAvaliacao,
    NovaPendencia,
    NovaVarredura,
    NovaVersao,
    NovoArtefato,
    NovoEvento,
    delta_de_acervo,
)
from prumo_motor.dominio.ritos import Gate

metadata = MetaData()


def _gravado_em() -> Column[Any]:
    return Column("gravado_em", DateTime(timezone=True), nullable=False, server_default=func.now())


projeto = Table(
    "projeto",
    metadata,
    Column("id", Integer, Identity(), primary_key=True),
    Column("slug", Text, nullable=False, unique=True),
    Column("nome", Text, nullable=False),
    Column("curador", Text, nullable=False),
    Column("criado_em", Date, nullable=False),
)

artefato = Table(
    "artefato",
    metadata,
    Column("projeto_id", Integer, ForeignKey("projeto.id"), primary_key=True),
    Column("id", Text, primary_key=True),
    Column("tipo", Text, nullable=False),
    Column("estado", Text, nullable=False),
    Column("superado_por_id", Text),
    Column("superado_por_versao", Integer),
    Column("saida_em", Date),
    Column("motivo_saida", Text),
    CheckConstraint(
        "estado IN ('Rascunho', 'Em revisão', 'Aprovado', 'Superado', 'Arquivado')",
        name="ck_artefato_estado",
    ),
)

versao = Table(
    "versao",
    metadata,
    Column("projeto_id", Integer, primary_key=True),
    Column("id", Text, primary_key=True),
    Column("numero", Integer, primary_key=True),
    Column("documento", Text, nullable=False),
    Column("tipo", Text, nullable=False),
    Column("data_inclusao", Date, nullable=False),
    Column("motivador_categoria", Text, nullable=False),
    Column("motivador_descricao", Text, nullable=False),
    Column("autor", Text, nullable=False),
    Column("classificacao", Text, nullable=False),
    Column("conteudo", Text, nullable=False),
    Column("gate", Text),
    Column("data_evento", Date),
    Column("data_inferida", Text),
    Column("base_nao_rastreada", Boolean, nullable=False, server_default=false()),
    Column("precedencia", Text),
    Column("ponteiro_onde_esta", Text),
    Column("ponteiro_quem_da_acesso", Text),
    Column("ponteiro_data_consulta", Date),
    Column("ponteiro_resumo", Text),
    _gravado_em(),
    ForeignKeyConstraint(["projeto_id", "id"], ["artefato.projeto_id", "artefato.id"]),
)

base = Table(
    "base",
    metadata,
    Column("projeto_id", Integer, primary_key=True),
    Column("id", Text, primary_key=True),
    Column("numero", Integer, primary_key=True),
    Column("ordem", Integer, primary_key=True),
    Column("base_id", Text, nullable=False),
    Column("base_versao", Integer, nullable=False),
    ForeignKeyConstraint(
        ["projeto_id", "id", "numero"], ["versao.projeto_id", "versao.id", "versao.numero"]
    ),
)

aprovacao = Table(
    "aprovacao",
    metadata,
    Column("projeto_id", Integer, primary_key=True),
    Column("id", Text, primary_key=True),
    Column("numero", Integer, primary_key=True),
    Column("aprovador", Text, nullable=False),
    _gravado_em(),
    ForeignKeyConstraint(
        ["projeto_id", "id", "numero"], ["versao.projeto_id", "versao.id", "versao.numero"]
    ),
)

evento = Table(
    "evento",
    metadata,
    Column("seq", BigInteger, Identity(), primary_key=True),
    Column("projeto_id", Integer, ForeignKey("projeto.id"), nullable=False),
    Column("data", Date, nullable=False),
    Column("tipo", Text, nullable=False),
    Column("id", Text),
    Column("versao", Integer),
    Column("motivador", Text, nullable=False),
    Column("bases", Text, nullable=False),
    Column("solicitado_por", Text, nullable=False),
    Column("gate", Text),
    _gravado_em(),
    Index("ix_evento_projeto", "projeto_id", "seq"),
)

avaliacao = Table(
    "avaliacao",
    metadata,
    Column("seq", BigInteger, Identity(), primary_key=True),
    Column("projeto_id", Integer, ForeignKey("projeto.id"), nullable=False),
    Column("data", Date, nullable=False),
    Column("derivado_id", Text, nullable=False),
    Column("derivado_versao", Integer, nullable=False),
    Column("base_id", Text, nullable=False),
    Column("base_versao", Integer, nullable=False),
    Column("classificacao", Text, nullable=False),
    Column("avaliado_por", Text, nullable=False),
    _gravado_em(),
    Index("ix_avaliacao_projeto", "projeto_id", "seq"),
)

pendencia = Table(
    "pendencia",
    metadata,
    Column("projeto_id", Integer, ForeignKey("projeto.id"), primary_key=True),
    Column("numero", Integer, primary_key=True),
    Column("tipo", Text, nullable=False),
    Column("descricao", Text, nullable=False),
    Column("por_que_importa", Text, nullable=False),
    Column("consequencia", Text, nullable=False),
    Column("dono", Text, nullable=False),
    Column("prazo", Date, nullable=False),
    Column("aberta_em", Date),
    Column("gate", Text),
    Column("ref_id", Text),
    Column("ref_versao", Integer),
    Column("caminho_esperado", Text),
    Column("estado", Text, nullable=False),
    Column("resolucao", Text),
    Column("encerrada_em", Date),
    CheckConstraint(
        "estado IN ('aberta', 'resolvida', 'não reconstituível')", name="ck_pendencia_estado"
    ),
    CheckConstraint(
        "estado = 'aberta' OR (resolucao IS NOT NULL AND encerrada_em IS NOT NULL)",
        name="ck_pendencia_encerrada_com_resolucao",
    ),
)

varredura = Table(
    "varredura",
    metadata,
    Column("seq", BigInteger, Identity(), primary_key=True),
    Column("projeto_id", Integer, ForeignKey("projeto.id"), nullable=False),
    Column("data", Date, nullable=False),
    Column("gate", Text, nullable=False),
    Column("conclusao", Text, nullable=False),
    Column("vigentes", Integer, nullable=False),
    Column("pendencias_abertas", Integer, nullable=False),
    Column("verificacoes", JSONB, nullable=False),
    _gravado_em(),
    Index("ix_varredura_projeto", "projeto_id", "seq"),
)


def migrar(engine: Engine) -> None:
    """Leva o banco à última migração (Alembic)."""
    from alembic import command
    from alembic.config import Config

    cfg = Config()
    cfg.set_main_option("script_location", str(Path(__file__).parent / "migracoes"))
    with engine.begin() as conn:
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")


# ---------------------------------------------------------------------------------------------
# Leitura e escrita


def _ref(id_: str | None, v: int | None) -> RefVersao | None:
    return RefVersao(id_, v) if id_ is not None and v is not None else None


def _gate(texto: str | None) -> Gate | None:
    return Gate(texto) if texto else None


class _SessaoPostgres:
    def __init__(self, conn: Connection, projeto_id: int, projeto_: Projeto) -> None:
        self._c = conn
        self._pid = projeto_id
        self._projeto = projeto_

    def carregar(self) -> Acervo:
        c, pid = self._c, self._pid
        bases: dict[tuple[str, int], list[RefVersao]] = defaultdict(list)
        for r in c.execute(
            select(base)
            .where(base.c.projeto_id == pid)
            .order_by(base.c.id, base.c.numero, base.c.ordem)
        ):
            bases[(r.id, r.numero)].append(RefVersao(r.base_id, r.base_versao))
        versoes: dict[str, list[Versao]] = defaultdict(list)
        for r in c.execute(
            select(versao).where(versao.c.projeto_id == pid).order_by(versao.c.id, versao.c.numero)
        ):
            ponteiro = None
            if r.ponteiro_onde_esta is not None:
                ponteiro = Ponteiro(
                    r.ponteiro_onde_esta,
                    r.ponteiro_quem_da_acesso,
                    r.ponteiro_data_consulta,
                    r.ponteiro_resumo,
                )
            versoes[r.id].append(
                Versao(
                    id=r.id,
                    numero=r.numero,
                    documento=r.documento,
                    tipo=r.tipo,
                    data_inclusao=r.data_inclusao,
                    motivador=Motivador(
                        CategoriaMotivador(r.motivador_categoria), r.motivador_descricao
                    ),
                    bases=tuple(bases[(r.id, r.numero)]),
                    autor=r.autor,
                    classificacao=Classificacao(r.classificacao),
                    conteudo=r.conteudo,
                    gate=_gate(r.gate),
                    data_evento=r.data_evento,
                    data_inferida=r.data_inferida,
                    base_nao_rastreada=r.base_nao_rastreada,
                    precedencia=Precedencia[r.precedencia] if r.precedencia else None,
                    ponteiro=ponteiro,
                )
            )
        aprov: dict[str, dict[int, str]] = defaultdict(dict)
        for r in c.execute(select(aprovacao).where(aprovacao.c.projeto_id == pid)):
            aprov[r.id][r.numero] = r.aprovador
        artefatos = {
            r.id: Artefato(
                id=r.id,
                tipo=r.tipo,
                versoes=tuple(versoes[r.id]),
                estado=Estado(r.estado),
                aprovacoes=aprov[r.id],
                superado_por=_ref(r.superado_por_id, r.superado_por_versao),
                saida_em=r.saida_em,
                motivo_saida=r.motivo_saida,
            )
            for r in c.execute(select(artefato).where(artefato.c.projeto_id == pid))
        }
        historico = tuple(
            Evento(
                r.data,
                TipoEvento(r.tipo),
                r.id,
                r.versao,
                r.motivador,
                r.bases,
                r.solicitado_por,
                _gate(r.gate),
            )
            for r in c.execute(
                select(evento).where(evento.c.projeto_id == pid).order_by(evento.c.seq)
            )
        )
        avaliacoes = tuple(
            AvaliacaoImpacto(
                r.data,
                RefVersao(r.derivado_id, r.derivado_versao),
                RefVersao(r.base_id, r.base_versao),
                ClassificacaoImpacto(r.classificacao),
                r.avaliado_por,
            )
            for r in c.execute(
                select(avaliacao).where(avaliacao.c.projeto_id == pid).order_by(avaliacao.c.seq)
            )
        )
        pendencias = tuple(
            Pendencia(
                numero=r.numero,
                tipo=TipoPendencia(r.tipo),
                descricao=r.descricao,
                por_que_importa=r.por_que_importa,
                consequencia=r.consequencia,
                dono=r.dono,
                prazo=r.prazo,
                aberta_em=r.aberta_em,
                gate=_gate(r.gate),
                referencia=_ref(r.ref_id, r.ref_versao),
                caminho_esperado=r.caminho_esperado,
                estado=EstadoPendencia(r.estado),
                resolucao=r.resolucao,
                encerrada_em=r.encerrada_em,
            )
            for r in c.execute(
                select(pendencia).where(pendencia.c.projeto_id == pid).order_by(pendencia.c.numero)
            )
        )
        por_ordem = {v.ordem: v for v in Verificacao}
        varreduras = tuple(
            ResultadoVarredura(
                data=r.data,
                gate=Gate(r.gate),
                verificacoes=tuple(
                    ItemSaude(por_ordem[i["verificacao"]], tuple(i["itens"]))
                    for i in r.verificacoes
                ),
                conclusao=Conclusao(r.conclusao),
                vigentes=r.vigentes,
                pendencias_abertas=r.pendencias_abertas,
            )
            for r in c.execute(
                select(varredura).where(varredura.c.projeto_id == pid).order_by(varredura.c.seq)
            )
        )
        return Acervo(self._projeto, artefatos, historico, avaliacoes, pendencias, varreduras)

    def aplicar(self, delta: Delta) -> None:
        c, pid = self._c, self._pid
        for m in delta:
            match m:
                case NovoArtefato(id=id_, tipo=tipo):
                    c.execute(
                        insert(artefato).values(
                            projeto_id=pid, id=id_, tipo=tipo, estado=Estado.RASCUNHO.value
                        )
                    )
                case NovaVersao(versao=v):
                    c.execute(insert(versao).values(projeto_id=pid, **_linha_versao(v)))
                    if v.bases:
                        c.execute(
                            insert(base),
                            [
                                dict(
                                    projeto_id=pid,
                                    id=v.id,
                                    numero=v.numero,
                                    ordem=i,
                                    base_id=b.id,
                                    base_versao=b.versao,
                                )
                                for i, b in enumerate(v.bases)
                            ],
                        )
                case NovaAprovacao(ref=ref, aprovador=quem):
                    c.execute(
                        insert(aprovacao).values(
                            projeto_id=pid, id=ref.id, numero=ref.versao, aprovador=quem
                        )
                    )
                case MudancaEstado(id=id_):
                    sp = m.superado_por
                    c.execute(
                        update(artefato)
                        .where(artefato.c.projeto_id == pid, artefato.c.id == id_)
                        .values(
                            estado=m.estado.value,
                            superado_por_id=sp.id if sp else None,
                            superado_por_versao=sp.versao if sp else None,
                            saida_em=m.saida_em,
                            motivo_saida=m.motivo_saida,
                        )
                    )
                case NovoEvento(evento=e):
                    c.execute(
                        insert(evento).values(
                            projeto_id=pid,
                            data=e.data,
                            tipo=e.tipo.value,
                            id=e.id,
                            versao=e.versao,
                            motivador=e.motivador,
                            bases=e.bases,
                            solicitado_por=e.solicitado_por,
                            gate=e.gate.value if e.gate else None,
                        )
                    )
                case NovaAvaliacao(avaliacao=av):
                    c.execute(
                        insert(avaliacao).values(
                            projeto_id=pid,
                            data=av.data,
                            derivado_id=av.derivado.id,
                            derivado_versao=av.derivado.versao,
                            base_id=av.base_nova.id,
                            base_versao=av.base_nova.versao,
                            classificacao=av.classificacao.value,
                            avaliado_por=av.avaliado_por,
                        )
                    )
                case NovaPendencia(pendencia=p):
                    c.execute(insert(pendencia).values(projeto_id=pid, **_linha_pendencia(p)))
                case EncerramentoPendencia(numero=n):
                    r = c.execute(
                        update(pendencia)
                        .where(
                            pendencia.c.projeto_id == pid,
                            pendencia.c.numero == n,
                            pendencia.c.estado == EstadoPendencia.ABERTA.value,
                        )
                        .values(estado=m.estado.value, resolucao=m.resolucao, encerrada_em=m.data)
                    )
                    if r.rowcount != 1:
                        raise ValueError(f"pendência #{n} não está aberta")
                case NovaVarredura(resultado=res):
                    c.execute(
                        insert(varredura).values(
                            projeto_id=pid,
                            data=res.data,
                            gate=res.gate.value,
                            conclusao=res.conclusao.value,
                            vigentes=res.vigentes,
                            pendencias_abertas=res.pendencias_abertas,
                            verificacoes=[
                                {"verificacao": i.verificacao.ordem, "itens": list(i.itens)}
                                for i in res.verificacoes
                            ],
                        )
                    )


def _linha_versao(v: Versao) -> dict[str, Any]:
    p = v.ponteiro
    return dict(
        id=v.id,
        numero=v.numero,
        documento=v.documento,
        tipo=v.tipo,
        data_inclusao=v.data_inclusao,
        motivador_categoria=v.motivador.categoria.value,
        motivador_descricao=v.motivador.descricao,
        autor=v.autor,
        classificacao=v.classificacao.value,
        conteudo=v.conteudo,
        gate=v.gate.value if v.gate else None,
        data_evento=v.data_evento,
        data_inferida=v.data_inferida,
        base_nao_rastreada=v.base_nao_rastreada,
        precedencia=v.precedencia.name if v.precedencia else None,
        ponteiro_onde_esta=p.onde_esta if p else None,
        ponteiro_quem_da_acesso=p.quem_da_acesso if p else None,
        ponteiro_data_consulta=p.data_consulta if p else None,
        ponteiro_resumo=p.resumo if p else None,
    )


def _linha_pendencia(p: Pendencia) -> dict[str, Any]:
    return dict(
        numero=p.numero,
        tipo=p.tipo.value,
        descricao=p.descricao,
        por_que_importa=p.por_que_importa,
        consequencia=p.consequencia,
        dono=p.dono,
        prazo=p.prazo,
        aberta_em=p.aberta_em,
        gate=p.gate.value if p.gate else None,
        ref_id=p.referencia.id if p.referencia else None,
        ref_versao=p.referencia.versao if p.referencia else None,
        caminho_esperado=p.caminho_esperado,
        estado=p.estado.value,
        resolucao=p.resolucao,
        encerrada_em=p.encerrada_em,
    )


class ArmazemPostgres:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    @classmethod
    def conectar(cls, url: str) -> ArmazemPostgres:
        return cls(create_engine(url))

    def criar(self, acervo: Acervo) -> None:
        p = acervo.projeto
        with self.engine.begin() as c:
            if c.execute(select(projeto.c.id).where(projeto.c.slug == p.slug)).first():
                raise ProjetoJaExiste(p.slug)
            pid = c.execute(
                insert(projeto)
                .values(slug=p.slug, nome=p.nome, curador=p.curador, criado_em=p.criado_em)
                .returning(projeto.c.id)
            ).scalar_one()
            _SessaoPostgres(c, pid, p).aplicar(delta_de_acervo(acervo))

    @contextmanager
    def transacao(self, slug: str) -> Iterator[_SessaoPostgres]:
        with self.engine.begin() as c:
            r = c.execute(select(projeto).where(projeto.c.slug == slug).with_for_update()).first()
            if r is None:
                raise ProjetoInexistente(slug)
            yield _SessaoPostgres(c, r.id, Projeto(r.slug, r.nome, r.curador, r.criado_em))

    def projetos(self) -> list[Projeto]:
        with self.engine.connect() as c:
            return [
                Projeto(r.slug, r.nome, r.curador, r.criado_em)
                for r in c.execute(select(projeto).order_by(projeto.c.slug))
            ]
