"""Riscos: escalas, EMV e reserva por nível de confiança.

Fonte: `prumo-riscos/references/mapeamento-de-riscos.md` §5 (conversão de probabilidade, impacto
derivado de `T`) e §6 (EMV, reserva P80/P90).
Exemplo de referência: `comum/exemplos-preenchidos.md` §2.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from .limiares import Limiares
from .numero import Metrica, milhar

# §5.1 — nota ordinal → valor de cálculo. Histórico com fonte sempre vence a tabela.
PROBABILIDADE_POR_NOTA: dict[int, float] = {1: 0.05, 2: 0.20, 3: 0.40, 4: 0.65, 5: 0.90}

# §5.2 — nota de impacto de custo → valor de cálculo como fração de T.
IMPACTO_FRACAO_DE_T: dict[int, float] = {1: 0.05, 2: 0.18, 3: 0.38, 4: 0.75, 5: 1.50}

# Quantis da normal usados em §6.3.
Z_POR_NIVEL: dict[float, float] = {0.50: 0.0, 0.80: 0.84, 0.90: 1.28}


def probabilidade(
    nota: int, historico: float | None = None, fonte_historico: str | None = None
) -> Metrica:
    if historico is not None:
        if not fonte_historico:
            raise ValueError("probabilidade por histórico exige a fonte do histórico (Art. 1)")
        if not 0 <= historico <= 1:
            raise ValueError("probabilidade fora de [0, 1]")
        return Metrica("P", historico, "frequência histórica observada", notas=(fonte_historico,))
    if nota not in PROBABILIDADE_POR_NOTA:
        raise ValueError("nota de probabilidade vai de 1 a 5")
    return Metrica("P", PROBABILIDADE_POR_NOTA[nota], f"tabela de conversão §5.1, nota {nota}")


def impacto_custo(
    nota: int,
    t_reais: float,
    estimativa_direta: float | None = None,
    fonte_estimativa: str | None = None,
) -> Metrica:
    """Impacto em R$. A estimativa direta com fonte substitui a tabela (que é piso, não teto)."""
    if estimativa_direta is not None:
        if not fonte_estimativa:
            raise ValueError("estimativa direta de impacto exige fonte (Art. 1)")
        return Metrica("I", estimativa_direta, "estimativa direta", "R$", (fonte_estimativa,))
    if nota not in IMPACTO_FRACAO_DE_T:
        raise ValueError("nota de impacto vai de 1 a 5")
    fracao = IMPACTO_FRACAO_DE_T[nota]
    return Metrica("I", fracao * t_reais, f"{fracao:.0%} de T (§5.2, nota {nota})", "R$")


@dataclass(frozen=True)
class Risco:
    id: str
    p: float  # decimal, já convertido (§5.1)
    impacto: float  # R$ (§5.2)
    nota_p: int
    nota_i: int
    dono: str | None = None
    com_resposta: bool = False
    decisao_ccb: str | None = None  # ID da decisão que aceitou o risco sem resposta

    def emv(self) -> Metrica:
        return Metrica(f"EMV {self.id}", self.p * self.impacto, "P × I", "R$")

    def score(self) -> int:
        return self.nota_p * self.nota_i

    def alto(self, lim: Limiares) -> bool:
        return (
            self.score() >= lim.score_risco_alto.valor
            or self.nota_i >= lim.impacto_custo_alto.valor
        )


def reserva(riscos: Sequence[Risco], nivel: float) -> Metrica:
    """Reserva por nível de confiança (§6.3). Σ EMV é o P50, não a reserva."""
    if nivel not in Z_POR_NIVEL:
        raise ValueError(f"nível de confiança sem quantil tabelado: {nivel}")
    media = sum(r.p * r.impacto for r in riscos)
    sigma = math.sqrt(sum(r.p * (1 - r.p) * r.impacto**2 for r in riscos))
    z = Z_POR_NIVEL[nivel]
    rotulo = f"P{round(nivel * 100)}"
    return Metrica(
        f"Reserva {rotulo}",
        media + z * sigma,
        f"Σ(P·I) + {z} × raiz(Σ[P·(1−P)·I²])",
        "R$",
        (
            f"média (P50) = {milhar(media)}; σ = {milhar(sigma)}",
            f"premissa: os {len(riscos)} riscos são independentes — "
            "correlacionados se agrupam antes",
        ),
    )
