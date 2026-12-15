"""Operações sobre a biblioteca — funções puras: acervo + pedido → `Delta`, ou `Recusa`.

Os quatro passos do registro (curador, protocolo §2) saem sempre juntos, no mesmo `Delta`:
cabeçalho (a própria `Versao`), linha no catálogo (`NovoArtefato`/`MudancaEstado`), linha no
histórico (`NovoEvento`) e varredura de derivados (`NovaAvaliacao` + `NovaPendencia`). O armazém
grava o `Delta` inteiro numa transação ou não grava nada (Art. 4: no mesmo ato, nunca "depois").

Recusa devolve **todas** as violações de uma vez — quem pediu corrige tudo numa volta só.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date

from prumo_motor.biblioteca.modelo import (
    RE_TIPO,
    TIPOS_RAIZ,
    Acervo,
    Artefato,
    AvaliacaoImpacto,
    Classificacao,
    ClassificacaoImpacto,
    Conclusao,
    Estado,
    EstadoPendencia,
    Evento,
    Motivador,
    Pendencia,
    Ponteiro,
    Precedencia,
    Projeto,
    RefVersao,
    ResultadoVarredura,
    Tema,
    TipoEvento,
    TipoPendencia,
    Versao,
    normalizar,
    tema_do_id,
)
from prumo_motor.dominio.ritos import Gate

PENDENTE_A_DESIGNAR = "[PENDENTE — a designar]"


class Recusa(Exception):
    """O pedido viola regra da biblioteca. Nada foi gravado."""

    def __init__(self, violacoes: Sequence[str]) -> None:
        self.violacoes = tuple(violacoes)
        super().__init__("; ".join(self.violacoes))


# ---------------------------------------------------------------------------------------------
# Delta: o que muda no acervo. O armazém aplica tudo ou nada.


@dataclass(frozen=True)
class NovoArtefato:
    id: str
    tipo: str


@dataclass(frozen=True)
class NovaVersao:
    versao: Versao


@dataclass(frozen=True)
class NovaAprovacao:
    ref: RefVersao
    aprovador: str


@dataclass(frozen=True)
class MudancaEstado:
    id: str
    estado: Estado
    superado_por: RefVersao | None = None
    saida_em: date | None = None
    motivo_saida: str | None = None


@dataclass(frozen=True)
class NovoEvento:
    evento: Evento


@dataclass(frozen=True)
class NovaAvaliacao:
    avaliacao: AvaliacaoImpacto


@dataclass(frozen=True)
class NovaPendencia:
    pendencia: Pendencia


@dataclass(frozen=True)
class EncerramentoPendencia:
    numero: int
    estado: EstadoPendencia
    resolucao: str
    data: date


@dataclass(frozen=True)
class NovaVarredura:
    resultado: ResultadoVarredura


Mudanca = (
    NovoArtefato
    | NovaVersao
    | NovaAprovacao
    | MudancaEstado
    | NovoEvento
    | NovaAvaliacao
    | NovaPendencia
    | EncerramentoPendencia
    | NovaVarredura
)
Delta = tuple[Mudanca, ...]


def aplicar(acervo: Acervo, delta: Delta) -> Acervo:
    """Aplica o delta e devolve um acervo novo. É a semântica que o armazém Postgres replica."""
    artefatos = dict(acervo.artefatos)
    historico = list(acervo.historico)
    avaliacoes = list(acervo.avaliacoes)
    pendencias = {p.numero: p for p in acervo.pendencias}
    varreduras = list(acervo.varreduras)
    for m in delta:
        match m:
            case NovoArtefato(id=id_, tipo=tipo):
                if id_ in artefatos:
                    raise ValueError(f"{id_} já existe")
                artefatos[id_] = Artefato(id_, tipo, (), Estado.RASCUNHO)
            case NovaVersao(versao=v):
                a = artefatos[v.id]
                if a.versoes and v.numero <= a.ultima.numero:
                    raise ValueError(f"{v.ref}: versões são sequenciais e imutáveis")
                artefatos[v.id] = replace(a, versoes=(*a.versoes, v))
            case NovaAprovacao(ref=ref, aprovador=aprovador):
                a = artefatos[ref.id]
                if ref.versao in a.aprovacoes:
                    raise ValueError(f"{ref} já tem aprovação registrada")
                artefatos[ref.id] = replace(a, aprovacoes={**a.aprovacoes, ref.versao: aprovador})
            case MudancaEstado(id=id_):
                artefatos[id_] = replace(
                    artefatos[id_],
                    estado=m.estado,
                    superado_por=m.superado_por,
                    saida_em=m.saida_em,
                    motivo_saida=m.motivo_saida,
                )
            case NovoEvento(evento=e):
                historico.append(e)
            case NovaAvaliacao(avaliacao=av):
                avaliacoes.append(av)
            case NovaPendencia(pendencia=p):
                if p.numero in pendencias:
                    raise ValueError(f"pendência #{p.numero} já existe")
                pendencias[p.numero] = p
            case EncerramentoPendencia(numero=n):
                p = pendencias[n]
                if not p.aberta:
                    raise ValueError(f"pendência #{n} já está encerrada")
                pendencias[n] = replace(
                    p, estado=m.estado, resolucao=m.resolucao, encerrada_em=m.data
                )
            case NovaVarredura(resultado=r):
                varreduras.append(r)
    return replace(
        acervo,
        artefatos=artefatos,
        historico=tuple(historico),
        avaliacoes=tuple(avaliacoes),
        pendencias=tuple(sorted(pendencias.values(), key=lambda p: p.numero)),
        varreduras=tuple(varreduras),
    )


def delta_de_acervo(acervo: Acervo) -> Delta:
    """Reconstrói o acervo inteiro como delta — para carregar uma importação no armazém."""
    delta: list[Mudanca] = []
    for a in acervo.todos():
        delta.append(NovoArtefato(a.id, a.tipo))
        delta.extend(NovaVersao(v) for v in a.versoes)
        delta.extend(
            NovaAprovacao(RefVersao(a.id, n), quem) for n, quem in sorted(a.aprovacoes.items())
        )
        delta.append(MudancaEstado(a.id, a.estado, a.superado_por, a.saida_em, a.motivo_saida))
    delta.extend(NovoEvento(e) for e in acervo.historico)
    delta.extend(NovaAvaliacao(av) for av in acervo.avaliacoes)
    for p in acervo.pendencias:
        aberta = replace(p, estado=EstadoPendencia.ABERTA, resolucao=None, encerrada_em=None)
        delta.append(NovaPendencia(aberta))
        if not p.aberta:
            assert p.resolucao is not None and p.encerrada_em is not None
            delta.append(EncerramentoPendencia(p.numero, p.estado, p.resolucao, p.encerrada_em))
    delta.extend(NovaVarredura(r) for r in acervo.varreduras)
    return tuple(delta)


# ---------------------------------------------------------------------------------------------
# Regras compartilhadas


def e_escritorio(nome: str) -> bool:
    """O escritório (os agentes `prumo-*`) não é autor nem aprovador de conteúdo (Art. 3)."""
    n = normalizar(nome)
    return n.startswith("prumo") or n in {"escritorio", "escritorio de projetos"}


def _texto_bases(bases: Sequence[RefVersao]) -> str:
    return ", ".join(str(b) for b in bases) or "—"


@dataclass(frozen=True)
class AvaliacaoDerivado:
    """Como um derivado fica depois que a base mudou. Revisão e obsolescência viram pendência."""

    classificacao: ClassificacaoImpacto
    dono: str | None = None
    prazo: date | None = None
    por_que_importa: str | None = None


def _avaliar_derivados(
    acervo: Acervo,
    id_: str,
    base_nova: RefVersao,
    impacto: Mapping[str, AvaliacaoDerivado],
    hoje: date,
    quem: str,
    gate: Gate | None,
    violacoes: list[str],
) -> tuple[list[Mudanca], list[RefVersao]]:
    """Passo 4 do registro: toda versão nova exige classificar cada derivado da anterior."""
    derivados = acervo.derivados(id_)
    esperados = {d.id for d in derivados}
    faltam = sorted(esperados - set(impacto))
    sobram = sorted(set(impacto) - esperados)
    if faltam:
        violacoes.append(
            "varredura de derivados incompleta — classifique "
            + ", ".join(str(acervo.artefatos[d].ultima.ref) for d in faltam)
            + " como continua válido / precisa de revisão / obsoleto (curador, passo 4)"
        )
    if sobram:
        violacoes.append(f"{', '.join(sobram)} não se apoia(m) em {id_}: avaliação sem objeto")

    mudancas: list[Mudanca] = []
    a_revisar: list[RefVersao] = []
    proximo = acervo.proximo_numero_pendencia()
    for d in derivados:
        av = impacto.get(d.id)
        if av is None:
            continue
        ref = d.ultima.ref
        if av.classificacao is not ClassificacaoImpacto.CONTINUA_VALIDO:
            if not (av.dono and av.dono.strip() and av.prazo):
                violacoes.append(f"{ref} {av.classificacao}: pendência exige dono e prazo (Art. 9)")
                continue
            a_revisar.append(ref)
            base_anterior = next(b for b in d.ultima.bases if b.id == id_)
            mudancas.append(
                NovaPendencia(
                    Pendencia(
                        numero=proximo,
                        tipo=TipoPendencia.REVISAO,
                        descricao=(
                            f"{ref} derivado de {base_anterior} (superada por {base_nova}) — "
                            f"{av.classificacao}"
                        ),
                        por_que_importa=av.por_que_importa
                        or "Artefato vigente apoiado em versão superada",
                        consequencia=f"Quem consultar {d.id} decide sobre informação velha",
                        dono=av.dono,
                        prazo=av.prazo,
                        aberta_em=hoje,
                        gate=gate,
                        referencia=ref,
                    )
                )
            )
            proximo += 1
        mudancas.append(
            NovaAvaliacao(AvaliacaoImpacto(hoje, ref, base_nova, av.classificacao, quem))
        )
        mudancas.append(
            NovoEvento(
                Evento(
                    hoje,
                    TipoEvento.IMPACTO_AVALIADO,
                    ref.id,
                    ref.versao,
                    f"{av.classificacao} — base {base_nova}",
                    str(base_nova),
                    quem,
                    gate,
                )
            )
        )
    return mudancas, a_revisar


# ---------------------------------------------------------------------------------------------
# Publicar


@dataclass(frozen=True)
class PedidoPublicacao:
    """O que um agente (ou pessoa) entrega ao curador para entrar na biblioteca."""

    documento: str
    motivador: Motivador
    autor: str
    conteudo: str
    classificacao: Classificacao
    bases: tuple[RefVersao, ...] = ()
    id: str | None = None
    tema: Tema | None = None
    tipo: str | None = None
    gate: Gate | None = None
    estado: Estado = Estado.RASCUNHO
    aprovador: str | None = None
    data_evento: date | None = None
    solicitado_por: str | None = None
    impacto: Mapping[str, AvaliacaoDerivado] = field(default_factory=dict)
    precedencia: Precedencia | None = None
    ponteiro: Ponteiro | None = None


@dataclass(frozen=True)
class Recibo:
    """Handoff do curador: ID + versão + caminho, os derivados a revisar e a última varredura.

    Nunca devolve o texto do artefato.
    """

    ref: RefVersao
    caminho: str
    derivados_a_revisar: tuple[RefVersao, ...] = ()
    ultima_varredura: Conclusao | None = None


def publicar(acervo: Acervo, pedido: PedidoPublicacao, hoje: date) -> tuple[Delta, Recibo]:
    v: list[str] = []
    quem = pedido.solicitado_por or pedido.autor

    if not pedido.documento.strip():
        v.append("documento sem nome")
    if not pedido.autor.strip():
        v.append(f"artefato sem autor — use '{PENDENTE_A_DESIGNAR}' e trate como achado (Art. 3)")

    anterior: Artefato | None = None
    if pedido.id is None:
        if pedido.tema is None or pedido.tipo is None:
            v.append("artefato novo precisa de tema e tipo")
            raise Recusa(v)
        tema, tipo = pedido.tema, pedido.tipo
        if not RE_TIPO.match(tipo):
            v.append(f"tipo '{tipo}' fora do padrão kebab-case (vira nome de arquivo, §3)")
        dup = next((a for a in acervo.vigentes() if a.tipo == tipo), None)
        if dup:
            v.append(
                f"já existe {dup.id} vigente do tipo '{tipo}' — publique nova versão dele em vez "
                "de gerar o mesmo artefato duas vezes (biblioteca §10)"
            )
        id_ = acervo.proximo_id(tema)
        numero = 1
    else:
        anterior = acervo.artefato(pedido.id)
        if anterior is None:
            raise Recusa([*v, f"{pedido.id} não está no catálogo"])
        if not anterior.vigente:
            v.append(f"{pedido.id} está {anterior.estado}: não recebe versão nova")
        id_, tipo, tema = anterior.id, anterior.tipo, anterior.tema
        if pedido.tipo not in (None, tipo) or pedido.tema not in (None, tema):
            v.append(f"{id_} é '{tipo}' em {tema}: tema e tipo não mudam entre versões")
        numero = anterior.ultima.numero + 1
        if hoje < anterior.ultima.data_inclusao:
            v.append(f"data de inclusão {hoje} anterior à da {anterior.ultima.ref}")

    fonte = tema is Tema.FONTES
    _validar_bases(acervo, id_, tipo, fonte, pedido.bases, v)
    _validar_fonte(pedido, fonte, v)
    _validar_autoria(tema, pedido.autor, pedido.estado, pedido.aprovador, v)
    if pedido.data_evento and pedido.data_evento > hoje:
        v.append(f"data do evento {pedido.data_evento} no futuro")
    if not fonte and not pedido.conteudo.strip():
        v.append("artefato sem conteúdo")

    versao_nova = RefVersao(id_, numero)
    mudancas_impacto: list[Mudanca] = []
    a_revisar: list[RefVersao] = []
    if anterior is not None:
        mudancas_impacto, a_revisar = _avaliar_derivados(
            acervo, id_, versao_nova, pedido.impacto, hoje, quem, pedido.gate, v
        )
    elif pedido.impacto:
        v.append("artefato novo não tem derivados para avaliar")

    if v:
        raise Recusa(v)

    versao = Versao(
        id=id_,
        numero=numero,
        documento=pedido.documento.strip(),
        tipo=tipo,
        data_inclusao=hoje,
        motivador=pedido.motivador,
        bases=tuple(pedido.bases),
        autor=pedido.autor.strip(),
        classificacao=pedido.classificacao,
        conteudo=pedido.conteudo,
        gate=pedido.gate,
        data_evento=pedido.data_evento,
        precedencia=pedido.precedencia,
        ponteiro=pedido.ponteiro,
    )
    delta: list[Mudanca] = []
    if anterior is None:
        delta.append(NovoArtefato(id_, tipo))
    delta.append(NovaVersao(versao))
    delta.append(MudancaEstado(id_, pedido.estado))
    bases_txt = _texto_bases(versao.bases)
    if anterior is None:
        tipo_evento = TipoEvento.IMPORTADO if fonte else TipoEvento.CRIADO
        delta.append(
            NovoEvento(
                Evento(
                    hoje,
                    tipo_evento,
                    id_,
                    numero,
                    str(versao.motivador),
                    bases_txt,
                    quem,
                    pedido.gate,
                )
            )
        )
    else:
        delta.append(
            NovoEvento(
                Evento(
                    hoje,
                    TipoEvento.REVISADO,
                    id_,
                    numero,
                    str(versao.motivador),
                    bases_txt,
                    quem,
                    pedido.gate,
                )
            )
        )
        delta.append(
            NovoEvento(
                Evento(
                    hoje,
                    TipoEvento.SUPERADO,
                    id_,
                    anterior.ultima.numero,
                    f"Substituído por {versao.ref}",
                    "—",
                    "—",
                    None,
                )
            )
        )
    if pedido.estado is Estado.APROVADO:
        assert pedido.aprovador is not None
        delta.append(NovaAprovacao(versao.ref, pedido.aprovador.strip()))
        delta.append(
            NovoEvento(
                Evento(
                    hoje,
                    TipoEvento.APROVADO,
                    id_,
                    numero,
                    f"Aprovado por {pedido.aprovador.strip()}",
                    "—",
                    quem,
                    pedido.gate,
                )
            )
        )
    delta.extend(mudancas_impacto)
    return tuple(delta), Recibo(versao.ref, versao.caminho, tuple(a_revisar))


def _validar_bases(
    acervo: Acervo,
    id_: str,
    tipo: str,
    fonte: bool,
    bases: Sequence[RefVersao],
    v: list[str],
) -> None:
    if not bases and not fonte and tipo not in TIPOS_RAIZ:
        v.append(
            "documentos-base vazio fora da raiz da árvore: cite ID + versão do que este "
            "documento se apoia (biblioteca §4)"
        )
    if len(set(bases)) != len(bases):
        v.append("documentos-base repetidos")
    for b in bases:
        if b.id == id_:
            v.append(f"{b}: um artefato não é base de si mesmo")
            continue
        alvo = acervo.artefato(b.id)
        if alvo is None:
            if tema_do_id(b.id) is Tema.FONTES:
                v.append(f"{b.id} citado como fonte e ausente — catalogue a fonte antes (§7)")
            else:
                v.append(f"{b.id} não está no catálogo")
        elif alvo.versao(b.versao) is None:
            v.append(f"{b} não existe — a última é {alvo.ultima.ref} (linhagem fabricada)")
        elif not alvo.vigente or b.versao != alvo.ultima.numero:
            atual = alvo.superado_por if alvo.superado_por else alvo.ultima.ref
            v.append(
                f"{b} está superada ({alvo.estado}; vigente: {atual}) — documento novo não "
                "nasce de informação velha"
            )


def _validar_fonte(pedido: PedidoPublicacao, fonte: bool, v: list[str]) -> None:
    if fonte:
        if pedido.precedencia is None:
            v.append(
                "fonte externa sem precedência (contrato > ata > plano > e-mail > sistema "
                "> verbal — Art. 1)"
            )
        if not pedido.conteudo.strip() and pedido.ponteiro is None:
            v.append(
                "fonte externa sem conteúdo e sem ponteiro: guarde o documento ou registre "
                "onde está, quem dá acesso, data de consulta e resumo (§7)"
            )
    elif pedido.precedencia is not None or pedido.ponteiro is not None:
        v.append("precedência e ponteiro são campos de fonte externa (99-fontes-externas)")


def _validar_autoria(
    tema: Tema, autor: str, estado: Estado, aprovador: str | None, v: list[str]
) -> None:
    if estado not in (Estado.RASCUNHO, Estado.EM_REVISAO, Estado.APROVADO):
        v.append(f"publicação nasce Rascunho, Em revisão ou Aprovado, não {estado}")
    conteudo_de_terceiro = tema is Tema.QUALIFICACAO
    if conteudo_de_terceiro and autor.strip() and e_escritorio(autor):
        v.append(
            f"{tema}: o escritório não é autor de conteúdo funcional, técnico ou de teste — "
            f"entregue a moldura com autor '{PENDENTE_A_DESIGNAR}' (Art. 3)"
        )
    if estado is Estado.APROVADO:
        _validar_aprovador(tema, autor, aprovador, v)
    elif aprovador:
        v.append("aprovador só se registra quando o estado é Aprovado")


def _validar_aprovador(tema: Tema, autor: str, aprovador: str | None, v: list[str]) -> None:
    if not aprovador or not aprovador.strip():
        v.append("aprovado sem aprovador nomeado")
        return
    if normalizar(aprovador) == normalizar(autor):
        v.append("quem produz não aprova o próprio artefato (Art. 3)")
    if aprovador.strip() == PENDENTE_A_DESIGNAR:
        v.append("aprovador a designar não aprova")
    if tema is Tema.QUALIFICACAO and e_escritorio(aprovador):
        v.append(
            f"{tema}: o escritório não aprova conteúdo funcional, técnico ou de teste (Art. 3)"
        )
    if autor.strip() == PENDENTE_A_DESIGNAR:
        v.append(f"artefato com autor '{PENDENTE_A_DESIGNAR}' não pode ser aprovado (Art. 3)")


# ---------------------------------------------------------------------------------------------
# Mudanças de estado


def aprovar(acervo: Acervo, id_: str, aprovador: str, hoje: date, solicitado_por: str) -> Delta:
    a = acervo.artefato(id_)
    if a is None:
        raise Recusa([f"{id_} não está no catálogo"])
    v: list[str] = []
    if not a.vigente:
        v.append(f"{id_} está {a.estado}")
    if a.estado is Estado.APROVADO:
        v.append(f"{a.ultima.ref} já está aprovado por {a.aprovador}")
    _validar_aprovador(a.tema, a.ultima.autor, aprovador, v)
    if v:
        raise Recusa(v)
    ref = a.ultima.ref
    return (
        NovaAprovacao(ref, aprovador.strip()),
        MudancaEstado(id_, Estado.APROVADO),
        NovoEvento(
            Evento(
                hoje,
                TipoEvento.APROVADO,
                id_,
                ref.versao,
                f"Aprovado por {aprovador.strip()}",
                "—",
                solicitado_por,
                a.ultima.gate,
            )
        ),
    )


def enviar_para_revisao(acervo: Acervo, id_: str) -> Delta:
    a = acervo.artefato(id_)
    if a is None or a.estado is not Estado.RASCUNHO:
        raise Recusa([f"{id_}: só rascunho vai para revisão"])
    return (MudancaEstado(id_, Estado.EM_REVISAO),)


def arquivar(
    acervo: Acervo,
    id_: str,
    motivador: Motivador,
    hoje: date,
    solicitado_por: str,
    impacto: Mapping[str, AvaliacaoDerivado] | None = None,
) -> tuple[Delta, tuple[RefVersao, ...]]:
    """Sai de circulação sem substituto (escopo cancelado, fase encerrada)."""
    a = acervo.artefato(id_)
    if a is None:
        raise Recusa([f"{id_} não está no catálogo"])
    v: list[str] = []
    if not a.vigente:
        v.append(f"{id_} já está {a.estado}")
    mud, a_revisar = _avaliar_derivados(
        acervo, id_, a.ultima.ref, impacto or {}, hoje, solicitado_por, None, v
    )
    if v:
        raise Recusa(v)
    delta: list[Mudanca] = [
        MudancaEstado(id_, Estado.ARQUIVADO, None, hoje, str(motivador)),
        NovoEvento(
            Evento(
                hoje,
                TipoEvento.ARQUIVADO,
                id_,
                a.ultima.numero,
                str(motivador),
                "—",
                solicitado_por,
                None,
            )
        ),
        *mud,
    ]
    return tuple(delta), tuple(a_revisar)


def superar_por(
    acervo: Acervo,
    id_: str,
    por: str,
    motivador: Motivador,
    hoje: date,
    solicitado_por: str,
    impacto: Mapping[str, AvaliacaoDerivado] | None = None,
) -> tuple[Delta, tuple[RefVersao, ...]]:
    """Marca um artefato como superado por outro — é como se resolve duplicidade (§9)."""
    a, b = acervo.artefato(id_), acervo.artefato(por)
    v: list[str] = []
    if a is None or b is None:
        raise Recusa([f"{x} não está no catálogo" for x, y in ((id_, a), (por, b)) if y is None])
    if id_ == por:
        v.append("um artefato não supera a si mesmo")
    if not a.vigente:
        v.append(f"{id_} já está {a.estado}")
    if not b.vigente:
        v.append(f"{por} está {b.estado}: não substitui ninguém")
    substituto = b.ultima.ref
    mud, a_revisar = _avaliar_derivados(
        acervo, id_, substituto, impacto or {}, hoje, solicitado_por, None, v
    )
    if v:
        raise Recusa(v)
    delta: list[Mudanca] = [
        MudancaEstado(id_, Estado.SUPERADO, substituto, hoje, str(motivador)),
        NovoEvento(
            Evento(
                hoje,
                TipoEvento.SUPERADO,
                id_,
                a.ultima.numero,
                f"Substituído por {substituto} — {motivador}",
                "—",
                solicitado_por,
                None,
            )
        ),
        *mud,
    ]
    return tuple(delta), tuple(a_revisar)


# ---------------------------------------------------------------------------------------------
# Pendências do acervo


@dataclass(frozen=True)
class PedidoPendencia:
    tipo: TipoPendencia
    descricao: str
    por_que_importa: str
    consequencia: str
    dono: str
    prazo: date
    gate: Gate | None = None
    referencia: RefVersao | None = None
    caminho_esperado: str | None = None


def abrir_pendencia(acervo: Acervo, pedido: PedidoPendencia, hoje: date) -> tuple[Delta, int]:
    numero = acervo.proximo_numero_pendencia()
    try:
        p = Pendencia(
            numero=numero,
            tipo=pedido.tipo,
            descricao=pedido.descricao.strip(),
            por_que_importa=pedido.por_que_importa.strip(),
            consequencia=pedido.consequencia.strip(),
            dono=pedido.dono.strip(),
            prazo=pedido.prazo,
            aberta_em=hoje,
            gate=pedido.gate,
            referencia=pedido.referencia,
            caminho_esperado=pedido.caminho_esperado,
        )
    except ValueError as e:
        raise Recusa([str(e)]) from e
    if pedido.referencia and acervo.versao(pedido.referencia) is None:
        raise Recusa([f"{pedido.referencia} não existe"])
    return (NovaPendencia(p),), numero


def resolver_pendencia(acervo: Acervo, numero: int, por: RefVersao, hoje: date) -> Delta:
    """Reconstrução com fonte: a pendência sai porque o artefato agora existe e foi lido."""
    p = acervo.pendencia(numero)
    v: list[str] = []
    if p is None or not p.aberta:
        raise Recusa([f"pendência #{numero} não está aberta"])
    if acervo.versao(por) is None:
        v.append(f"{por} não está no catálogo — fonte é arquivo localizado e lido")
    if p.tipo is TipoPendencia.FONTE_DECLARADA and tema_do_id(por.id) is not Tema.FONTES:
        v.append("fonte declarada se resolve com a fonte catalogada em 99-fontes-externas (FON)")
    if v:
        raise Recusa(v)
    return (EncerramentoPendencia(numero, EstadoPendencia.RESOLVIDA, str(por), hoje),)


def encerrar_nao_reconstituivel(acervo: Acervo, numero: int, decisao: str, hoje: date) -> Delta:
    """`[NÃO RECONSTITUÍVEL — decisão GOV-xxx]`: só com decisão de governança aprovada."""
    p = acervo.pendencia(numero)
    if p is None or not p.aberta:
        raise Recusa([f"pendência #{numero} não está aberta"])
    gov = acervo.artefato(decisao)
    if gov is None or gov.tema is not Tema.GOVERNANCA:
        raise Recusa([f"{decisao}: encerrar como não reconstituível exige decisão GOV catalogada"])
    if gov.estado is not Estado.APROVADO:
        raise Recusa([f"{decisao} está {gov.estado}: decisão sem aprovação não encerra pendência"])
    return (EncerramentoPendencia(numero, EstadoPendencia.NAO_RECONSTITUIVEL, decisao, hoje),)


# ---------------------------------------------------------------------------------------------
# Histórico e varredura


def corrigir(
    acervo: Acervo, data_ref: date, id_ref: str, descricao: str, hoje: date, solicitado_por: str
) -> Delta:
    """O histórico não se edita: correção é linha nova `CORRIGIDO` apontando a anterior."""
    if not any(e.data == data_ref and e.id == id_ref for e in acervo.historico):
        raise Recusa([f"não há entrada de {id_ref} em {data_ref} no histórico"])
    if not descricao.strip():
        raise Recusa(["correção sem descrição"])
    return (
        NovoEvento(
            Evento(
                hoje,
                TipoEvento.CORRIGIDO,
                id_ref,
                None,
                f"Corrige a entrada de {data_ref.isoformat()}: {descricao.strip()}",
                "—",
                solicitado_por,
                None,
            )
        ),
    )


def registrar_varredura(resultado: ResultadoVarredura, solicitado_por: str) -> Delta:
    com_itens = sum(1 for i in resultado.verificacoes if not i.ok)
    return (
        NovaVarredura(resultado),
        NovoEvento(
            Evento(
                resultado.data,
                TipoEvento.VARREDURA,
                None,
                None,
                f"{resultado.conclusao} — {com_itens} de 9 verificações com itens",
                "—",
                solicitado_por,
                resultado.gate,
            )
        ),
    )


def criar_projeto(slug: str, nome: str, curador: str, hoje: date) -> Acervo:
    return Acervo(Projeto(slug, nome, curador, hoje))
