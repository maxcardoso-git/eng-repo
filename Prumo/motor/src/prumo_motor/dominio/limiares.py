"""Limiares default e calibração.

Fonte: `comum/glossario-e-convencoes.md` §5 e a tabela de limiares do G3 em
`prumo-gates/references/gates-de-validacao.md`. Todo limiar sabe se é default do framework ou
calibrado no projeto — o veredito precisa dizer qual (Art. 6).
"""

from __future__ import annotations

from dataclasses import dataclass, fields, replace
from enum import Enum


class Origem(Enum):
    DEFAULT = "default do framework"
    CALIBRADO = "calibrado"


@dataclass(frozen=True)
class Limiar:
    valor: float
    origem: Origem = Origem.DEFAULT
    fonte: str | None = None  # ex.: "ata DEC-03 do G1"

    def __post_init__(self) -> None:
        if self.origem is Origem.CALIBRADO and not self.fonte:
            raise ValueError("limiar calibrado precisa citar a fonte da calibração (Art. 1)")


@dataclass(frozen=True)
class Limiares:
    tolerancia_custo: Limiar = Limiar(0.10)  # T, fração do ONT (±10%)
    idc_atencao: Limiar = Limiar(0.95)
    idc_bloqueio: Limiar = Limiar(0.90)
    idp_atencao: Limiar = Limiar(0.95)
    idp_bloqueio: Limiar = Limiar(0.90)
    periodos_sustentado: Limiar = Limiar(3)
    va_minimo_idc: Limiar = Limiar(0.15)  # "15–20%"; o G3 usa 15%
    score_risco_alto: Limiar = Limiar(12)
    impacto_custo_alto: Limiar = Limiar(4)
    nivel_confianca_reserva: Limiar = Limiar(0.80)  # P80
    riscos_altos_bloqueio: Limiar = Limiar(2)
    reserva_vs_avanco_pp: Limiar = Limiar(0.15)  # consumo de reserva − avanço de VA

    def calibrar(self, fonte: str, **valores: float) -> Limiares:
        nomes = {f.name for f in fields(self)}
        desconhecidos = set(valores) - nomes
        if desconhecidos:
            raise KeyError(f"limiar desconhecido: {sorted(desconhecidos)}")
        novos = {k: Limiar(v, Origem.CALIBRADO, fonte) for k, v in valores.items()}
        return replace(self, **novos)

    def calibrados(self) -> list[str]:
        return [f.name for f in fields(self) if getattr(self, f.name).origem is Origem.CALIBRADO]

    def declaracao(self) -> str:
        """Texto do rodapé de conformidade: `Limiares: calibrados | defaults`."""
        cal = self.calibrados()
        if not cal:
            return "Limiares: defaults do framework"
        if len(cal) == len(fields(self)):
            return "Limiares: calibrados"
        return f"Limiares: parcialmente calibrados ({', '.join(cal)}); demais defaults do framework"


def limiares_de(calibracao: dict | None) -> Limiares:
    """Os limiares com uma calibração aplicada (`{"valores": {...}, "fonte": ...}`); sem ela, os
    defaults — que o veredito declara como defaults."""
    if not calibracao or not calibracao.get("valores"):
        return Limiares()
    return Limiares().calibrar(f"calibração do G1 ({calibracao['fonte']})", **calibracao["valores"])
