"""Adaptador de IA — a única porta por onde o motor fala com um modelo.

O princípio do motor: o fluxo é código, a IA só entra dentro dos nós. Daí as três regras desta
camada:

1. **Saída estruturada sempre.** Cada tarefa declara um esquema pydantic; resposta fora dele não
   passa. A IA nunca devolve texto livre que o código precise interpretar.
2. **Validação com uma segunda chance.** Além do esquema, a tarefa pode trazer um validador de
   regra (ex.: "no máximo 5 perguntas bloqueantes"). Reprovou: o modelo recebe os problemas e
   responde de novo, uma vez. Reprovou de novo: `FalhaIA` — o rito para, nada é inventado.
3. **Toda chamada é registrada como entrada externa** (Art. 1): nó, modelo, hash do que foi
   enviado, saída, tokens — e o motivo de cada tentativa recusada. O artefato publicado diz o que
   veio da IA.

Quem quiser acompanhar (o demo no terminal, a API na F4) passa um `observador`: ele recebe um
`Evento` no começo e no fim de cada tentativa.

Quem chama o modelo de fato é um `Motor` (Claude ou Gemini em produção, gravado em teste).
"""

from __future__ import annotations

import hashlib
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from typing import Any, Literal, Protocol

from pydantic import BaseModel


@dataclass(frozen=True)
class Tarefa[T: BaseModel]:
    """O que um nó pede à IA.

    `contexto` é estável entre chamadas do mesmo agente (constituição + protocolo do agente) e vai
    para o cache do provedor; `pedido` é o que muda a cada chamada. `normalizar` põe a resposta na
    forma canônica antes da validação, sem mudar o que ela diz (ex.: fonte citada pelo ref do
    catálogo vira o nome da fonte).
    """

    no: str
    contexto: str
    pedido: str
    esquema: type[T]
    validar: Callable[[T], list[str]] | None = None
    normalizar: Callable[[T], T] | None = None


@dataclass(frozen=True)
class Uso:
    tokens_entrada: int | None = None
    tokens_saida: int | None = None
    tokens_cache_lidos: int | None = None
    tokens_cache_gravados: int | None = None


@dataclass(frozen=True)
class Resposta[T: BaseModel]:
    saida: T
    request_id: str | None = None
    uso: Uso = field(default_factory=Uso)


class SaidaInvalida(Exception):
    """O motor recebeu resposta que não cabe no esquema."""


class IAIndisponivel(RuntimeError):
    """A IA não está configurada neste servidor (falta a chave do provedor no ambiente)."""


class FalhaIA(RuntimeError):
    """A IA não entregou o que a tarefa exige. O rito para aqui; nada é preenchido no lugar."""

    def __init__(self, no: str, problemas: list[str]) -> None:
        self.no = no
        self.problemas = problemas
        super().__init__(f"{no}: " + "; ".join(problemas))


class Motor(Protocol):
    modelo: str

    def chamar[T: BaseModel](
        self, no: str, contexto: str, pedido: str, esquema: type[T]
    ) -> Resposta[T]:
        """Uma chamada ao modelo. Levanta `SaidaInvalida` se a resposta não cabe no esquema e
        `FalhaIA` se o modelo recusou ou não terminou."""
        ...


@dataclass(frozen=True)
class Chamada:
    """Registro de uma chamada — entra no estado do rito e na proveniência do artefato."""

    no: str
    modelo: str
    contexto_sha256: str
    pedido_sha256: str
    saida: dict[str, Any]
    tentativas: int
    request_id: str | None
    uso: Uso
    recusas: list[list[str]] = field(default_factory=list)  # problemas de cada tentativa recusada

    def como_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Evento:
    """Uma tentativa de chamada, para quem acompanha. `fase`: "inicio"; e, no fim, "aceita",
    "recusada" (pela validação: `problemas` diz por quê) ou "erro" (o motor levantou exceção)."""

    no: str
    tentativa: int
    fase: Literal["inicio", "aceita", "recusada", "erro"]
    segundos: float = 0.0
    problemas: tuple[str, ...] = ()


Observador = Callable[[Evento], None]


def _sha(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _somar(usos: list[Uso]) -> Uso:
    """Uso de todas as tentativas que tiveram resposta: a recusada também foi paga."""

    def soma(campo: str) -> int | None:
        valores = [v for u in usos if (v := getattr(u, campo)) is not None]
        return sum(valores) if valores else None

    return Uso(
        tokens_entrada=soma("tokens_entrada"),
        tokens_saida=soma("tokens_saida"),
        tokens_cache_lidos=soma("tokens_cache_lidos"),
        tokens_cache_gravados=soma("tokens_cache_gravados"),
    )


class IA:
    """Executa tarefas sobre um motor, com validação, segunda chance e registro."""

    def __init__(
        self, motor: Motor, tentativas: int = 2, observador: Observador | None = None
    ) -> None:
        self.motor = motor
        self.tentativas = tentativas
        self.observador = observador

    def _avisar(self, evento: Evento) -> None:
        if self.observador is not None:
            self.observador(evento)

    @property
    def modelo(self) -> str:
        return self.motor.modelo

    def estruturar[T: BaseModel](self, tarefa: Tarefa[T]) -> tuple[T, Chamada]:
        pedido = tarefa.pedido
        problemas: list[str] = []
        recusas: list[list[str]] = []
        usos: list[Uso] = []
        for tentativa in range(1, self.tentativas + 1):
            self._avisar(Evento(tarefa.no, tentativa, "inicio"))
            inicio = time.monotonic()
            try:
                r = self.motor.chamar(tarefa.no, tarefa.contexto, pedido, tarefa.esquema)
            except SaidaInvalida as e:
                problemas = [f"resposta fora do esquema: {e}"]
            except Exception as erro:
                self._avisar(
                    Evento(
                        tarefa.no,
                        tentativa,
                        "erro",
                        time.monotonic() - inicio,
                        (f"{type(erro).__name__}: {erro}",),
                    )
                )
                raise
            else:
                usos.append(r.uso)
                saida = tarefa.normalizar(r.saida) if tarefa.normalizar else r.saida
                problemas = tarefa.validar(saida) if tarefa.validar else []
                if not problemas:
                    self._avisar(Evento(tarefa.no, tentativa, "aceita", time.monotonic() - inicio))
                    return saida, Chamada(
                        no=tarefa.no,
                        modelo=self.motor.modelo,
                        contexto_sha256=_sha(tarefa.contexto),
                        pedido_sha256=_sha(tarefa.pedido),
                        saida=saida.model_dump(mode="json"),
                        tentativas=tentativa,
                        request_id=r.request_id,
                        uso=_somar(usos),
                        recusas=recusas,
                    )
            recusas.append(problemas)
            self._avisar(
                Evento(
                    tarefa.no, tentativa, "recusada", time.monotonic() - inicio, tuple(problemas)
                )
            )
            pedido = (
                f"{tarefa.pedido}\n\n## A resposta anterior foi recusada pela validação\n\n"
                + "\n".join(f"- {p}" for p in problemas)
                + "\n\nCorrija esses pontos e responda de novo, no mesmo formato."
            )
        raise FalhaIA(tarefa.no, problemas)
