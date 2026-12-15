"""Motor e conversa Gemini — adaptadores de produção sobre o SDK oficial do Google (google-genai).

Credencial: o SDK lê `GEMINI_API_KEY` (ou `GOOGLE_API_KEY`) do ambiente; com
`GOOGLE_GENAI_USE_VERTEXAI=true`, usa o Vertex AI do projeto (`GOOGLE_CLOUD_PROJECT`,
`GOOGLE_CLOUD_LOCATION`) com a credencial do ambiente. A chave nunca entra em código, em arquivo
versionado nem no estado do rito.

Modelo: `PRUMO_MODELO` no ambiente; sem ele, `MODELO_PADRAO`, o modelo de raciocínio mais forte
do Gemini, par do Opus que o motor usa com a Anthropic.

O resto do motor fala o formato de mensagens da Anthropic (blocos `text`, `tool_use`,
`tool_result`). A conversa traduz na ida e na volta e guarda no bloco, em `_gemini`, o que o Gemini
exige de volta na volta seguinte: a assinatura do pensamento (sem ela, a chamada de ferramenta da
volta corrente é recusada com 400) e o id da chamada, quando o modelo manda um.

O contexto estável vai em `system_instruction`; o cache implícito do Gemini reaproveita o prefixo
repetido sem marcação.
"""

from __future__ import annotations

import base64
import os
import uuid
from collections.abc import Generator
from typing import Any

import pydantic
from google import genai
from google.genai import types
from pydantic import BaseModel

from prumo_motor.ia.adaptador import FalhaIA, Resposta, SaidaInvalida, Uso
from prumo_motor.ia.conversa import Turno

MODELO_PADRAO = "gemini-4-carbon"

# Motivos de parada (ou de bloqueio do pedido) que são recusa do modelo, não falha de formato.
_RECUSAS = {
    "SAFETY",
    "RECITATION",
    "BLOCKLIST",
    "PROHIBITED_CONTENT",
    "SPII",
    "IMAGE_SAFETY",
    "IMAGE_PROHIBITED_CONTENT",
    "MODEL_ARMOR",
    "JAILBREAK",
}
_TERMINOU = {"STOP", "FINISH_REASON_UNSPECIFIED"}

# O que o Gemini aceita do JSON Schema na saída estruturada (documentação do
# `response_json_schema`). O resto — `default`, `pattern`, `const`… — sai antes do envio: quem
# confere a resposta inteira é o pydantic, e reprovação vira a segunda tentativa.
_ACEITOS = {
    "$id", "$defs", "$ref", "$anchor", "type", "format", "title", "description", "enum", "items",
    "prefixItems", "minItems", "maxItems", "minimum", "maximum", "anyOf", "oneOf", "properties",
    "additionalProperties", "required", "propertyOrdering",
}  # fmt: skip


def esquema_para_gemini(esquema: Any) -> Any:
    """O esquema do pydantic na forma que o Gemini aceita, sem mudar o que ele exige."""
    if isinstance(esquema, list):
        return [esquema_para_gemini(s) for s in esquema]
    if not isinstance(esquema, dict):
        return esquema
    if "const" in esquema and "enum" not in esquema:
        esquema = {**esquema, "enum": [esquema["const"]]}
    saida: dict[str, Any] = {}
    for chave, valor in esquema.items():
        if chave not in _ACEITOS:
            continue
        if chave in ("properties", "$defs"):
            saida[chave] = {nome: esquema_para_gemini(s) for nome, s in valor.items()}
        elif chave in ("items", "additionalProperties", "anyOf", "oneOf", "prefixItems"):
            saida[chave] = esquema_para_gemini(valor)
        else:
            saida[chave] = valor
    # Com `$ref`, o Gemini não aceita irmão que não comece por `$`: o resto vai por fora, num anyOf.
    if "$ref" in saida and any(not k.startswith("$") for k in saida):
        ref = {k: v for k, v in saida.items() if k.startswith("$")}
        resto = {k: v for k, v in saida.items() if not k.startswith("$")}
        return {**resto, "anyOf": [ref]}
    return saida


def _nome(valor: Any) -> str:
    return getattr(valor, "name", None) or str(valor)


def _classificar(bloqueio: Any, parada: Any) -> tuple[str, str]:
    """("recusa" | "truncada" | "ok" | "outro", motivo) a partir do bloqueio do pedido e do
    motivo de parada do candidato."""
    if bloqueio:
        return "recusa", _nome(bloqueio)
    if parada is None:
        return "outro", "sem candidato na resposta"
    nome = _nome(parada)
    if nome in _TERMINOU:
        return "ok", nome
    if nome == "MAX_TOKENS":
        return "truncada", nome
    if nome in _RECUSAS:
        return "recusa", nome
    return "outro", nome


def _uso(u: Any) -> Uso:
    """Como na Anthropic: entrada sem o que veio do cache; saída com o pensamento."""
    if u is None:
        return Uso()
    cache = u.cached_content_token_count
    entrada = u.prompt_token_count
    if entrada is not None and cache:
        entrada -= cache
    pedacos = [v for v in (u.candidates_token_count, u.thoughts_token_count) if v is not None]
    return Uso(
        tokens_entrada=entrada,
        tokens_saida=sum(pedacos) if pedacos else None,
        tokens_cache_lidos=cache,
    )


def _texto(resposta: Any) -> str:
    """O texto da resposta, sem as partes de pensamento."""
    if not resposta.candidates or resposta.candidates[0].content is None:
        return ""
    partes = resposta.candidates[0].content.parts or []
    return "".join(p.text for p in partes if p.text and not p.thought)


class MotorGemini:
    def __init__(
        self,
        cliente: Any | None = None,
        modelo: str | None = None,
        max_tokens: int = 32_000,
        pensamento: str = "high",
    ) -> None:
        self.modelo = modelo or os.environ.get("PRUMO_MODELO") or MODELO_PADRAO
        # No Gemini, o pensamento conta dentro do limite de saída: folga maior que na Anthropic.
        self.max_tokens = max_tokens
        self.pensamento = pensamento
        self._cliente = cliente if cliente is not None else genai.Client()

    def chamar[T: BaseModel](
        self, no: str, contexto: str, pedido: str, esquema: type[T]
    ) -> Resposta[T]:
        r = self._cliente.models.generate_content(
            model=self.modelo,
            contents=pedido,
            config=types.GenerateContentConfig(
                system_instruction=contexto,
                max_output_tokens=self.max_tokens,
                thinking_config=types.ThinkingConfig(thinking_level=self.pensamento),
                response_mime_type="application/json",
                response_json_schema=esquema_para_gemini(esquema.model_json_schema()),
            ),
        )
        bloqueio = r.prompt_feedback.block_reason if r.prompt_feedback else None
        parada = r.candidates[0].finish_reason if r.candidates else None
        situacao, motivo = _classificar(bloqueio, parada)
        if situacao == "recusa":
            raise FalhaIA(no, [f"o modelo recusou a tarefa ({motivo})"])
        if situacao == "truncada":
            raise FalhaIA(no, [f"resposta truncada em max_tokens={self.max_tokens}"])
        if situacao == "outro":
            raise SaidaInvalida(f"o modelo parou sem terminar ({motivo})")
        texto = _texto(r)
        if not texto.strip():
            raise SaidaInvalida("resposta sem saída estruturada")
        try:
            saida = esquema.model_validate_json(texto)
        except pydantic.ValidationError as e:
            raise SaidaInvalida(str(e)) from e
        return Resposta(saida=saida, request_id=r.response_id, uso=_uso(r.usage_metadata))


# --- conversa ------------------------------------------------------------------------------------


def _codificar(assinatura: bytes | None) -> str | None:
    return base64.b64encode(assinatura).decode("ascii") if assinatura else None


def _decodificar(bloco: dict[str, Any]) -> bytes | None:
    assinatura = (bloco.get("_gemini") or {}).get("assinatura")
    return base64.b64decode(assinatura) if assinatura else None


def _conteudo_do_resultado(conteudo: Any) -> Any:
    if isinstance(conteudo, list):  # blocos de texto, como a Anthropic aceita
        return "".join(b.get("text", "") for b in conteudo if isinstance(b, dict))
    return conteudo


def para_gemini(mensagens: list[dict[str, Any]]) -> list[types.Content]:
    """Mensagens no formato da Anthropic → conteúdos do Gemini. O resultado de ferramenta volta
    com o nome (e o id, se houver) da chamada que ele responde; pensamento não volta."""
    chamadas: dict[str, tuple[str, str | None]] = {}
    conteudos: list[types.Content] = []
    for m in mensagens:
        papel = "model" if m["role"] == "assistant" else "user"
        blocos = m["content"]
        if isinstance(blocos, str):
            conteudos.append(types.Content(role=papel, parts=[types.Part(text=blocos)]))
            continue
        partes: list[types.Part] = []
        for b in blocos:
            tipo = b.get("type")
            if tipo == "text":
                partes.append(types.Part(text=b["text"], thought_signature=_decodificar(b)))
            elif tipo == "tool_use":
                id_gemini = (b.get("_gemini") or {}).get("id")
                chamadas[b["id"]] = (b["name"], id_gemini)
                partes.append(
                    types.Part(
                        function_call=types.FunctionCall(
                            id=id_gemini, name=b["name"], args=b.get("input") or {}
                        ),
                        thought_signature=_decodificar(b),
                    )
                )
            elif tipo == "tool_result":
                nome, id_gemini = chamadas.get(b["tool_use_id"], ("ferramenta", None))
                chave = "error" if b.get("is_error") else "output"
                partes.append(
                    types.Part(
                        function_response=types.FunctionResponse(
                            id=id_gemini,
                            name=nome,
                            response={chave: _conteudo_do_resultado(b.get("content"))},
                        )
                    )
                )
        if partes:
            conteudos.append(types.Content(role=papel, parts=partes))
    return conteudos


def ferramentas_para_gemini(ferramentas: list[dict[str, Any]]) -> list[types.Tool] | None:
    if not ferramentas:
        return None
    return [
        types.Tool(
            function_declarations=[
                types.FunctionDeclaration(
                    name=f["name"],
                    description=f.get("description"),
                    parameters_json_schema=f.get("input_schema")
                    or {"type": "object", "properties": {}},
                )
                for f in ferramentas
            ]
        )
    ]


def _juntar_texto(blocos: list[dict[str, Any]], texto: str, assinatura: bytes | None) -> None:
    ultimo = blocos[-1] if blocos else None
    if ultimo is not None and ultimo["type"] == "text" and "_gemini" not in ultimo:
        ultimo["text"] += texto
    else:
        blocos.append({"type": "text", "text": texto})
    if assinatura:
        blocos[-1]["_gemini"] = {"assinatura": _codificar(assinatura)}


class ConversaGemini:
    """Uma volta por chamada, em streaming, com o mesmo contrato da `ConversaClaude`. Pensamento
    médio: o assistente consulta e resume — rápido importa mais que fundo."""

    def __init__(
        self,
        cliente: Any | None = None,
        modelo: str | None = None,
        max_tokens: int = 32_000,
        pensamento: str = "medium",
    ) -> None:
        self.modelo = modelo or os.environ.get("PRUMO_MODELO") or MODELO_PADRAO
        self.max_tokens = max_tokens
        self.pensamento = pensamento
        self._cliente = cliente if cliente is not None else genai.Client()

    def turno(
        self,
        sistema: list[dict[str, Any]],
        mensagens: list[dict[str, Any]],
        ferramentas: list[dict],
    ) -> Generator[str, None, Turno]:
        config = types.GenerateContentConfig(
            system_instruction="\n\n".join(
                b["text"] for b in sistema if b.get("type") == "text" and b.get("text")
            ),
            max_output_tokens=self.max_tokens,
            thinking_config=types.ThinkingConfig(thinking_level=self.pensamento),
            tools=ferramentas_para_gemini(ferramentas),
            # quem executa as ferramentas é o assistente, uma volta por vez
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        blocos: list[dict[str, Any]] = []
        bloqueio = parada = uso = None
        for pedaco in self._cliente.models.generate_content_stream(
            model=self.modelo, contents=para_gemini(mensagens), config=config
        ):
            if pedaco.prompt_feedback and pedaco.prompt_feedback.block_reason:
                bloqueio = pedaco.prompt_feedback.block_reason
            if pedaco.usage_metadata is not None:
                uso = pedaco.usage_metadata
            if not pedaco.candidates:
                continue
            candidato = pedaco.candidates[0]
            if candidato.finish_reason is not None:
                parada = candidato.finish_reason
            for parte in (candidato.content.parts if candidato.content else None) or []:
                if parte.thought:
                    continue
                if parte.function_call is not None:
                    fc = parte.function_call
                    bloco: dict[str, Any] = {
                        "type": "tool_use",
                        "id": fc.id or f"gemini-{uuid.uuid4().hex[:12]}",
                        "name": fc.name,
                        "input": dict(fc.args or {}),
                    }
                    extra = {"id": fc.id, "assinatura": _codificar(parte.thought_signature)}
                    if extra := {k: v for k, v in extra.items() if v}:
                        bloco["_gemini"] = extra
                    blocos.append(bloco)
                elif parte.text is not None or parte.thought_signature:
                    if parte.text:
                        yield parte.text
                    _juntar_texto(blocos, parte.text or "", parte.thought_signature)
        situacao, _ = _classificar(bloqueio, parada)
        if situacao == "recusa":
            motivo = "refusal"
        elif any(b["type"] == "tool_use" for b in blocos):
            motivo = "tool_use"
        elif situacao == "truncada":
            motivo = "max_tokens"
        else:
            motivo = "end_turn"
        u = _uso(uso)
        return Turno(
            blocos=blocos,
            parada=motivo,
            uso={
                "entrada": u.tokens_entrada,
                "saida": u.tokens_saida,
                "cache_lido": u.tokens_cache_lidos,
                "cache_gravado": None,
            },
        )
