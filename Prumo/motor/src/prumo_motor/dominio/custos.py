"""Classificação de pedido de desenvolvimento ("só mais essa tela").

Fonte: fluxo de decisão em `prumo-custos/SKILL.md` e
`prumo-custos/references/controle-custos-e-desenvolvimento.md` §1–§2. Exemplo de referência:
`comum/exemplos-preenchidos.md` §4.

As alternativas ao "não" (trocar escopo, adiar, aditivo, workaround) são conteúdo — vêm da IA e
das pessoas. O que este módulo decide é a caixa de dinheiro, o farol e a recomendação.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import Enum

from .evm import Maturidade, Medicao, idc_sustentado_abaixo, maturidade_idc
from .limiares import Limiares
from .numero import Farol, Metrica, reais
from .riscos import Risco


class Caixa(Enum):
    """As três caixas de dinheiro não se misturam (Art. 5)."""

    LINHA_DE_BASE = "linha de base"
    CONTINGENCIA = "contingência"
    MUDANCA = "mudança de linha de base"


class Recomendacao(Enum):
    RECOMENDAR = "recomendar; registrar CR quando executar"
    ENCAMINHAR_CCB = "recomendar via mudança: log + custo + risco → CCB"
    MAPEAR_RISCOS = "mapear os riscos novos antes de recomendar"
    SEGURAR = "recomendar segurar"


@dataclass(frozen=True)
class Pedido:
    descricao: str
    estimativa: float  # R$
    base_estimativa: str  # análoga, paramétrica, três pontos, bottom-up — e de quem executa
    na_linha_de_base: bool
    risco_correspondente: str | None = None  # risco identificado que se materializou

    def __post_init__(self) -> None:
        if not self.base_estimativa.strip():
            raise ValueError("estimativa sem base declarada não é número (Art. 6)")


@dataclass(frozen=True)
class ContextoCusto:
    medicao: Medicao
    serie_idc: Sequence[float]
    vp_restante_periodo: float
    comprometido_periodo: float
    limiares: Limiares
    plano_de_recuperacao: str | None = None  # ID do plano aprovado, se houver
    contingencia_disponivel_com_dono: float = 0.0
    riscos_novos: Sequence[Risco] | None = None  # None = ainda não mapeados


@dataclass(frozen=True)
class Classificacao:
    caixa: Caixa
    farol: Farol
    recomendacao: Recomendacao
    custo_total: Metrica
    motivos: tuple[str, ...] = field(default_factory=tuple)


def classificar_pedido(p: Pedido, ctx: ContextoCusto) -> Classificacao:
    motivos: list[str] = []

    if p.na_linha_de_base:
        caixa = Caixa.LINHA_DE_BASE
    elif p.risco_correspondente:
        caixa = Caixa.CONTINGENCIA
        motivos.append(f"paga pela contingência: risco identificado {p.risco_correspondente}")
    else:
        caixa = Caixa.MUDANCA
        motivos.append("fora da linha de base e sem risco identificado correspondente → mudança")

    folga = ctx.vp_restante_periodo - ctx.comprometido_periodo
    cabe_no_vp = folga >= p.estimativa
    motivos.append(
        f"{'cabe' if cabe_no_vp else 'não cabe'} no VP do período "
        f"(folga {reais(folga)} vs. estimativa {reais(p.estimativa)})"
    )

    maturidade = maturidade_idc(ctx.medicao, ctx.limiares)
    idc_bloqueia = (
        maturidade is Maturidade.GATILHO
        and not ctx.plano_de_recuperacao
        and idc_sustentado_abaixo(ctx.serie_idc, ctx.limiares)
    )
    if idc_bloqueia:
        motivos.append(
            "IDC maduro abaixo do limiar de bloqueio, sustentado, sem plano de recuperação"
        )
    elif maturidade is Maturidade.INDICATIVO:
        motivos.append("IDC indicativo (VA abaixo do mínimo) — não bloqueia")

    contingencia_cobre = (
        caixa is Caixa.CONTINGENCIA and ctx.contingencia_disponivel_com_dono >= p.estimativa
    )
    if idc_bloqueia or (not cabe_no_vp and not contingencia_cobre):
        farol = Farol.VERMELHO
    elif not cabe_no_vp:
        farol = Farol.AMARELO
        motivos.append("coberto pela contingência, com dono")
    else:
        farol = Farol.VERDE

    exposicao = sum(r.p * r.impacto for r in ctx.riscos_novos or ())
    custo_total = Metrica(
        "Custo total do pedido",
        p.estimativa + exposicao,
        "estimativa + Σ EMV dos riscos novos",
        "R$",
        (f"base da estimativa: {p.base_estimativa}",),
    )

    if farol is Farol.VERMELHO:
        recomendacao = Recomendacao.SEGURAR
    elif ctx.riscos_novos is None:
        recomendacao = Recomendacao.MAPEAR_RISCOS
    elif caixa is Caixa.MUDANCA:
        recomendacao = Recomendacao.ENCAMINHAR_CCB
    else:
        recomendacao = Recomendacao.RECOMENDAR

    return Classificacao(caixa, farol, recomendacao, custo_total, tuple(motivos))
