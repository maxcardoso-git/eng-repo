"""Portões de entrada no escritório: checklists do G0 e do GA, e o veredito de cada um.

Fonte: `prumo-gates/references/gates-de-validacao.md` (seções "GA" e "G0"), a tabela "Os sete
portões" de `prumo-gates/SKILL.md` ("Bloqueia se faltar") e `CONSTITUICAO.md` Arts. 2 e 5. O texto
de cada item é o do método, palavra por palavra — o teste de conformidade confere.

Quais itens bloqueiam: a coluna "Bloqueia se faltar" da tabela de `prumo-gates/SKILL.md` e, no GA,
a linha "Bloqueia a recomendação em GA". Onde as duas divergem (mandato vigente no GA), vale o texto
do item — sem mandato, o veredito máximo é *assumir com ressalvas* (achado 18 da ARQUITETURA).

O G0 e o GA não medem desempenho: perguntam se dá para começar (ou assumir) e com o quê. Por isso
o veredito sai do checklist, e custo e risco entram como as duas dimensões que bloqueiam (Art. 5).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import Enum

from .gates import AvaliacaoDimensao, Dimensao, Veredito
from .limiares import Limiares
from .numero import Farol
from .riscos import Risco
from .ritos import Gate


class Atendimento(Enum):
    CUMPRIDO = "✓"
    FALTA = "✗"
    A_DECIDIR = "a decidir neste portão"


@dataclass(frozen=True)
class ItemChecklist:
    chave: str
    texto: str  # como está no método
    rotulo: str  # curto, para dizer o que falta
    bloqueia: bool  # faltando, a recomendação é segurar


@dataclass(frozen=True)
class ItemAvaliado:
    item: ItemChecklist
    atendimento: Atendimento
    evidencia: str  # artefato, fonte — ou o que falta e onde está a pendência

    def __post_init__(self) -> None:
        if not self.evidencia.strip():
            raise ValueError(
                f"{self.item.chave}: item de gate sem evidência — 'ok verbal' não passa"
            )


ITENS_G0: tuple[ItemChecklist, ...] = (
    ItemChecklist(
        "termo",
        "Termo de abertura (ou equivalente aprovado) com objetivo, patrocinador, restrições.",
        "termo com objetivo e patrocinador",
        True,
    ),
    ItemChecklist(
        "alcada",
        "**Alçada do GP e do CCB registrada** (quem decide o quê, a partir de qual valor).",
        "alçada registrada",
        True,
    ),
    ItemChecklist(
        "premissas",
        "Premissas e restrições iniciais registradas.",
        "restrições registradas",
        True,
    ),
    ItemChecklist(
        "partes",
        "Partes interessadas identificadas em nível inicial.",
        "partes interessadas",
        False,
    ),
    ItemChecklist(
        "business_case",
        "Business case ou justificativa de investimento (quando o porte exigir) — **é a "
        "referência da revisão de benefício no G4**.",
        "justificativa de investimento",
        False,
    ),
    ItemChecklist(
        "teto",
        'Orçamento-teto ou ordem de magnitude explícita — "vamos vendo" não é G0.',
        "teto ou ordem de grandeza",
        True,
    ),
    ItemChecklist(
        "riscos",
        "Riscos iniciais de investir vs. não investir nomeados.",
        "riscos iniciais nomeados",
        False,  # fora da coluna "Bloqueia se faltar"; risco 🔴 bloqueia pelo Art. 5
    ),
    ItemChecklist(
        "biblioteca",
        "**Biblioteca do projeto criada** com `CATALOGO.md` e `HISTORICO.md`; artefatos "
        "pré-existentes migrados e catalogados.",
        "biblioteca criada",
        True,
    ),
)

ITENS_GA: tuple[ItemChecklist, ...] = (
    ItemChecklist(
        "marco",
        "**Marco de assunção** datado, com o evento que o disparou e a fonte.",
        "marco de assunção",
        True,
    ),
    ItemChecklist(
        "mandato",
        "**Fonte de mandato vigente** identificada — contrato, aditivo ou OS **em vigor hoje**, "
        "não o termo original. Sem nenhuma, `[SEM MANDATO RASTREÁVEL]`: o veredito máximo é "
        "*assumir com ressalvas*.",
        "fonte de mandato vigente",
        False,  # não bloqueia: limita o veredito a "com ressalvas"
    ),
    ItemChecklist(
        "alcada",
        "**Alçada vigente registrada** (quem decide o quê hoje, a partir de qual valor). "
        "`[SEM ALÇADA FORMALIZADA]` é achado, e a partir dali todo veredito é recomendação "
        "(Art. 2).",
        "alçada vigente",
        False,
    ),
    ItemChecklist(
        "mapa",
        "**Mapa de operabilidade** publicado: o que cada agente consegue fazer com as fontes que "
        "existem, e o que destrava cada 🔴. **Cada linha aponta a fonte verificada ou o item do "
        "inventário que falta.**",
        "mapa de operabilidade",
        True,
    ),
    ItemChecklist(
        "linha_de_base",
        "**Linha de base de partida** publicada, **com a declaração de corte** (o que ela não "
        "afirma sobre o passado) escrita no corpo do artefato, não em nota de rodapé.",
        "linha de base de partida com declaração de corte",
        True,
    ),
    ItemChecklist(
        "inventario",
        "**Inventário do não-sabido**: o que não foi possível reconstruir, cada item com dono, "
        "prazo e **a consequência de seguir sem ele**. É o produto principal deste gate (Art. 9).",
        "inventário do não-sabido",
        True,
    ),
    ItemChecklist(
        "riscos_heranca",
        "**Riscos de herança** nomeados: prazo contratual de notificação vencido ou correndo, "
        "entrega sem aceite formal, reserva sem saldo rastreável, dependência sem dono.",
        "riscos de herança",
        False,
    ),
    ItemChecklist(
        "biblioteca",
        "**Biblioteca criada e migração concluída**, com a varredura de saúde e a conclusão "
        "(acervo confiável / com ressalvas / não confiável).",
        "biblioteca e varredura",
        False,
    ),
)

ITENS: dict[Gate, tuple[ItemChecklist, ...]] = {Gate.G0: ITENS_G0, Gate.GA: ITENS_GA}

TEXTO_VEREDITO: dict[Gate, dict[Veredito, str]] = {
    Gate.G0: {
        Veredito.PROSSEGUIR: "Recomendo iniciar",
        Veredito.COM_RESSALVAS: "Iniciar com ressalvas",
        Veredito.SEGURAR: "Recomendo não iniciar sem",
    },
    Gate.GA: {
        Veredito.PROSSEGUIR: "Recomendo assumir",
        Veredito.COM_RESSALVAS: "Assumir com ressalvas",
        Veredito.SEGURAR: "Recomendo não assumir sem",
    },
}


@dataclass(frozen=True)
class ResultadoPortao:
    gate: Gate
    veredito: Veredito
    itens: tuple[ItemAvaliado, ...]
    dimensoes: tuple[AvaliacaoDimensao, ...]
    condicoes: tuple[str, ...]  # o que falta para não segurar
    ressalvas: tuple[str, ...]  # cada uma vira plano datado
    natureza: str
    declaracao_limiares: str
    observacoes: tuple[str, ...] = field(default_factory=tuple)

    @property
    def texto(self) -> str:
        base = TEXTO_VEREDITO[self.gate][self.veredito]
        if self.veredito is Veredito.SEGURAR:
            return f"{base}: {'; '.join(self.condicoes)}"
        return base


# ---------------------------------------------------------------------------------------------
# Dimensões que bloqueiam (Art. 5)


def farol_custo_g0(
    teto: float | None, natureza: str | None, fonte: str | None
) -> AvaliacaoDimensao:
    if teto is None:
        return AvaliacaoDimensao(
            Dimensao.CUSTO, Farol.VERMELHO, "sem teto nem ordem de grandeza com fonte"
        )
    if natureza != "teto":
        return AvaliacaoDimensao(
            Dimensao.CUSTO, Farol.AMARELO, f"ordem de grandeza, não teto — {fonte}"
        )
    return AvaliacaoDimensao(Dimensao.CUSTO, Farol.VERDE, f"teto com fonte — {fonte}")


def farol_custo_ga(ont_fonte: str | None, saldo_fonte: str | None) -> AvaliacaoDimensao:
    """O GA não mede desempenho: pergunta se há contra o que medir a partir do marco."""
    if ont_fonte and saldo_fonte:
        return AvaliacaoDimensao(
            Dimensao.CUSTO, Farol.VERDE, f"ONT ({ont_fonte}) e saldo no marco ({saldo_fonte})"
        )
    if ont_fonte:
        return AvaliacaoDimensao(
            Dimensao.CUSTO,
            Farol.AMARELO,
            f"ONT com fonte ({ont_fonte}); saldo no marco sem fonte — envelope remanescente "
            "não se calcula",
        )
    return AvaliacaoDimensao(Dimensao.CUSTO, Farol.AMARELO, "[ONT TOTAL NÃO RASTREÁVEL]")


def farol_riscos_iniciais(
    riscos: Sequence[Risco], lim: Limiares, quantificados: bool
) -> AvaliacaoDimensao:
    """Regra de `prumo-riscos` ("O que bloqueia a recomendação"): ≥ N altos sem resposta."""
    if not quantificados:
        return AvaliacaoDimensao(
            Dimensao.RISCO,
            Farol.AMARELO,
            f"{len(riscos)} risco(s) nomeado(s), sem impacto em R$: sem `T` as escalas não existem",
        )
    if not riscos:
        return AvaliacaoDimensao(Dimensao.RISCO, Farol.AMARELO, "nenhum risco inicial nomeado")
    altos = [r for r in riscos if r.alto(lim)]
    sem_resposta = [r for r in altos if not r.com_resposta and not r.decisao_ccb]
    sem_dono = [r for r in riscos if not r.dono]
    evidencia = (
        f"{len(riscos)} risco(s); {len(altos)} alto(s); alto(s) sem resposta: "
        f"{', '.join(r.id for r in sem_resposta) or '—'}"
    )
    if sem_dono:
        evidencia += f"; sem dono: {', '.join(r.id for r in sem_dono)}"
    if len(sem_resposta) >= lim.riscos_altos_bloqueio.valor:
        return AvaliacaoDimensao(Dimensao.RISCO, Farol.VERMELHO, evidencia)
    if sem_resposta or sem_dono:
        return AvaliacaoDimensao(Dimensao.RISCO, Farol.AMARELO, evidencia)
    return AvaliacaoDimensao(Dimensao.RISCO, Farol.VERDE, evidencia)


# ---------------------------------------------------------------------------------------------
# Veredito


def avaliar_portao(
    gate: Gate,
    itens: Sequence[ItemAvaliado],
    custo: AvaliacaoDimensao,
    risco: AvaliacaoDimensao,
    lim: Limiares,
    revisor_independente: str | None,
    alcada_formalizada: bool,
    bloqueios: Sequence[str] = (),
) -> ResultadoPortao:
    """Checklist completo + Art. 5 + asseguração. `bloqueios`: fontes declaradas e não
    localizadas de que o portão depende ("dizer que tem não é ter")."""
    chaves = [i.item.chave for i in itens]
    esperadas = [i.chave for i in ITENS[gate]]
    if chaves != esperadas:
        raise ValueError(f"checklist do {gate.value} incompleto ou fora de ordem: {chaves}")

    condicoes = [
        i.item.rotulo for i in itens if i.atendimento is Atendimento.FALTA and i.item.bloqueia
    ]
    ressalvas = [
        i.item.rotulo for i in itens if i.atendimento is Atendimento.FALTA and not i.item.bloqueia
    ]
    condicoes += list(bloqueios)
    for d in (custo, risco):
        if d.farol is Farol.VERMELHO:
            condicoes.append(f"{d.dimensao.value.lower()} 🔴 ({d.evidencia})")
        elif d.farol is Farol.AMARELO:
            ressalvas.append(f"{d.dimensao.value.lower()} 🟡 ({d.evidencia})")
    if not revisor_independente:
        ressalvas.append("[SEM ASSEGURAÇÃO INDEPENDENTE]")

    if condicoes:
        v = Veredito.SEGURAR
    elif ressalvas:
        v = Veredito.COM_RESSALVAS
    else:
        v = Veredito.PROSSEGUIR

    natureza = "recomendação — decide o patrocinador (Art. 2)"
    if not alcada_formalizada:
        natureza += "; [SEM ALÇADA FORMALIZADA]: todo veredito do escritório é recomendação"
    observacoes = []
    if revisor_independente:
        observacoes.append(f"revisor independente: {revisor_independente}")
    return ResultadoPortao(
        gate=gate,
        veredito=v,
        itens=tuple(itens),
        dimensoes=(custo, risco),
        condicoes=tuple(condicoes),
        ressalvas=tuple(ressalvas),
        natureza=natureza,
        declaracao_limiares=lim.declaracao(),
        observacoes=tuple(observacoes),
    )
