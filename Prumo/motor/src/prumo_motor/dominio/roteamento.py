"""Roteamento determinístico.

A IA só classifica o pedido em um conjunto fechado de agentes candidatos e marca se ele traz a
solução embutida. Daqui para frente é regra:

- precedência quando cabe em dois: gates > custos > riscos > demais (`AGENTS.md` §2);
- Art. 7: pedido com solução embutida vai para resolução antes de custos;
- Abertura × Assunção: por evidência, nunca por declaração (`AGENTS.md` §1).
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from enum import Enum

from .ritos import RITOS, Agente, DefinicaoRito

PRECEDENCIA: tuple[Agente, ...] = (Agente.GATES, Agente.CUSTOS, Agente.RISCOS)


@dataclass(frozen=True)
class Escolha:
    agente: Agente
    motivo: str


def escolher_agente(candidatos: Collection[Agente], solucao_embutida: bool = False) -> Escolha:
    if solucao_embutida:
        return Escolha(
            Agente.RESOLUCAO,
            "Art. 7 — pedido com a solução dentro é hipótese a testar: enquadrar antes de estimar",
        )
    unicos = set(candidatos) - {Agente.ORQUESTRADOR}
    if not unicos:
        return Escolha(Agente.ORQUESTRADOR, "nenhum agente identificado — o orquestrador decide")
    if len(unicos) == 1:
        (agente,) = unicos
        return Escolha(agente, "único agente que o pedido aciona")
    for agente in PRECEDENCIA:
        if agente in unicos:
            outros = ", ".join(sorted(a.curto for a in unicos - {agente}))
            return Escolha(
                agente, f"precedência gates > custos > riscos (também cabia em: {outros})"
            )
    return Escolha(
        Agente.ORQUESTRADOR, "cabe em vários agentes sem precedência definida — exige rito"
    )


class InicioProjeto(Enum):
    FUTURO = "futuro"
    PASSADO = "passado"
    DESCONHECIDO = "desconhecido"


class TipoFatoExecucao(Enum):
    ENTREGA_EM_PRODUCAO = "entrega em produção"
    TIME_ALOCADO_COM_CUSTO = "time alocado com custo incorrido"
    ACEITE_EMITIDO = "aceite emitido"
    ADITIVO_ASSINADO = "aditivo assinado"


@dataclass(frozen=True)
class FatoExecucao:
    tipo: TipoFatoExecucao
    fonte: str  # caminho do arquivo LOCALIZADO E LIDO — declaração não é fonte

    def __post_init__(self) -> None:
        if not self.fonte.strip():
            raise ValueError("fato de execução sem fonte não é fato: dizer que tem não é ter")


class Acao(Enum):
    RODAR_RITO = "rodar rito"
    PERGUNTAR = "pergunta bloqueante, com hipótese"
    EXPOR_CONTRADICAO = "expor a contradição, citar as duas fontes e perguntar"


@dataclass(frozen=True)
class DecisaoEntrada:
    acao: Acao
    rito: DefinicaoRito | None
    hipotese: DefinicaoRito | None
    motivo: str


def escolher_rito_de_entrada(
    inicio: InicioProjeto,
    fatos: Collection[FatoExecucao],
    contradicao: str | None = None,
) -> DecisaoEntrada:
    """Projeto sem constituição no escritório: Abertura ou Assunção (`AGENTS.md` §1)."""
    abertura, assuncao = RITOS["Abertura"], RITOS["Assunção"]
    if contradicao:
        return DecisaoEntrada(Acao.EXPOR_CONTRADICAO, None, None, contradicao)
    if inicio is InicioProjeto.FUTURO and fatos:
        return DecisaoEntrada(
            Acao.EXPOR_CONTRADICAO,
            None,
            None,
            "início declarado futuro, mas há fato de execução com fonte",
        )
    if fatos:
        tipos = ", ".join(sorted({f.tipo.value for f in fatos}))
        return DecisaoEntrada(
            Acao.RODAR_RITO, assuncao, None, f"fato de execução verificado: {tipos}"
        )
    if inicio is InicioProjeto.FUTURO:
        return DecisaoEntrada(
            Acao.RODAR_RITO, abertura, None, "início futuro e nenhum fato de execução"
        )
    return DecisaoEntrada(
        Acao.PERGUNTAR,
        None,
        abertura,
        "Este projeto já está em operação — há entrega em produção, time alocado ou contrato em "
        "execução? (hipótese: não)",
    )
