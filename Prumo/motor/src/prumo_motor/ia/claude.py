"""Motor Claude — o adaptador de produção, sobre o SDK oficial da Anthropic.

Credencial: o SDK lê `ANTHROPIC_API_KEY` do ambiente. A chave nunca entra em código, em arquivo
versionado nem no estado do rito.

Modelo: `PRUMO_MODELO` no ambiente; sem ele, `MODELO_PADRAO`.

Contexto estável (constituição + protocolo do agente) vai em `system` com `cache_control`: o
mesmo agente chamado várias vezes no rito paga o contexto cheio só na primeira.
"""

from __future__ import annotations

import os
from typing import Any

import anthropic
import pydantic
from pydantic import BaseModel

from prumo_motor.ia.adaptador import FalhaIA, Resposta, SaidaInvalida, Uso

MODELO_PADRAO = "claude-opus-5-5"


class MotorClaude:
    def __init__(
        self,
        cliente: Any | None = None,
        modelo: str | None = None,
        max_tokens: int = 16_000,
    ) -> None:
        self.modelo = modelo or os.environ.get("PRUMO_MODELO") or MODELO_PADRAO
        self.max_tokens = max_tokens
        self._cliente = cliente if cliente is not None else anthropic.Anthropic()

    def chamar[T: BaseModel](
        self, no: str, contexto: str, pedido: str, esquema: type[T]
    ) -> Resposta[T]:
        try:
            r = self._cliente.messages.parse(
                model=self.modelo,
                max_tokens=self.max_tokens,
                thinking={"type": "adaptive"},
                system=[{"type": "text", "text": contexto, "cache_control": {"type": "ephemeral"}}],
                messages=[{"role": "user", "content": pedido}],
                output_format=esquema,
            )
        except pydantic.ValidationError as e:
            raise SaidaInvalida(str(e)) from e
        if r.stop_reason == "refusal":
            raise FalhaIA(no, ["o modelo recusou a tarefa"])
        if r.stop_reason == "max_tokens":
            raise FalhaIA(no, [f"resposta truncada em max_tokens={self.max_tokens}"])
        saida = r.parsed_output
        if saida is None:
            raise SaidaInvalida("resposta sem saída estruturada")
        u = r.usage
        return Resposta(
            saida=saida,
            request_id=getattr(r, "_request_id", None),
            uso=Uso(
                tokens_entrada=u.input_tokens,
                tokens_saida=u.output_tokens,
                tokens_cache_lidos=getattr(u, "cache_read_input_tokens", None),
                tokens_cache_gravados=getattr(u, "cache_creation_input_tokens", None),
            ),
        )
