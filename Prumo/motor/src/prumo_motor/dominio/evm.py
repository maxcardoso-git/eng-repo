"""Valor agregado (EVM).

Fonte: `prumo-custos/references/controle-custos-e-desenvolvimento.md` §4 (fórmulas, maturidade, as
quatro fórmulas de ENT, as duas de IDPT) e o glossário (`comum/glossario-e-convencoes.md` §2).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from enum import Enum
from itertools import pairwise

from .limiares import Limiares
from .numero import Metrica


@dataclass(frozen=True)
class Medicao:
    """Medição acumulada até o fim do período. Valores em R$."""

    vp: float
    va: float
    cr: float
    ont: float

    def __post_init__(self) -> None:
        if min(self.vp, self.va, self.cr) < 0:
            raise ValueError("VP, VA e CR não podem ser negativos")
        if self.ont <= 0:
            raise ValueError("ONT precisa ser positivo; sem ONT rastreável não há EVM (§4.4/§4.5)")


def vc(m: Medicao) -> Metrica:
    return Metrica("VC", m.va - m.cr, "VA − CR", "R$")


def vpr(m: Medicao) -> Metrica:
    return Metrica("VPR", m.va - m.vp, "VA − VP", "R$")


def idc(m: Medicao) -> Metrica:
    if m.cr == 0:
        raise ValueError("IDC indefinido com CR = 0")
    return Metrica("IDC", m.va / m.cr, "VA / CR")


def idp(m: Medicao) -> Metrica:
    if m.vp == 0:
        raise ValueError("IDP indefinido com VP = 0")
    return Metrica("IDP", m.va / m.vp, "VA / VP")


def va_acumulado(m: Medicao) -> Metrica:
    return Metrica("VA acumulado", m.va / m.ont, "VA / ONT", "fração do ONT")


class Maturidade(Enum):
    INDICATIVO = "indicativo"  # VA abaixo do mínimo: reporta, mas não bloqueia (§4.1)
    GATILHO = "gatilho válido"


def maturidade_idc(m: Medicao, lim: Limiares) -> Maturidade:
    return Maturidade.GATILHO if m.va / m.ont >= lim.va_minimo_idc.valor else Maturidade.INDICATIVO


def periodos_consecutivos_abaixo(serie: Sequence[float], limite: float) -> int:
    """Quantos períodos, contando do mais recente para trás, ficaram abaixo do limite."""
    n = 0
    for valor in reversed(serie):
        if valor >= limite:
            break
        n += 1
    return n


def idc_sustentado_abaixo(serie_idc: Sequence[float], lim: Limiares) -> bool:
    """IDC < bloqueio por ≥ N períodos consecutivos ("sustentado", default 3)."""
    n = int(lim.periodos_sustentado.valor)
    return periodos_consecutivos_abaixo(serie_idc, lim.idc_bloqueio.valor) >= n


class FormulaENT(Enum):
    """As quatro fórmulas de ENT (§4.2). Nunca apresente ENT sem dizer qual e por quê."""

    DESEMPENHO_ATUAL = "ONT / IDC"
    DESVIO_PONTUAL = "CR + (ONT − VA)"
    BOTTOM_UP = "CR + EPT bottom-up"
    CUSTO_E_PRAZO = "CR + (ONT − VA) / (IDC × IDP)"


def ent(
    m: Medicao,
    formula: FormulaENT,
    justificativa: str,
    ept_bottom_up: float | None = None,
) -> Metrica:
    if not justificativa.strip():
        raise ValueError("ENT exige a justificativa da fórmula escolhida (§4.2, Art. 6)")
    if formula is FormulaENT.DESEMPENHO_ATUAL:
        valor = m.ont / idc(m).valor
    elif formula is FormulaENT.DESVIO_PONTUAL:
        valor = m.cr + (m.ont - m.va)
    elif formula is FormulaENT.BOTTOM_UP:
        if ept_bottom_up is None:
            raise ValueError("ENT bottom-up exige a EPT estimada por quem executa")
        valor = m.cr + ept_bottom_up
    else:
        valor = m.cr + (m.ont - m.va) / (idc(m).valor * idp(m).valor)
    return Metrica(
        "ENT", valor, formula.value, "R$", (f"fórmula escolhida porque {justificativa}",)
    )


def ept(m: Medicao, ent_: Metrica) -> Metrica:
    return Metrica("EPT", ent_.valor - m.cr, "ENT − CR", "R$")


def vnt(m: Medicao, ent_: Metrica) -> Metrica:
    return Metrica("VNT", m.ont - ent_.valor, "ONT − ENT", "R$")


def idpt_ont(m: Medicao) -> Metrica:
    """Eficiência necessária para terminar no orçamento original (§4.3)."""
    if m.ont <= m.cr:
        raise ValueError(
            "IDPT(ONT) indefinido: o CR já atingiu o ONT — voltar ao orçado é impossível"
        )
    return Metrica("IDPT(ONT)", (m.ont - m.va) / (m.ont - m.cr), "(ONT − VA) / (ONT − CR)")


def idpt_ent(m: Medicao, ent_: Metrica) -> Metrica:
    """Eficiência necessária para terminar na previsão atual (§4.3)."""
    if ent_.valor <= m.cr:
        raise ValueError("IDPT(ENT) indefinido: ENT não é maior que o CR")
    return Metrica("IDPT(ENT)", (m.ont - m.va) / (ent_.valor - m.cr), "(ONT − VA) / (ENT − CR)")


@dataclass(frozen=True)
class PrazoAgregado:
    """Earned Schedule (§5): o instante em que o VP planejado valia o VA de hoje."""

    es_dias: float  # ES: dias do início até o instante em que VP = VA atual
    at_dias: float  # AT: dias decorridos do início até a data de corte
    idp_t: Metrica  # IDP(t) = ES / AT
    vpr_t_dias: float  # VPr(t) = ES − AT, em dias (negativo = atraso)
    limitado: bool  # VA passou do último VP conhecido: ES não se extrapola, fica em AT


def earned_schedule(
    inicio: date, pontos: Sequence[tuple[date, float]], corte: date, va: float
) -> PrazoAgregado | None:
    """`pontos`: (data de corte, VP acumulado) até `corte`, em ordem; o VP no início é zero.

    ES é interpolado na curva de VP planejado; sem tempo decorrido ou sem curva, None. Quem usa
    declara que usa (controle-custos-e-desenvolvimento.md §5): o nome da métrica diz.
    """
    curva = [(inicio, 0.0), *((d, vp) for d, vp in pontos if inicio < d <= corte)]
    at = (corte - inicio).days
    if at <= 0 or len(curva) < 2:
        return None
    es: float | None = None
    for (d0, vp0), (d1, vp1) in pairwise(curva):
        if vp0 <= va <= vp1 and vp1 > vp0:
            es = (d0 - inicio).days + (va - vp0) / (vp1 - vp0) * (d1 - d0).days
            break
    limitado = es is None and va > curva[-1][1]
    if es is None:
        es = float(at) if limitado else 0.0
    return PrazoAgregado(
        es_dias=es,
        at_dias=float(at),
        idp_t=Metrica("IDP(t)", es / at, "ES / AT (Earned Schedule)"),
        vpr_t_dias=es - at,
        limitado=limitado,
    )
