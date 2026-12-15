"""O que a API guarda por conta própria: ritos abertos, tokens, auditoria, arquivos lidos e as
propostas de mudança no método.

Dois armazéns com o mesmo contrato, como a biblioteca: memória (testes e uso local) e Postgres.
As travas de somente acréscimo moram no banco (migração 0002); a memória só não oferece o que
o banco recusaria.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, replace
from datetime import date, datetime
from typing import Any, Literal, Protocol

from sqlalchemy import Engine, insert, select, update
from sqlalchemy.exc import IntegrityError

from prumo_motor.api import tabelas as t
from prumo_motor.arquivos import ArquivoLido

TipoRito = Literal["entrada", "pedido", "controle", "encerramento"]
TipoToken = Literal["pessoa", "servico"]
EstadoProposta = Literal["aberta", "aprovada", "recusada", "publicada"]


@dataclass(frozen=True)
class RitoRegistrado:
    id: str
    tipo: TipoRito
    projeto: str
    criado_por: str
    criado_em: datetime


@dataclass(frozen=True)
class TokenRegistrado:
    prefixo: str
    hash: str
    nome: str
    tipo: TipoToken
    escopos: frozenset[str]
    criado_por: str
    criado_em: datetime
    revogado_em: datetime | None = None


@dataclass(frozen=True)
class ItemAuditoria:
    em: datetime
    metodo: str
    caminho: str
    status: int
    principal: str | None = None
    nome: str | None = None
    origem: str | None = None
    corpo_sha256: str | None = None
    rito_id: str | None = None
    detalhe: dict[str, Any] | None = None
    seq: int | None = None


@dataclass(frozen=True)
class ArquivoGuardado:
    id: str
    lido: ArquivoLido
    enviado_por: str
    enviado_em: datetime


@dataclass(frozen=True)
class PropostaMetodo:
    """Mudança proposta num arquivo do método. `texto` é o arquivo inteiro como ficaria; `base` é
    o arquivo que a pessoa leu ao propor (com o SHA-256) — o diff aprovado fica para sempre."""

    arquivo: str
    base_sha256: str
    base: str
    texto: str
    motivo: str
    autor: str
    autor_id: str
    criado_em: datetime
    estado: EstadoProposta = "aberta"
    decidido_por: str | None = None
    decidido_por_id: str | None = None
    decidido_em: datetime | None = None
    motivo_decisao: str | None = None
    publicado_em: datetime | None = None
    ramo: str | None = None
    commit: str | None = None
    id: int | None = None


@dataclass(frozen=True)
class MedicaoRegistrada:
    """Medição acumulada até a data de corte, com a fonte (o status, CTL) e a fórmula de ENT
    declarada com o porquê (Art. 6). Corrigir é registrar outra na mesma data."""

    projeto: str
    data_corte: date
    vp: float
    va: float
    cr: float
    ont: float
    fonte: str
    formula_ent: str
    justificativa_ent: str
    registrado_por: str
    registrado_em: datetime
    ept_bottom_up: float | None = None
    observacao: str | None = None
    id: int | None = None


@dataclass(frozen=True)
class LinhaDeBaseRegistrada:
    """Uma versão da linha de base de custo. A primeira sai do documento de custos aprovado; as
    seguintes, também da ata da decisão que mudou a base (prumo-controle, Frente 2)."""

    projeto: str
    versao: int
    ont: float
    vigente_desde: date
    fonte: str
    motivo: str
    registrado_por: str
    registrado_em: datetime
    contingencia: float | None = None
    decisao: str | None = None
    id: int | None = None


@dataclass(frozen=True)
class MarcoRegistrado:
    """A posição de um marco numa data: a data-base (da linha de base de cronograma) e o previsto
    ou o realizado, com a fonte. A última posição de cada código é a que vale."""

    projeto: str
    codigo: str
    nome: str
    contratual: bool
    data_base: date
    data_corte: date
    fonte: str
    registrado_por: str
    registrado_em: datetime
    previsto: date | None = None
    concluido_em: date | None = None
    decisao: str | None = None
    observacao: str | None = None
    id: int | None = None


@dataclass(frozen=True)
class EventoEntrega:
    """Um passo da vida de uma entrega. `planejada` traz nome, valor (o VP do pacote) e a regra
    de medição do VA; `percentual`, o físico verificável; `aceita`, quem aceitou (5.5)."""

    projeto: str
    codigo: str
    evento: str
    data: date
    fonte: str
    registrado_por: str
    registrado_em: datetime
    nome: str | None = None
    valor: float | None = None
    regra: str | None = None
    percentual: float | None = None
    quem: str | None = None
    decisao: str | None = None
    observacao: str | None = None
    id: int | None = None


@dataclass(frozen=True)
class RiscoRegistrado:
    """Uma reavaliação de risco: notas de P e I (1–5), dono, resposta e situação, com a fonte. A
    última de cada código vale; materializado vira questão (prumo-riscos)."""

    projeto: str
    codigo: str
    descricao: str
    nota_p: int
    nota_i: int
    com_resposta: bool
    situacao: str
    data: date
    fonte: str
    registrado_por: str
    registrado_em: datetime
    impacto: float | None = None
    dono: str | None = None
    estrategia: str | None = None
    resposta: str | None = None
    decisao_ccb: str | None = None
    id: int | None = None


@dataclass(frozen=True)
class PapelRegistrado:
    """Atribuição (ou retirada, `ativo=False`) de um papel a uma pessoa no projeto, com a fonte."""

    projeto: str
    papel: str
    pessoa: str
    ativo: bool
    desde: date
    fonte: str
    registrado_por: str
    registrado_em: datetime
    motivo: str | None = None
    id: int | None = None


@dataclass(frozen=True)
class QuorumRegistrado:
    """Quantos membros do CCB a ata da reunião precisa nomear para a decisão valer, por versão."""

    projeto: str
    versao: int
    quorum: int
    vigente_desde: date
    fonte: str
    motivo: str
    registrado_por: str
    registrado_em: datetime
    id: int | None = None


@dataclass(frozen=True)
class CalibracaoRegistrada:
    """Os limiares do projeto calibrados no G1 (ou ratificados na GA), por versão: só os que
    mudaram do default, com a cadência de controle e a fonte (ata ou plano aprovado)."""

    projeto: str
    versao: int
    valores: dict[str, float]
    vigente_desde: date
    fonte: str
    motivo: str
    registrado_por: str
    registrado_em: datetime
    cadencia_dias: int | None = None
    id: int | None = None


@dataclass(frozen=True)
class MovimentoReserva:
    """Uso de reserva: contingência (de um risco identificado) ou de gerenciamento (decisão do
    patrocinador), com valor, justificativa e fonte."""

    projeto: str
    data: date
    valor: float
    tipo: str
    justificativa: str
    fonte: str
    registrado_por: str
    registrado_em: datetime
    risco: str | None = None
    decisao: str | None = None
    id: int | None = None


class VersaoJaRegistrada(ValueError):
    """Outra pessoa registrou esta versão da linha de base antes: releia e tente de novo."""


class Registro(Protocol):
    tipo: str

    def gravar_rito(self, rito: RitoRegistrado) -> None: ...
    def rito(self, id_: str) -> RitoRegistrado | None: ...
    def ritos(self, projeto: str | None = None) -> list[RitoRegistrado]: ...
    def gravar_token(self, token: TokenRegistrado) -> None: ...
    def token(self, hash_: str) -> TokenRegistrado | None: ...
    def tokens(self) -> list[TokenRegistrado]: ...
    def revogar_token(self, prefixo: str, quando: datetime) -> bool: ...
    def auditar(self, item: ItemAuditoria) -> None: ...
    def auditoria(
        self, rito_id: str | None = None, depois_de: int = 0, limite: int = 100
    ) -> list[ItemAuditoria]: ...
    def gravar_arquivo(self, arquivo: ArquivoGuardado) -> None: ...
    def arquivo(self, id_: str) -> ArquivoGuardado | None: ...
    def gravar_proposta(self, proposta: PropostaMetodo) -> PropostaMetodo: ...
    def proposta(self, id_: int) -> PropostaMetodo | None: ...
    def propostas(self, arquivo: str | None = None) -> list[PropostaMetodo]: ...
    def decidir_proposta(
        self,
        id_: int,
        estado: Literal["aprovada", "recusada"],
        quem: str,
        quem_id: str,
        quando: datetime,
        motivo: str | None,
    ) -> PropostaMetodo | None:
        """Só decide proposta aberta; None se ela não existe ou já foi decidida."""
        ...

    def publicar_proposta(
        self, id_: int, ramo: str, commit: str, quando: datetime
    ) -> PropostaMetodo | None:
        """Só publica proposta aprovada; None se ela não existe ou não está aprovada."""
        ...

    def gravar_medicao(self, medicao: MedicaoRegistrada) -> MedicaoRegistrada: ...
    def medicoes(self, projeto: str | None = None) -> list[MedicaoRegistrada]:
        """Em ordem de registro (a mais recente de uma data de corte retifica as anteriores)."""
        ...

    def gravar_linha_de_base(self, linha: LinhaDeBaseRegistrada) -> LinhaDeBaseRegistrada:
        """VersaoJaRegistrada se a versão já existe no projeto."""
        ...

    def linhas_de_base(self, projeto: str) -> list[LinhaDeBaseRegistrada]:
        """Em ordem de versão."""
        ...

    def gravar_papel(self, papel: PapelRegistrado) -> PapelRegistrado: ...
    def papeis(self, projeto: str) -> list[PapelRegistrado]:
        """Em ordem de registro."""
        ...

    def gravar_quorum(self, q: QuorumRegistrado) -> QuorumRegistrado:
        """VersaoJaRegistrada se a versão já existe no projeto."""
        ...

    def quoruns(self, projeto: str) -> list[QuorumRegistrado]:
        """Em ordem de versão."""
        ...

    def gravar_calibracao(self, cal: CalibracaoRegistrada) -> CalibracaoRegistrada:
        """VersaoJaRegistrada se a versão já existe no projeto."""
        ...

    def calibracoes(self, projeto: str) -> list[CalibracaoRegistrada]:
        """Em ordem de versão."""
        ...

    def gravar_risco(self, risco: RiscoRegistrado) -> RiscoRegistrado: ...
    def riscos(self, projeto: str) -> list[RiscoRegistrado]: ...
    def gravar_movimento_reserva(self, mov: MovimentoReserva) -> MovimentoReserva: ...
    def movimentos_reserva(self, projeto: str) -> list[MovimentoReserva]: ...
    def gravar_evento_entrega(self, evento: EventoEntrega) -> EventoEntrega: ...
    def eventos_entrega(self, projeto: str) -> list[EventoEntrega]:
        """Em ordem de registro."""
        ...

    def gravar_marco(self, marco: MarcoRegistrado) -> MarcoRegistrado: ...
    def marcos(self, projeto: str) -> list[MarcoRegistrado]:
        """Em ordem de registro."""
        ...


class RegistroMemoria:
    tipo = "memoria"

    def __init__(self) -> None:
        self._trava = threading.Lock()
        self._ritos: dict[str, RitoRegistrado] = {}
        self._tokens: dict[str, TokenRegistrado] = {}
        self._auditoria: list[ItemAuditoria] = []
        self._arquivos: dict[str, ArquivoGuardado] = {}
        self._propostas: dict[int, PropostaMetodo] = {}
        self._medicoes: list[MedicaoRegistrada] = []
        self._linhas: list[LinhaDeBaseRegistrada] = []
        self._marcos: list[MarcoRegistrado] = []
        self._entregas: list[EventoEntrega] = []
        self._riscos: list[RiscoRegistrado] = []
        self._calibracoes: list[CalibracaoRegistrada] = []
        self._papeis: list[PapelRegistrado] = []
        self._quoruns: list[QuorumRegistrado] = []
        self._reserva: list[MovimentoReserva] = []

    def gravar_rito(self, rito: RitoRegistrado) -> None:
        with self._trava:
            if rito.id in self._ritos:
                raise ValueError(f"rito {rito.id} já registrado")
            self._ritos[rito.id] = rito

    def rito(self, id_: str) -> RitoRegistrado | None:
        return self._ritos.get(id_)

    def ritos(self, projeto: str | None = None) -> list[RitoRegistrado]:
        todos = sorted(self._ritos.values(), key=lambda r: r.criado_em)
        return [r for r in todos if projeto is None or r.projeto == projeto]

    def gravar_token(self, token: TokenRegistrado) -> None:
        with self._trava:
            if token.prefixo in self._tokens:
                raise ValueError(f"token {token.prefixo} já existe")
            self._tokens[token.prefixo] = token

    def token(self, hash_: str) -> TokenRegistrado | None:
        return next((x for x in self._tokens.values() if x.hash == hash_), None)

    def tokens(self) -> list[TokenRegistrado]:
        return sorted(self._tokens.values(), key=lambda x: x.criado_em)

    def revogar_token(self, prefixo: str, quando: datetime) -> bool:
        with self._trava:
            atual = self._tokens.get(prefixo)
            if atual is None or atual.revogado_em is not None:
                return False
            self._tokens[prefixo] = replace(atual, revogado_em=quando)
            return True

    def auditar(self, item: ItemAuditoria) -> None:
        with self._trava:
            self._auditoria.append(replace(item, seq=len(self._auditoria) + 1))

    def auditoria(
        self, rito_id: str | None = None, depois_de: int = 0, limite: int = 100
    ) -> list[ItemAuditoria]:
        itens = [
            i
            for i in self._auditoria
            if (i.seq or 0) > depois_de and (rito_id is None or i.rito_id == rito_id)
        ]
        return itens[:limite]

    def gravar_arquivo(self, arquivo: ArquivoGuardado) -> None:
        with self._trava:
            self._arquivos[arquivo.id] = arquivo

    def arquivo(self, id_: str) -> ArquivoGuardado | None:
        return self._arquivos.get(id_)

    def gravar_proposta(self, proposta: PropostaMetodo) -> PropostaMetodo:
        with self._trava:
            nova = replace(proposta, id=len(self._propostas) + 1, estado="aberta")
            self._propostas[nova.id or 0] = nova
            return nova

    def proposta(self, id_: int) -> PropostaMetodo | None:
        return self._propostas.get(id_)

    def propostas(self, arquivo: str | None = None) -> list[PropostaMetodo]:
        return [p for p in self._propostas.values() if arquivo is None or p.arquivo == arquivo]

    def decidir_proposta(
        self,
        id_: int,
        estado: Literal["aprovada", "recusada"],
        quem: str,
        quem_id: str,
        quando: datetime,
        motivo: str | None,
    ) -> PropostaMetodo | None:
        with self._trava:
            atual = self._propostas.get(id_)
            if atual is None or atual.estado != "aberta":
                return None
            self._propostas[id_] = replace(
                atual,
                estado=estado,
                decidido_por=quem,
                decidido_por_id=quem_id,
                decidido_em=quando,
                motivo_decisao=motivo,
            )
            return self._propostas[id_]

    def publicar_proposta(
        self, id_: int, ramo: str, commit: str, quando: datetime
    ) -> PropostaMetodo | None:
        with self._trava:
            atual = self._propostas.get(id_)
            if atual is None or atual.estado != "aprovada":
                return None
            self._propostas[id_] = replace(
                atual, estado="publicada", ramo=ramo, commit=commit, publicado_em=quando
            )
            return self._propostas[id_]

    def gravar_medicao(self, medicao: MedicaoRegistrada) -> MedicaoRegistrada:
        with self._trava:
            nova = replace(medicao, id=len(self._medicoes) + 1)
            self._medicoes.append(nova)
            return nova

    def medicoes(self, projeto: str | None = None) -> list[MedicaoRegistrada]:
        return [m for m in self._medicoes if projeto is None or m.projeto == projeto]

    def gravar_linha_de_base(self, linha: LinhaDeBaseRegistrada) -> LinhaDeBaseRegistrada:
        with self._trava:
            if any(x.projeto == linha.projeto and x.versao == linha.versao for x in self._linhas):
                raise VersaoJaRegistrada(f"{linha.projeto}: versão {linha.versao} já registrada")
            nova = replace(linha, id=len(self._linhas) + 1)
            self._linhas.append(nova)
            return nova

    def linhas_de_base(self, projeto: str) -> list[LinhaDeBaseRegistrada]:
        return sorted((x for x in self._linhas if x.projeto == projeto), key=lambda x: x.versao)

    def gravar_marco(self, marco: MarcoRegistrado) -> MarcoRegistrado:
        with self._trava:
            novo = replace(marco, id=len(self._marcos) + 1)
            self._marcos.append(novo)
            return novo

    def marcos(self, projeto: str) -> list[MarcoRegistrado]:
        return [x for x in self._marcos if x.projeto == projeto]

    def gravar_evento_entrega(self, evento: EventoEntrega) -> EventoEntrega:
        with self._trava:
            novo = replace(evento, id=len(self._entregas) + 1)
            self._entregas.append(novo)
            return novo

    def eventos_entrega(self, projeto: str) -> list[EventoEntrega]:
        return [x for x in self._entregas if x.projeto == projeto]

    def gravar_papel(self, papel: PapelRegistrado) -> PapelRegistrado:
        with self._trava:
            novo = replace(papel, id=len(self._papeis) + 1)
            self._papeis.append(novo)
            return novo

    def papeis(self, projeto: str) -> list[PapelRegistrado]:
        return [x for x in self._papeis if x.projeto == projeto]

    def gravar_quorum(self, q: QuorumRegistrado) -> QuorumRegistrado:
        with self._trava:
            if any(x.projeto == q.projeto and x.versao == q.versao for x in self._quoruns):
                raise VersaoJaRegistrada(f"{q.projeto}: quórum {q.versao} já registrado")
            novo = replace(q, id=len(self._quoruns) + 1)
            self._quoruns.append(novo)
            return novo

    def quoruns(self, projeto: str) -> list[QuorumRegistrado]:
        return sorted((x for x in self._quoruns if x.projeto == projeto), key=lambda x: x.versao)

    def gravar_calibracao(self, cal: CalibracaoRegistrada) -> CalibracaoRegistrada:
        with self._trava:
            if any(x.projeto == cal.projeto and x.versao == cal.versao for x in self._calibracoes):
                raise VersaoJaRegistrada(f"{cal.projeto}: calibração {cal.versao} já registrada")
            nova = replace(cal, id=len(self._calibracoes) + 1)
            self._calibracoes.append(nova)
            return nova

    def calibracoes(self, projeto: str) -> list[CalibracaoRegistrada]:
        return sorted(
            (x for x in self._calibracoes if x.projeto == projeto), key=lambda x: x.versao
        )

    def gravar_risco(self, risco: RiscoRegistrado) -> RiscoRegistrado:
        with self._trava:
            novo = replace(risco, id=len(self._riscos) + 1)
            self._riscos.append(novo)
            return novo

    def riscos(self, projeto: str) -> list[RiscoRegistrado]:
        return [x for x in self._riscos if x.projeto == projeto]

    def gravar_movimento_reserva(self, mov: MovimentoReserva) -> MovimentoReserva:
        with self._trava:
            novo = replace(mov, id=len(self._reserva) + 1)
            self._reserva.append(novo)
            return novo

    def movimentos_reserva(self, projeto: str) -> list[MovimentoReserva]:
        return [x for x in self._reserva if x.projeto == projeto]


class RegistroPostgres:
    tipo = "postgres"

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def gravar_rito(self, rito: RitoRegistrado) -> None:
        with self._engine.begin() as c:
            c.execute(insert(t.rito).values(**vars(rito)))

    def rito(self, id_: str) -> RitoRegistrado | None:
        with self._engine.connect() as c:
            linha = c.execute(select(t.rito).where(t.rito.c.id == id_)).mappings().first()
        return RitoRegistrado(**linha) if linha else None

    def ritos(self, projeto: str | None = None) -> list[RitoRegistrado]:
        consulta = select(t.rito).order_by(t.rito.c.criado_em)
        if projeto is not None:
            consulta = consulta.where(t.rito.c.projeto == projeto)
        with self._engine.connect() as c:
            return [RitoRegistrado(**x) for x in c.execute(consulta).mappings()]

    def gravar_token(self, token: TokenRegistrado) -> None:
        with self._engine.begin() as c:
            c.execute(
                insert(t.token_api).values(**{**vars(token), "escopos": sorted(token.escopos)})
            )

    @staticmethod
    def _token(linha: Any) -> TokenRegistrado:
        return TokenRegistrado(**{**linha, "escopos": frozenset(linha["escopos"])})

    def token(self, hash_: str) -> TokenRegistrado | None:
        with self._engine.connect() as c:
            linha = c.execute(select(t.token_api).where(t.token_api.c.hash == hash_)).mappings()
            primeira = linha.first()
        return self._token(primeira) if primeira else None

    def tokens(self) -> list[TokenRegistrado]:
        with self._engine.connect() as c:
            linhas = c.execute(select(t.token_api).order_by(t.token_api.c.criado_em)).mappings()
            return [self._token(x) for x in linhas]

    def revogar_token(self, prefixo: str, quando: datetime) -> bool:
        with self._engine.begin() as c:
            r = c.execute(
                update(t.token_api)
                .where(t.token_api.c.prefixo == prefixo, t.token_api.c.revogado_em.is_(None))
                .values(revogado_em=quando)
            )
        return r.rowcount == 1

    def auditar(self, item: ItemAuditoria) -> None:
        valores = {k: v for k, v in vars(item).items() if k != "seq"}
        with self._engine.begin() as c:
            c.execute(insert(t.auditoria).values(**valores))

    def auditoria(
        self, rito_id: str | None = None, depois_de: int = 0, limite: int = 100
    ) -> list[ItemAuditoria]:
        consulta = (
            select(t.auditoria)
            .where(t.auditoria.c.seq > depois_de)
            .order_by(t.auditoria.c.seq)
            .limit(limite)
        )
        if rito_id is not None:
            consulta = consulta.where(t.auditoria.c.rito_id == rito_id)
        with self._engine.connect() as c:
            return [ItemAuditoria(**x) for x in c.execute(consulta).mappings()]

    def gravar_arquivo(self, arquivo: ArquivoGuardado) -> None:
        lido = arquivo.lido
        with self._engine.begin() as c:
            c.execute(
                insert(t.arquivo).values(
                    id=arquivo.id,
                    nome_arquivo=lido.nome_arquivo,
                    tipo=lido.tipo,
                    sha256=lido.sha256,
                    tamanho=lido.tamanho,
                    paginas=lido.paginas,
                    conteudo=lido.conteudo,
                    motivo=lido.motivo,
                    avisos=list(lido.avisos),
                    enviado_por=arquivo.enviado_por,
                    enviado_em=arquivo.enviado_em,
                )
            )

    def arquivo(self, id_: str) -> ArquivoGuardado | None:
        with self._engine.connect() as c:
            x = c.execute(select(t.arquivo).where(t.arquivo.c.id == id_)).mappings().first()
        if x is None:
            return None
        lido = ArquivoLido(
            nome_arquivo=x["nome_arquivo"],
            tipo=x["tipo"],
            sha256=x["sha256"],
            tamanho=x["tamanho"],
            conteudo=x["conteudo"],
            motivo=x["motivo"],
            paginas=x["paginas"],
            avisos=tuple(x["avisos"]),
        )
        return ArquivoGuardado(x["id"], lido, x["enviado_por"], x["enviado_em"])

    def gravar_proposta(self, proposta: PropostaMetodo) -> PropostaMetodo:
        valores = {k: v for k, v in vars(proposta).items() if k != "id"} | {"estado": "aberta"}
        with self._engine.begin() as c:
            id_ = c.execute(
                insert(t.proposta_metodo).values(**valores).returning(t.proposta_metodo.c.id)
            ).scalar_one()
        return replace(proposta, id=id_, estado="aberta")

    def proposta(self, id_: int) -> PropostaMetodo | None:
        with self._engine.connect() as c:
            linha = (
                c.execute(select(t.proposta_metodo).where(t.proposta_metodo.c.id == id_))
                .mappings()
                .first()
            )
        return PropostaMetodo(**linha) if linha else None

    def propostas(self, arquivo: str | None = None) -> list[PropostaMetodo]:
        consulta = select(t.proposta_metodo).order_by(t.proposta_metodo.c.id)
        if arquivo is not None:
            consulta = consulta.where(t.proposta_metodo.c.arquivo == arquivo)
        with self._engine.connect() as c:
            return [PropostaMetodo(**x) for x in c.execute(consulta).mappings()]

    def decidir_proposta(
        self,
        id_: int,
        estado: Literal["aprovada", "recusada"],
        quem: str,
        quem_id: str,
        quando: datetime,
        motivo: str | None,
    ) -> PropostaMetodo | None:
        with self._engine.begin() as c:
            r = c.execute(
                update(t.proposta_metodo)
                .where(t.proposta_metodo.c.id == id_, t.proposta_metodo.c.estado == "aberta")
                .values(
                    estado=estado,
                    decidido_por=quem,
                    decidido_por_id=quem_id,
                    decidido_em=quando,
                    motivo_decisao=motivo,
                )
            )
        return self.proposta(id_) if r.rowcount == 1 else None

    def publicar_proposta(
        self, id_: int, ramo: str, commit: str, quando: datetime
    ) -> PropostaMetodo | None:
        with self._engine.begin() as c:
            r = c.execute(
                update(t.proposta_metodo)
                .where(t.proposta_metodo.c.id == id_, t.proposta_metodo.c.estado == "aprovada")
                .values(estado="publicada", ramo=ramo, commit=commit, publicado_em=quando)
            )
        return self.proposta(id_) if r.rowcount == 1 else None

    def gravar_medicao(self, medicao: MedicaoRegistrada) -> MedicaoRegistrada:
        valores = {k: v for k, v in vars(medicao).items() if k != "id"}
        with self._engine.begin() as c:
            id_ = c.execute(
                insert(t.medicao).values(**valores).returning(t.medicao.c.id)
            ).scalar_one()
        return replace(medicao, id=id_)

    def medicoes(self, projeto: str | None = None) -> list[MedicaoRegistrada]:
        consulta = select(t.medicao).order_by(t.medicao.c.id)
        if projeto is not None:
            consulta = consulta.where(t.medicao.c.projeto == projeto)
        with self._engine.connect() as c:
            return [MedicaoRegistrada(**x) for x in c.execute(consulta).mappings()]

    def gravar_linha_de_base(self, linha: LinhaDeBaseRegistrada) -> LinhaDeBaseRegistrada:
        valores = {k: v for k, v in vars(linha).items() if k != "id"}
        try:
            with self._engine.begin() as c:
                id_ = c.execute(
                    insert(t.linha_de_base).values(**valores).returning(t.linha_de_base.c.id)
                ).scalar_one()
        except IntegrityError as e:
            if "uq_linha_de_base_versao" in str(e.orig):
                raise VersaoJaRegistrada(
                    f"{linha.projeto}: versão {linha.versao} já registrada"
                ) from e
            raise
        return replace(linha, id=id_)

    def linhas_de_base(self, projeto: str) -> list[LinhaDeBaseRegistrada]:
        consulta = (
            select(t.linha_de_base)
            .where(t.linha_de_base.c.projeto == projeto)
            .order_by(t.linha_de_base.c.versao)
        )
        with self._engine.connect() as c:
            return [LinhaDeBaseRegistrada(**x) for x in c.execute(consulta).mappings()]

    def gravar_marco(self, marco: MarcoRegistrado) -> MarcoRegistrado:
        valores = {k: v for k, v in vars(marco).items() if k != "id"}
        with self._engine.begin() as c:
            id_ = c.execute(insert(t.marco).values(**valores).returning(t.marco.c.id)).scalar_one()
        return replace(marco, id=id_)

    def marcos(self, projeto: str) -> list[MarcoRegistrado]:
        consulta = select(t.marco).where(t.marco.c.projeto == projeto).order_by(t.marco.c.id)
        with self._engine.connect() as c:
            return [MarcoRegistrado(**x) for x in c.execute(consulta).mappings()]

    def gravar_evento_entrega(self, evento: EventoEntrega) -> EventoEntrega:
        valores = {k: v for k, v in vars(evento).items() if k != "id"}
        with self._engine.begin() as c:
            id_ = c.execute(
                insert(t.entrega_evento).values(**valores).returning(t.entrega_evento.c.id)
            ).scalar_one()
        return replace(evento, id=id_)

    def gravar_papel(self, papel: PapelRegistrado) -> PapelRegistrado:
        valores = {k: v for k, v in vars(papel).items() if k != "id"}
        with self._engine.begin() as c:
            id_ = c.execute(insert(t.papel).values(**valores).returning(t.papel.c.id)).scalar_one()
        return replace(papel, id=id_)

    def papeis(self, projeto: str) -> list[PapelRegistrado]:
        consulta = select(t.papel).where(t.papel.c.projeto == projeto).order_by(t.papel.c.id)
        with self._engine.connect() as c:
            return [PapelRegistrado(**x) for x in c.execute(consulta).mappings()]

    def gravar_quorum(self, q: QuorumRegistrado) -> QuorumRegistrado:
        valores = {k: v for k, v in vars(q).items() if k != "id"}
        try:
            with self._engine.begin() as c:
                id_ = c.execute(
                    insert(t.quorum_ccb).values(**valores).returning(t.quorum_ccb.c.id)
                ).scalar_one()
        except IntegrityError as e:
            if "uq_quorum_ccb_versao" in str(e.orig):
                raise VersaoJaRegistrada(f"{q.projeto}: quórum {q.versao} já registrado") from e
            raise
        return replace(q, id=id_)

    def quoruns(self, projeto: str) -> list[QuorumRegistrado]:
        consulta = (
            select(t.quorum_ccb)
            .where(t.quorum_ccb.c.projeto == projeto)
            .order_by(t.quorum_ccb.c.versao)
        )
        with self._engine.connect() as c:
            return [QuorumRegistrado(**x) for x in c.execute(consulta).mappings()]

    def gravar_calibracao(self, cal: CalibracaoRegistrada) -> CalibracaoRegistrada:
        valores = {k: v for k, v in vars(cal).items() if k != "id"}
        try:
            with self._engine.begin() as c:
                id_ = c.execute(
                    insert(t.calibracao).values(**valores).returning(t.calibracao.c.id)
                ).scalar_one()
        except IntegrityError as e:
            if "uq_calibracao_versao" in str(e.orig):
                raise VersaoJaRegistrada(
                    f"{cal.projeto}: calibração {cal.versao} já registrada"
                ) from e
            raise
        return replace(cal, id=id_)

    def calibracoes(self, projeto: str) -> list[CalibracaoRegistrada]:
        consulta = (
            select(t.calibracao)
            .where(t.calibracao.c.projeto == projeto)
            .order_by(t.calibracao.c.versao)
        )
        with self._engine.connect() as c:
            return [CalibracaoRegistrada(**x) for x in c.execute(consulta).mappings()]

    def gravar_risco(self, risco: RiscoRegistrado) -> RiscoRegistrado:
        valores = {k: v for k, v in vars(risco).items() if k != "id"}
        with self._engine.begin() as c:
            id_ = c.execute(
                insert(t.risco_posicao).values(**valores).returning(t.risco_posicao.c.id)
            ).scalar_one()
        return replace(risco, id=id_)

    def riscos(self, projeto: str) -> list[RiscoRegistrado]:
        consulta = (
            select(t.risco_posicao)
            .where(t.risco_posicao.c.projeto == projeto)
            .order_by(t.risco_posicao.c.id)
        )
        with self._engine.connect() as c:
            return [RiscoRegistrado(**x) for x in c.execute(consulta).mappings()]

    def gravar_movimento_reserva(self, mov: MovimentoReserva) -> MovimentoReserva:
        valores = {k: v for k, v in vars(mov).items() if k != "id"}
        with self._engine.begin() as c:
            id_ = c.execute(
                insert(t.reserva_movimento).values(**valores).returning(t.reserva_movimento.c.id)
            ).scalar_one()
        return replace(mov, id=id_)

    def movimentos_reserva(self, projeto: str) -> list[MovimentoReserva]:
        consulta = (
            select(t.reserva_movimento)
            .where(t.reserva_movimento.c.projeto == projeto)
            .order_by(t.reserva_movimento.c.id)
        )
        with self._engine.connect() as c:
            return [MovimentoReserva(**x) for x in c.execute(consulta).mappings()]

    def eventos_entrega(self, projeto: str) -> list[EventoEntrega]:
        consulta = (
            select(t.entrega_evento)
            .where(t.entrega_evento.c.projeto == projeto)
            .order_by(t.entrega_evento.c.id)
        )
        with self._engine.connect() as c:
            return [EventoEntrega(**x) for x in c.execute(consulta).mappings()]
