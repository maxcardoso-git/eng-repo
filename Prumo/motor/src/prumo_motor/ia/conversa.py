"""Conversa com ferramentas, em streaming — o adaptador do assistente.

O assistente não roda rito: responde sobre os projetos com o que as ferramentas (só leitura)
trazem do registro e da biblioteca. Uma volta do modelo é um `Turno`: o texto sai aos pedaços (o
gerador rende cada trecho) e, no fim, vêm os blocos da resposta (texto, pensamento, chamadas de
ferramenta), que voltam inteiros na volta seguinte, e o motivo da parada.

`ConversaClaude` é o de produção (SDK oficial, `messages.stream`); `ConversaGravada`, o de teste.
Credencial e modelo como no `MotorClaude`: `ANTHROPIC_API_KEY` e `PRUMO_MODELO` no ambiente.
"""

from __future__ import annotations

import os
import re
from collections.abc import Generator, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from prumo_motor.ia.adaptador import IAIndisponivel
from prumo_motor.ia.claude import MODELO_PADRAO

Ferramentas = list[dict[str, Any]]


@dataclass
class Turno:
    blocos: list[dict[str, Any]]
    parada: str
    uso: dict[str, int | None] = field(default_factory=dict)

    def chamadas(self) -> list[dict[str, Any]]:
        return [b for b in self.blocos if b.get("type") == "tool_use"]


class ModeloDeConversa(Protocol):
    modelo: str

    def turno(
        self,
        sistema: list[dict[str, Any]],
        mensagens: list[dict[str, Any]],
        ferramentas: list[dict],
    ) -> Generator[str, None, Turno]: ...


class ConversaClaude:
    """Uma volta por chamada, em streaming. Pensamento adaptativo com esforço médio: o assistente
    consulta e resume — rápido importa mais que fundo. Ferramentas e instrução estável vão no
    cache do provedor; o cache automático pega também a conversa que cresce dentro da volta."""

    def __init__(
        self,
        cliente: Any | None = None,
        modelo: str | None = None,
        max_tokens: int = 16_000,
        esforco: str = "medium",
    ) -> None:
        import anthropic

        self.modelo = modelo or os.environ.get("PRUMO_MODELO") or MODELO_PADRAO
        self.max_tokens = max_tokens
        self.esforco = esforco
        self._cliente = cliente if cliente is not None else anthropic.Anthropic()

    def turno(
        self,
        sistema: list[dict[str, Any]],
        mensagens: list[dict[str, Any]],
        ferramentas: list[dict],
    ) -> Generator[str, None, Turno]:
        with self._cliente.messages.stream(
            model=self.modelo,
            max_tokens=self.max_tokens,
            thinking={"type": "adaptive"},
            output_config={"effort": self.esforco},
            cache_control={"type": "ephemeral"},
            system=sistema,
            tools=ferramentas,
            messages=mensagens,
        ) as fluxo:
            for evento in fluxo:
                if evento.type == "content_block_delta" and evento.delta.type == "text_delta":
                    yield evento.delta.text
            final = fluxo.get_final_message()
        u = final.usage
        return Turno(
            blocos=[b.model_dump(mode="json", exclude_none=True) for b in final.content],
            parada=final.stop_reason or "end_turn",
            uso={
                "entrada": u.input_tokens,
                "saida": u.output_tokens,
                "cache_lido": getattr(u, "cache_read_input_tokens", None),
                "cache_gravado": getattr(u, "cache_creation_input_tokens", None),
            },
        )


class ConversaPreguicosa:
    """Cria a conversa Claude na primeira pergunta: a API sobe e lê sem a chave da IA."""

    modelo = "claude (preguiçoso)"

    def __init__(self) -> None:
        self._real: ConversaClaude | None = None

    def turno(
        self,
        sistema: list[dict[str, Any]],
        mensagens: list[dict[str, Any]],
        ferramentas: list[dict],
    ) -> Generator[str, None, Turno]:
        if self._real is None:
            if not os.environ.get("ANTHROPIC_API_KEY"):
                raise IAIndisponivel("ANTHROPIC_API_KEY não definida no ambiente da API")
            self._real = ConversaClaude()
            self.modelo = self._real.modelo
        return (yield from self._real.turno(sistema, mensagens, ferramentas))


class ConversaGravada:
    """Voltas fixas, para teste: cada volta é uma lista de blocos — texto (str) ou chamada de
    ferramenta ({"ferramenta": nome, "entrada": {...}}). Guarda o que recebeu em cada volta."""

    modelo = "gravado"

    def __init__(self, voltas: Sequence[Sequence[str | dict[str, Any]]]) -> None:
        self._voltas = [list(v) for v in voltas]
        self.recebidos: list[dict[str, Any]] = []

    def turno(
        self,
        sistema: list[dict[str, Any]],
        mensagens: list[dict[str, Any]],
        ferramentas: list[dict],
    ) -> Generator[str, None, Turno]:
        self.recebidos.append(
            {"sistema": sistema, "mensagens": mensagens, "ferramentas": ferramentas}
        )
        if not self._voltas:
            raise AssertionError("conversa gravada sem mais voltas")
        blocos: list[dict[str, Any]] = []
        for k, item in enumerate(self._voltas.pop(0)):
            if isinstance(item, str):
                yield from re.findall(r"\S+\s*|\s+", item)  # aos pedaços, como o streaming
                blocos.append({"type": "text", "text": item})
            else:
                blocos.append(
                    {
                        "type": "tool_use",
                        "id": f"chamada-{len(self.recebidos)}-{k}",
                        "name": item["ferramenta"],
                        "input": item.get("entrada", {}),
                    }
                )
        parada = "tool_use" if any(b["type"] == "tool_use" for b in blocos) else "end_turn"
        return Turno(blocos=blocos, parada=parada, uso={"entrada": 0, "saida": 0})
