"""Adaptadores Gemini (motor dos ritos e conversa do assistente) e a escolha do provedor, com um
cliente falso no lugar do SDK — as respostas são objetos do próprio SDK."""

from __future__ import annotations

import base64
from types import SimpleNamespace
from typing import Any

import pytest
from google.genai import types

from prumo_motor.exemplos import tela_exportacao as ex
from prumo_motor.grafos.esquemas import Leitura
from prumo_motor.ia import provedor
from prumo_motor.ia.adaptador import FalhaIA, IAIndisponivel, SaidaInvalida
from prumo_motor.ia.claude import MotorClaude
from prumo_motor.ia.conversa import ConversaClaude, ConversaPreguicosa
from prumo_motor.ia.gemini import (
    MODELO_PADRAO,
    ConversaGemini,
    MotorGemini,
    esquema_para_gemini,
    para_gemini,
)

ASSINATURA = b"\x01assinatura-do-pensamento\xff"


def _resposta(
    partes: list[types.Part] | None = None,
    parada: str | None = "STOP",
    bloqueio: str | None = None,
    uso: dict[str, int] | None = None,
) -> types.GenerateContentResponse:
    candidatos = (
        [types.Candidate(content=types.Content(role="model", parts=partes), finish_reason=parada)]
        if partes is not None or parada
        else None
    )
    return types.GenerateContentResponse(
        candidates=candidatos,
        prompt_feedback=types.GenerateContentResponsePromptFeedback(block_reason=bloqueio)
        if bloqueio
        else None,
        usage_metadata=types.GenerateContentResponseUsageMetadata(**uso) if uso else None,
        response_id="resp_123",
    )


class _Modelos:
    def __init__(self, respostas: list[Any]) -> None:
        self.respostas, self.pedidos = list(respostas), []

    def generate_content(self, **kw: Any) -> Any:
        self.pedidos.append(kw)
        return self.respostas.pop(0)

    def generate_content_stream(self, **kw: Any) -> Any:
        self.pedidos.append(kw)
        return iter(self.respostas.pop(0))


def _cliente(*respostas: Any) -> SimpleNamespace:
    return SimpleNamespace(models=_Modelos(list(respostas)))


# --- motor dos ritos ----------------------------------------------------------------------------


def test_motor_gemini_monta_a_requisicao_e_le_a_saida(monkeypatch):
    monkeypatch.delenv("PRUMO_MODELO", raising=False)
    json = ex.LEITURA.model_dump_json()
    cliente = _cliente(
        _resposta(
            [types.Part(text="pensando…", thought=True), types.Part(text=json)],
            uso={
                "prompt_token_count": 1200,
                "cached_content_token_count": 1000,
                "candidates_token_count": 300,
                "thoughts_token_count": 50,
            },
        )
    )
    r = MotorGemini(cliente=cliente).chamar("ler_pedido", "CONTEXTO ESTÁVEL", "o pedido", Leitura)

    k = cliente.models.pedidos[0]
    assert k["model"] == MODELO_PADRAO == "gemini-4-carbon"
    assert k["contents"] == "o pedido"
    c: types.GenerateContentConfig = k["config"]
    assert c.system_instruction == "CONTEXTO ESTÁVEL"
    assert c.response_mime_type == "application/json"
    assert c.thinking_config.thinking_level == types.ThinkingLevel.HIGH
    assert c.response_json_schema == esquema_para_gemini(Leitura.model_json_schema())
    # o pensamento não entra na saída; o uso segue a conta da Anthropic
    assert r.saida == ex.LEITURA and r.request_id == "resp_123"
    assert (r.uso.tokens_entrada, r.uso.tokens_saida, r.uso.tokens_cache_lidos) == (200, 350, 1000)


@pytest.mark.parametrize(
    ("resposta", "erro"),
    [
        (_resposta([types.Part(text="{}")], parada="SAFETY"), FalhaIA),
        (_resposta(None, parada=None, bloqueio="PROHIBITED_CONTENT"), FalhaIA),
        (_resposta([types.Part(text='{"a"')], parada="MAX_TOKENS"), FalhaIA),
        (_resposta([types.Part(text="não é json")]), SaidaInvalida),
        (_resposta([types.Part(text="")]), SaidaInvalida),
        (_resposta([types.Part(text="{}")], parada="MALFORMED_RESPONSE"), SaidaInvalida),
    ],
)
def test_motor_gemini_recusa_trunca_ou_sai_do_esquema(resposta, erro):
    with pytest.raises(erro):
        MotorGemini(cliente=_cliente(resposta)).chamar("no", "ctx", "pedido", Leitura)


def test_esquema_para_gemini_tira_o_que_o_gemini_nao_aceita():
    esquema = {
        "type": "object",
        "properties": {
            "default": {"type": "string", "default": "x", "pattern": "^a"},  # nome, não palavra
            "fase": {"const": "G0"},
            "item": {"$ref": "#/$defs/Item", "description": "o item"},
        },
        "$defs": {"Item": {"type": "object", "properties": {"n": {"type": "integer"}}}},
        "required": ["default"],
    }
    assert esquema_para_gemini(esquema) == {
        "type": "object",
        "properties": {
            "default": {"type": "string"},
            "fase": {"enum": ["G0"]},
            "item": {"description": "o item", "anyOf": [{"$ref": "#/$defs/Item"}]},
        },
        "$defs": {"Item": {"type": "object", "properties": {"n": {"type": "integer"}}}},
        "required": ["default"],
    }


# --- conversa do assistente ---------------------------------------------------------------------

FERRAMENTAS = [
    {"name": "portfolio", "description": "todos", "input_schema": {"type": "object"}},
    {"name": "projeto", "description": "um", "input_schema": {"type": "object", "properties": {}}},
]
SISTEMA = [
    {"type": "text", "text": "INSTRUÇÃO", "cache_control": {"type": "ephemeral"}},
    {"type": "text", "text": "Hoje: 15/12/2026."},
]


def _rodar(conversa: ConversaGemini, mensagens: list[dict[str, Any]]) -> tuple[list[str], Any]:
    gerador, pedacos = conversa.turno(SISTEMA, mensagens, FERRAMENTAS), []
    while True:
        try:
            pedacos.append(next(gerador))
        except StopIteration as fim:
            return pedacos, fim.value


def test_conversa_gemini_volta_com_ferramenta_e_assinatura():
    fluxo = [
        _resposta([types.Part(text="Vou "), types.Part(text="consultar.")], parada=None),
        _resposta(
            [
                types.Part(
                    function_call=types.FunctionCall(name="projeto", args={"projeto": "erp"}),
                    thought_signature=ASSINATURA,
                ),
                types.Part(function_call=types.FunctionCall(name="portfolio", args={})),
            ],
            uso={"prompt_token_count": 900, "candidates_token_count": 40},
        ),
    ]
    cliente = _cliente(fluxo)
    pedacos, turno = _rodar(ConversaGemini(cliente=cliente), [{"role": "user", "content": "oi"}])

    assert pedacos == ["Vou ", "consultar."]
    assert turno.parada == "tool_use"
    assert turno.blocos[0] == {"type": "text", "text": "Vou consultar."}
    chamadas = turno.chamadas()
    assert [(c["name"], c["input"]) for c in chamadas] == [("projeto", {"projeto": "erp"}),
                                                           ("portfolio", {})]  # fmt: skip
    assert base64.b64decode(chamadas[0]["_gemini"]["assinatura"]) == ASSINATURA
    assert "_gemini" not in chamadas[1]
    assert turno.uso["entrada"] == 900 and turno.uso["saida"] == 40

    k = cliente.models.pedidos[0]
    c: types.GenerateContentConfig = k["config"]
    assert c.system_instruction == "INSTRUÇÃO\n\nHoje: 15/12/2026."
    assert [f.name for f in c.tools[0].function_declarations] == ["portfolio", "projeto"]
    assert c.tools[0].function_declarations[0].parameters_json_schema == {"type": "object"}
    assert c.automatic_function_calling.disable is True
    assert c.thinking_config.thinking_level == types.ThinkingLevel.MEDIUM

    # A volta seguinte leva de volta a chamada com a assinatura e o resultado com o nome dela.
    historico = [
        {"role": "user", "content": "oi"},
        {"role": "assistant", "content": turno.blocos},
        {
            "role": "user",
            "content": [
                {"type": "tool_result", "tool_use_id": chamadas[0]["id"], "content": "dados"},
                {
                    "type": "tool_result",
                    "tool_use_id": chamadas[1]["id"],
                    "content": "falhou",
                    "is_error": True,
                },
            ],
        },
    ]
    usuario, modelo, resultados = para_gemini(historico)
    assert usuario.role == "user" and usuario.parts[0].text == "oi"
    assert modelo.role == "model"
    assert modelo.parts[1].function_call.name == "projeto"
    assert modelo.parts[1].thought_signature == ASSINATURA
    assert modelo.parts[2].thought_signature is None
    assert [(p.function_response.name, p.function_response.response) for p in resultados.parts] == [
        ("projeto", {"output": "dados"}),
        ("portfolio", {"error": "falhou"}),
    ]


def test_conversa_gemini_fim_recusa_e_truncada():
    assinada = _resposta([types.Part(text="Pronto."), types.Part(thought_signature=ASSINATURA)])
    _, turno = _rodar(ConversaGemini(cliente=_cliente([assinada])), [])
    assert turno.parada == "end_turn"
    assert turno.blocos == [
        {"type": "text", "text": "Pronto.", "_gemini": {"assinatura": base64.b64encode(
            ASSINATURA).decode()}}
    ]  # fmt: skip
    assert (
        para_gemini([{"role": "assistant", "content": turno.blocos}])[0].parts[0].thought_signature
        == ASSINATURA
    )

    recusada = _resposta(None, parada=None, bloqueio="SAFETY")
    assert _rodar(ConversaGemini(cliente=_cliente([recusada])), [])[1].parada == "refusal"
    truncada = _resposta([types.Part(text="meio")], parada="MAX_TOKENS")
    assert _rodar(ConversaGemini(cliente=_cliente([truncada])), [])[1].parada == "max_tokens"


# --- escolha do provedor ------------------------------------------------------------------------


@pytest.fixture
def ambiente_limpo(monkeypatch):
    for v in ("PRUMO_IA_PROVEDOR", "PRUMO_MODELO", "ANTHROPIC_API_KEY", "GEMINI_API_KEY",
              "GOOGLE_API_KEY", "GOOGLE_GENAI_USE_VERTEXAI"):  # fmt: skip
        monkeypatch.delenv(v, raising=False)
    return monkeypatch


def test_provedor_padrao_continua_anthropic(ambiente_limpo):
    assert provedor.provedor() == "anthropic"
    with pytest.raises(IAIndisponivel, match="ANTHROPIC_API_KEY"):
        provedor.criar_motor()
    ambiente_limpo.setenv("ANTHROPIC_API_KEY", "sk-teste")
    assert isinstance(provedor.criar_motor(), MotorClaude)
    assert isinstance(provedor.criar_conversa(), ConversaClaude)


def test_provedor_gemini(ambiente_limpo):
    ambiente_limpo.setenv("PRUMO_IA_PROVEDOR", "Gemini")
    assert provedor.modelo_configurado() == "gemini-4-carbon"
    assert ConversaPreguicosa().modelo == "gemini-4-carbon"
    with pytest.raises(IAIndisponivel, match="GEMINI_API_KEY"):
        provedor.criar_motor()
    ambiente_limpo.setenv("GEMINI_API_KEY", "chave-teste")
    assert isinstance(provedor.criar_motor(), MotorGemini)
    assert isinstance(provedor.criar_conversa(), ConversaGemini)
    ambiente_limpo.setenv("PRUMO_MODELO", "outro-modelo")
    assert provedor.criar_motor().modelo == "outro-modelo"


def test_provedor_desconhecido(ambiente_limpo):
    ambiente_limpo.setenv("PRUMO_IA_PROVEDOR", "openai")
    with pytest.raises(IAIndisponivel, match="provedor conhecido"):
        provedor.criar_motor()
