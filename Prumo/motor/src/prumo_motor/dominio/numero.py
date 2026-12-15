"""Art. 6 como tipo de dado: número sem método declarado não é número.

Toda função de cálculo do domínio devolve uma `Metrica`, que carrega a fórmula que a produziu e as
notas de maturidade ou de escopo. Não existe caminho para um valor chegar ao relatório sem ela.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Farol(Enum):
    """Status por dimensão em gate, e suficiência de dado (contrato de resposta)."""

    VERDE = "🟢"
    AMARELO = "🟡"
    VERMELHO = "🔴"


class StatusEtapa(Enum):
    """Status de etapa de rito (`prumo-orquestrador/references/handoff.md`)."""

    CONCLUIDA = "✅"
    RESSALVA = "⚠️"
    BLOQUEIA_RECOMENDACAO = "🔴"  # segue até o gate; a recomendação já nasce bloqueada (Art. 5)
    INSUMO_AUSENTE = "❌"  # para; entrega a moldura com a lacuna nomeada (Art. 9)


@dataclass(frozen=True)
class Metrica:
    nome: str
    valor: float
    formula: str
    unidade: str = ""
    notas: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.formula.strip():
            raise ValueError(f"{self.nome}: métrica sem fórmula declarada (Art. 6)")

    def com_nota(self, nota: str) -> Metrica:
        return Metrica(self.nome, self.valor, self.formula, self.unidade, (*self.notas, nota))

    def __str__(self) -> str:
        notas = f" — {'; '.join(self.notas)}" if self.notas else ""
        return f"{self.nome} = {self.valor:,.4g} {self.unidade} [{self.formula}]{notas}".strip()


def reais(valor: float) -> str:
    """R$ no formato do Brasil: `R$ 56.400`."""
    return "R$ " + f"{valor:,.0f}".replace(",", ".")


def milhar(valor: float) -> str:
    return f"{valor:,.0f}".replace(",", ".")


@dataclass(frozen=True)
class Lacuna:
    """Falta de dado é achado com dono e prazo, nunca lacuna preenchida por estimativa (Art. 9)."""

    descricao: str
    dono: str
    prazo: str

    def __post_init__(self) -> None:
        if not (self.descricao.strip() and self.dono.strip() and self.prazo.strip()):
            raise ValueError("lacuna precisa de descrição, dono e prazo (Art. 9)")

    def marcacao(self) -> str:
        return f"[A VALIDAR — {self.dono} — {self.prazo}] {self.descricao}"
