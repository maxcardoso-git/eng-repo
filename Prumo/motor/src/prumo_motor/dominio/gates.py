"""Faróis por dimensão e veredito de gate.

Fonte: `prumo-gates/SKILL.md` ("Como conduzir um gate"),
`prumo-gates/references/gates-de-validacao.md`
(limiares do G3) e `CONSTITUICAO.md` Art. 2 e Art. 5. Exemplo de referência:
`comum/exemplos-preenchidos.md` §3.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import Enum

from .evm import Maturidade, Medicao, idc, idc_sustentado_abaixo, maturidade_idc
from .limiares import Limiares
from .numero import Farol, Lacuna
from .riscos import Risco


class Dimensao(Enum):
    ESCOPO = "Escopo / entrega"
    PRAZO = "Prazo"
    CUSTO = "Custo"
    RISCO = "Risco"
    QUALIDADE = "Qualidade / aceite"
    MUDANCAS = "Mudanças em aberto"
    ASSEGURACAO = "Asseguração independente"


DIMENSOES_QUE_BLOQUEIAM = frozenset({Dimensao.CUSTO, Dimensao.RISCO})  # Art. 5


class Veredito(Enum):
    PROSSEGUIR = "Recomendo prosseguir"
    COM_RESSALVAS = "Prosseguir com ressalvas"
    SEGURAR = "Recomendo segurar"


@dataclass(frozen=True)
class AvaliacaoDimensao:
    dimensao: Dimensao
    farol: Farol
    evidencia: str  # arquivo, ata ou métrica — "ok verbal" não passa

    def __post_init__(self) -> None:
        if not self.evidencia.strip():
            raise ValueError(f"{self.dimensao.value}: farol sem evidência não entra no gate")


@dataclass(frozen=True)
class ResultadoGate:
    veredito: Veredito
    avaliacoes: tuple[AvaliacaoDimensao, ...]
    natureza: str  # decisão do escritório (com fonte da alçada) ou recomendação
    declaracao_limiares: str
    pendencias: tuple[str, ...] = field(default_factory=tuple)


def _br(v: float, casas: int) -> str:
    """Índice como se escreve no método: 0,861."""
    return f"{v:.{casas}f}".replace(".", ",")


def farol_custo_g3(m: Medicao, serie_idc: Sequence[float], lim: Limiares) -> AvaliacaoDimensao:
    atual = idc(m).valor
    maturidade = maturidade_idc(m, lim)
    va_pct = m.va / m.ont
    if maturidade is Maturidade.GATILHO and idc_sustentado_abaixo(serie_idc, lim):
        farol = Farol.VERMELHO
    elif atual < lim.idc_atencao.valor:
        farol = Farol.AMARELO
    else:
        farol = Farol.VERDE
    n = int(lim.periodos_sustentado.valor)
    evidencia = (
        f"IDC {_br(atual, 3)} (VA/CR); VA acumulado {va_pct:.0%} → {maturidade.value}; "
        f"últimos {n} períodos: {' · '.join(_br(v, 3) for v in serie_idc[-n:])}"
    )
    return AvaliacaoDimensao(Dimensao.CUSTO, farol, evidencia)


def farol_risco_g3(
    riscos: Sequence[Risco],
    lim: Limiares,
    consumo_contingencia: float | None,
    avanco_va: float,
    contingencia_esgotada_sem_replanejamento: bool = False,
) -> AvaliacaoDimensao:
    """`consumo_contingencia` em fração; None = sem saldo de reserva com fonte."""
    altos = [r for r in riscos if r.alto(lim)]
    sem_resposta = [r for r in altos if not r.com_resposta and not r.decisao_ccb]
    sem_dono = [r for r in altos if not r.dono]
    folga_pp = None if consumo_contingencia is None else consumo_contingencia - avanco_va

    if (
        len(sem_resposta) >= lim.riscos_altos_bloqueio.valor
        or contingencia_esgotada_sem_replanejamento
    ):
        farol = Farol.VERMELHO
    elif (
        sem_resposta
        or sem_dono
        or consumo_contingencia is None
        or folga_pp >= lim.reserva_vs_avanco_pp.valor
    ):
        farol = Farol.AMARELO
    else:
        farol = Farol.VERDE

    partes = [
        f"{len(altos)} risco(s) alto(s); "
        f"sem resposta: {', '.join(r.id for r in sem_resposta) or '—'}"
    ]
    if folga_pp is None:
        partes.append("sem saldo de reserva rastreável")
    else:
        partes.append(
            f"reserva consumida {consumo_contingencia:.0%} vs. VA {avanco_va:.0%} "
            f"({folga_pp:+.0%} p.p.)"
        )
    return AvaliacaoDimensao(Dimensao.RISCO, farol, "; ".join(partes))


def farol_prazo_g3(
    idp_valor: float, lim: Limiares, afeta_caminho_critico: bool, trecho_final: bool
) -> AvaliacaoDimensao:
    if trecho_final:
        return AvaliacaoDimensao(
            Dimensao.PRAZO,
            Farol.AMARELO,
            f"IDP {_br(idp_valor, 2)} no trecho final converge a 1,0 — "
            "medir por marcos e caminho crítico",
        )
    if idp_valor < lim.idp_bloqueio.valor and afeta_caminho_critico:
        farol = Farol.VERMELHO
    elif idp_valor < lim.idp_atencao.valor:
        farol = Farol.AMARELO
    else:
        farol = Farol.VERDE
    onde = "no caminho crítico" if afeta_caminho_critico else "fora do caminho crítico"
    return AvaliacaoDimensao(Dimensao.PRAZO, farol, f"IDP {_br(idp_valor, 2)}, {onde}")


def veredito(
    avaliacoes: Sequence[AvaliacaoDimensao],
    lim: Limiares,
    ressalvas: Sequence[Lacuna] = (),
    fonte_alcada: str | None = None,
    papel_que_decide: str = "patrocinador / CCB",
) -> ResultadoGate:
    """Art. 5: custo ou risco 🔴 bloqueiam a recomendação. Art. 2: sem alçada, é recomendação."""
    vermelhas = [a for a in avaliacoes if a.farol is Farol.VERMELHO]
    nao_verdes = [a for a in avaliacoes if a.farol is not Farol.VERDE]
    pendencias: list[str] = []

    if any(a.dimensao in DIMENSOES_QUE_BLOQUEIAM for a in vermelhas):
        v = Veredito.SEGURAR
    elif nao_verdes:
        v = Veredito.COM_RESSALVAS
        if len(ressalvas) < len(nao_verdes):
            pendencias.append(
                f"{len(nao_verdes)} dimensão(ões) fora do verde e {len(ressalvas)} ressalva(s) "
                "com dono e prazo — 'com ressalvas' exige plano datado para cada uma"
            )
    else:
        v = Veredito.PROSSEGUIR

    if not any(a.dimensao is Dimensao.ASSEGURACAO for a in avaliacoes):
        pendencias.append("[SEM ASSEGURAÇÃO INDEPENDENTE] — ressalva, não detalhe")

    natureza = (
        f"decisão do escritório, conforme {fonte_alcada}"
        if fonte_alcada
        else f"recomendação — decide {papel_que_decide} (Art. 2: alçada não formalizada)"
    )
    return ResultadoGate(v, tuple(avaliacoes), natureza, lim.declaracao(), tuple(pendencias))
