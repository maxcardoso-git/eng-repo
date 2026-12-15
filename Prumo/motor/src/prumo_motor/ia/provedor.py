"""Qual IA o motor usa — escolhida no ambiente, igual para os ritos e para o assistente.

- `PRUMO_IA_PROVEDOR`: `anthropic` (padrão) ou `gemini`.
- Credencial, lida só pelo SDK do provedor: `ANTHROPIC_API_KEY`; ou `GEMINI_API_KEY` (também
  `GOOGLE_API_KEY`, ou o Vertex AI com `GOOGLE_GENAI_USE_VERTEXAI=true`).
- `PRUMO_MODELO`: o modelo; sem ele, o padrão do provedor (`ia/claude.py`, `ia/gemini.py`).

Sem credencial, a API sobe e lê; só os passos de IA param, com `IAIndisponivel`.
"""

from __future__ import annotations

import os

import anthropic
from google.genai import errors as erros_genai

from prumo_motor.ia.adaptador import IAIndisponivel, Motor

PROVEDORES = ("anthropic", "gemini")

# A API do provedor não respondeu (rede, limite, erro do servidor): quem chama trata igual.
ERROS_DA_API: tuple[type[Exception], ...] = (anthropic.APIError, erros_genai.APIError)


def provedor() -> str:
    nome = (os.environ.get("PRUMO_IA_PROVEDOR") or "anthropic").strip().lower()
    if nome not in PROVEDORES:
        raise IAIndisponivel(
            f"PRUMO_IA_PROVEDOR={nome!r} não é um provedor conhecido ({', '.join(PROVEDORES)})"
        )
    return nome


def modelo_configurado() -> str:
    """O modelo que vai responder, antes de criar o cliente (para mostrar ao usuário)."""
    if m := os.environ.get("PRUMO_MODELO"):
        return m
    try:
        nome = provedor()
    except IAIndisponivel:
        return "ia não configurada"
    if nome == "gemini":
        from prumo_motor.ia.gemini import MODELO_PADRAO
    else:
        from prumo_motor.ia.claude import MODELO_PADRAO
    return MODELO_PADRAO


def _vertex() -> bool:
    return (os.environ.get("GOOGLE_GENAI_USE_VERTEXAI") or "").strip().lower() in ("1", "true")


def conferir_credencial() -> str:
    """O provedor configurado, se ele tem credencial; senão `IAIndisponivel` com o que falta."""
    nome = provedor()
    if nome == "anthropic" and not os.environ.get("ANTHROPIC_API_KEY"):
        raise IAIndisponivel("ANTHROPIC_API_KEY não definida no ambiente da API")
    if nome == "gemini" and not (
        os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or _vertex()
    ):
        raise IAIndisponivel("GEMINI_API_KEY não definida no ambiente da API")
    return nome


def criar_motor() -> Motor:
    """O motor dos ritos (saída estruturada) do provedor configurado."""
    if conferir_credencial() == "gemini":
        from prumo_motor.ia.gemini import MotorGemini

        return MotorGemini()
    from prumo_motor.ia.claude import MotorClaude

    return MotorClaude()


def criar_conversa():  # -> ModeloDeConversa (import tardio: conversa.py importa este módulo)
    """A conversa do assistente (streaming com ferramentas) do provedor configurado."""
    if conferir_credencial() == "gemini":
        from prumo_motor.ia.gemini import ConversaGemini

        return ConversaGemini()
    from prumo_motor.ia.conversa import ConversaClaude

    return ConversaClaude()
