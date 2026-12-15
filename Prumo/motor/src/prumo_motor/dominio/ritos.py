"""Agentes e ritos como dado.

Fonte: `AGENTS.md` §2–§3 e `prumo-orquestrador/references/ritos.md`. O teste de conformidade lê a
tabela de ritos do `AGENTS.md` e falha se esta definição divergir dela.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Agente(Enum):
    ORQUESTRADOR = "prumo-orquestrador"
    CURADOR = "prumo-curador"
    INICIACAO = "prumo-iniciacao"
    QUALIFICACAO = "prumo-qualificacao"
    PLANEJAMENTO = "prumo-planejamento"
    CUSTOS = "prumo-custos"
    RISCOS = "prumo-riscos"
    CONTROLE = "prumo-controle"
    GATES = "prumo-gates"
    RESOLUCAO = "prumo-resolucao"

    @property
    def curto(self) -> str:
        return self.value.removeprefix("prumo-")


class Gate(Enum):
    GA = "GA"
    G0 = "G0"
    G1 = "G1"
    G1Q = "G1Q"
    G2 = "G2"
    G3 = "G3"
    G4 = "G4"


@dataclass(frozen=True)
class DefinicaoRito:
    nome: str
    sequencia: tuple[Agente, ...]
    fecha_em: Gate | str  # gate, ou o portão humano quando não há gate próprio
    etapa_condicional_inicial: Agente | None = None


_A = Agente
RITOS: dict[str, DefinicaoRito] = {
    r.nome: r
    for r in (
        DefinicaoRito(
            "Abertura", (_A.CURADOR, _A.INICIACAO, _A.RISCOS, _A.CUSTOS, _A.GATES), Gate.G0
        ),
        DefinicaoRito(
            "Assunção", (_A.CURADOR, _A.INICIACAO, _A.RISCOS, _A.CUSTOS, _A.GATES), Gate.GA
        ),
        DefinicaoRito(
            "Qualificação",
            (_A.QUALIFICACAO, _A.PLANEJAMENTO, _A.CUSTOS, _A.RISCOS, _A.GATES),
            Gate.G1Q,
        ),
        DefinicaoRito(
            "Pedido fora da base",
            (_A.CUSTOS, _A.RISCOS, _A.GATES),
            "decisão CCB",
            # se o pedido vier com a solução embutida (Art. 7)
            etapa_condicional_inicial=_A.RESOLUCAO,
        ),
        DefinicaoRito(
            "Ciclo de controle",
            (_A.CONTROLE, _A.CUSTOS, _A.RISCOS, _A.CURADOR, _A.GATES),
            Gate.G3,
        ),
        DefinicaoRito(
            "Incidente", (_A.RESOLUCAO, _A.RISCOS, _A.CUSTOS, _A.CONTROLE), "encaminhamentos"
        ),
        DefinicaoRito("Encerramento", (_A.GATES, _A.CUSTOS, _A.CURADOR), Gate.G4),
    )
}


def validar_definicoes() -> list[str]:
    """Invariantes: rito que fecha em gate inclui o agente de gates; um agente por etapa.

    Não exige que gates seja a última etapa: o Encerramento começa por ele (ver
    `motor/ARQUITETURA.md` §6, achado 5).
    """
    problemas = []
    for r in RITOS.values():
        if isinstance(r.fecha_em, Gate) and Agente.GATES not in r.sequencia:
            problemas.append(f"{r.nome}: fecha em {r.fecha_em.value} sem passar por gates")
        if len(set(r.sequencia)) != len(r.sequencia):
            problemas.append(f"{r.nome}: agente repetido na sequência")
    return problemas
