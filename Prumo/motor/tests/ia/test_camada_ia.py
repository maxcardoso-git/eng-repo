"""Camada de IA: o adaptador, os dois motores, o contexto dos agentes e a conferência de trecho."""

from __future__ import annotations

import hashlib
from types import SimpleNamespace
from typing import Any

import pydantic
import pytest

from prumo_motor.dominio.numero import reais
from prumo_motor.dominio.ritos import Agente
from prumo_motor.exemplos import tela_exportacao as ex
from prumo_motor.grafos.comum import slug_do_titulo, trecho_ancorado
from prumo_motor.grafos.esquemas import Leitura, validar_leitura
from prumo_motor.ia import contexto as ctx_mod
from prumo_motor.ia.adaptador import IA, FalhaIA, Resposta, SaidaInvalida, Tarefa, Uso
from prumo_motor.ia.claude import MODELO_PADRAO, MotorClaude
from prumo_motor.ia.gravado import MotorGravado

# --- MotorClaude, com um cliente falso no lugar da SDK -----------------------------------------


class _Mensagens:
    def __init__(self, resposta: Any = None, erro: Exception | None = None) -> None:
        self.resposta, self.erro, self.kwargs = resposta, erro, None

    def parse(self, **kwargs: Any) -> Any:
        self.kwargs = kwargs
        if self.erro:
            raise self.erro
        return self.resposta


def _resposta(stop_reason: str = "end_turn", saida: Any = ex.LEITURA) -> SimpleNamespace:
    uso = SimpleNamespace(
        input_tokens=1200, output_tokens=300, cache_read_input_tokens=1000,
        cache_creation_input_tokens=0,
    )  # fmt: skip
    return SimpleNamespace(
        stop_reason=stop_reason, parsed_output=saida, usage=uso, _request_id="req_123"
    )


def _motor(mensagens: _Mensagens, **kw: Any) -> MotorClaude:
    return MotorClaude(cliente=SimpleNamespace(messages=mensagens), **kw)


def test_motor_claude_monta_a_requisicao(monkeypatch):
    monkeypatch.delenv("PRUMO_MODELO", raising=False)
    msgs = _Mensagens(_resposta())
    r = _motor(msgs).chamar("ler_pedido", "CONTEXTO ESTÁVEL", "o pedido", Leitura)

    k = msgs.kwargs
    assert k["model"] == MODELO_PADRAO
    assert k["max_tokens"] == 16_000
    assert k["thinking"] == {"type": "adaptive"}
    # Contexto estável no system, com cache; o que muda vai na mensagem do usuário.
    assert k["system"] == [
        {"type": "text", "text": "CONTEXTO ESTÁVEL", "cache_control": {"type": "ephemeral"}}
    ]
    assert k["messages"] == [{"role": "user", "content": "o pedido"}]
    assert k["output_format"] is Leitura
    assert r.saida == ex.LEITURA and r.request_id == "req_123"
    assert (r.uso.tokens_entrada, r.uso.tokens_saida, r.uso.tokens_cache_lidos) == (1200, 300, 1000)


def test_modelo_vem_do_parametro_ou_do_ambiente(monkeypatch):
    monkeypatch.setenv("PRUMO_MODELO", "modelo-do-ambiente")
    assert _motor(_Mensagens()).modelo == "modelo-do-ambiente"
    assert _motor(_Mensagens(), modelo="explicito").modelo == "explicito"


@pytest.mark.parametrize(
    ("resposta", "erro", "esperado"),
    [
        (_resposta("refusal"), None, FalhaIA),
        (_resposta("max_tokens"), None, FalhaIA),
        (_resposta(saida=None), None, SaidaInvalida),
    ],
)
def test_motor_claude_nao_aceita_resposta_incompleta(resposta, erro, esperado):
    with pytest.raises(esperado):
        _motor(_Mensagens(resposta, erro)).chamar("no", "c", "p", Leitura)


def test_saida_fora_do_esquema_vira_saida_invalida():
    try:
        Leitura.model_validate({"titulo_curto": 1})
    except pydantic.ValidationError as e:
        erro = e
    with pytest.raises(SaidaInvalida):
        _motor(_Mensagens(erro=erro)).chamar("no", "c", "p", Leitura)


# --- adaptador: segunda chance e registro da chamada --------------------------------------------


def test_adaptador_registra_a_chamada_como_entrada_externa():
    motor = MotorGravado({"ler_pedido": ex.LEITURA})
    tarefa = Tarefa("ler_pedido", "contexto", "pedido", Leitura, validar_leitura)
    saida, chamada = IA(motor).estruturar(tarefa)
    assert saida == ex.LEITURA
    assert chamada.contexto_sha256 == hashlib.sha256(b"contexto").hexdigest()
    assert chamada.saida["titulo_curto"] == "Tela de exportação em CSV"
    assert (chamada.modelo, chamada.tentativas, chamada.request_id) == (
        "gravado",
        1,
        "gravado:ler_pedido",
    )


def test_adaptador_da_segunda_chance_com_os_problemas_e_depois_desiste():
    seis = [{"pergunta": f"p{i}", "hipotese": "h"} for i in range(6)]
    ruim = {**ex.LEITURA.model_dump(), "bloqueantes": seis}
    motor = MotorGravado({"ler_pedido": [{"titulo_curto": 3}, ruim]})
    tarefa = Tarefa("ler_pedido", "c", "pedido original", Leitura, validar_leitura)
    with pytest.raises(FalhaIA, match="o máximo é 5"):
        IA(motor).estruturar(tarefa)
    primeira, segunda = motor.chamadas("ler_pedido")
    assert primeira.pedido == "pedido original"
    assert "resposta fora do esquema" in segunda.pedido  # a 1ª nem coube no esquema


class _MotorComUso:
    """Responde `respostas` em ordem, cada uma com 100 tokens de entrada e 10 de saída."""

    modelo = "falso"

    def __init__(self, *respostas: Any) -> None:
        self._respostas = list(respostas)

    def chamar(self, no, contexto, pedido, esquema):
        r = self._respostas.pop(0)
        if isinstance(r, Exception):
            raise r
        return Resposta(esquema.model_validate(r), uso=Uso(tokens_entrada=100, tokens_saida=10))


def test_adaptador_guarda_o_motivo_da_recusa_e_soma_o_uso_das_tentativas():
    longo = {
        **ex.LEITURA.model_dump(),
        "titulo_curto": "um dois três quatro cinco seis sete oito nove",
    }
    eventos = []
    ia = IA(_MotorComUso(longo, ex.LEITURA.model_dump()), observador=eventos.append)
    _, chamada = ia.estruturar(Tarefa("ler_pedido", "c", "p", Leitura, validar_leitura))
    recusa = "titulo_curto precisa ter de 1 a 8 palavras"
    assert chamada.tentativas == 2 and chamada.recusas == [[recusa]]
    assert (chamada.uso.tokens_entrada, chamada.uso.tokens_saida) == (
        200,
        20,
    )  # a recusada foi paga
    assert [(e.tentativa, e.fase) for e in eventos] == [
        (1, "inicio"),
        (1, "recusada"),
        (2, "inicio"),
        (2, "aceita"),
    ]
    assert eventos[1].problemas == (recusa,)


def test_adaptador_normaliza_antes_de_validar_e_registra_a_forma_canonica():
    motor = MotorGravado({"ler_pedido": {**ex.LEITURA.model_dump(), "titulo_curto": "x " * 9}})

    def encurtar(r: Leitura) -> Leitura:
        return r.model_copy(update={"titulo_curto": "Tela de exportação"})

    tarefa = Tarefa("ler_pedido", "c", "p", Leitura, validar_leitura, normalizar=encurtar)
    saida, chamada = IA(motor).estruturar(tarefa)
    assert chamada.tentativas == 1 and saida.titulo_curto == "Tela de exportação"
    assert chamada.saida["titulo_curto"] == "Tela de exportação"


def test_adaptador_avisa_o_erro_do_motor_e_deixa_subir():
    eventos = []
    ia = IA(_MotorComUso(ConnectionError("sem rede")), observador=eventos.append)
    with pytest.raises(ConnectionError):
        ia.estruturar(Tarefa("ler_pedido", "c", "p", Leitura, validar_leitura))
    assert [(e.fase, e.problemas) for e in eventos] == [
        ("inicio", ()),
        ("erro", ("ConnectionError: sem rede",)),
    ]


def test_motor_gravado_repete_a_ultima_e_recusa_no_desconhecido():
    motor = MotorGravado({"a": [ex.LEITURA]})
    for _ in range(3):
        assert motor.chamar("a", "c", "p", Leitura).saida == ex.LEITURA
    with pytest.raises(KeyError):
        motor.chamar("b", "c", "p", Leitura)


# --- contexto: o método em Markdown é o que a IA lê ---------------------------------------------


@pytest.mark.parametrize("agente", list(Agente))
def test_contexto_de_cada_agente_traz_constituicao_e_protocolo(agente):
    texto = ctx_mod.contexto_do_agente(agente)
    assert texto.startswith(ctx_mod.PAPEL_DO_NO)
    assert '<constituicao arquivo="CONSTITUICAO.md">' in texto and "Art. 2" in texto
    assert f'<protocolo agente="{agente.value}"' in texto


def test_contexto_segue_a_raiz_configurada(monkeypatch, tmp_path):
    (tmp_path / "prumo-custos").mkdir()
    (tmp_path / "CONSTITUICAO.md").write_text("constituição de teste", encoding="utf-8")
    (tmp_path / "prumo-custos" / "SKILL.md").write_text("protocolo de teste", encoding="utf-8")
    monkeypatch.setenv("PRUMO_METODO_DIR", str(tmp_path))
    ctx_mod.contexto_do_agente.cache_clear()
    try:
        texto = ctx_mod.contexto_do_agente(Agente.CUSTOS)
        assert "constituição de teste" in texto and "protocolo de teste" in texto
    finally:
        ctx_mod.contexto_do_agente.cache_clear()


# --- conferência de trecho e texto ---------------------------------------------------------------

DOC = "| 1.3.2 | Relatório de atendimentos (tela de consulta com filtros) | RF-11 |"


@pytest.mark.parametrize(
    ("trecho", "ancorado"),
    [
        ("Relatório de atendimentos (tela de consulta com filtros)", True),
        ("1.3.2   |  RELATÓRIO de atendimentos", True),  # forma não importa
        ("**Relatório** de atendimentos", True),
        ("Relatório de exportação em CSV", False),  # não está no documento
        ("RF-11", False),  # curto demais para ancorar uma afirmação
        (None, False),
    ],
)
def test_trecho_ancorado(trecho, ancorado):
    assert trecho_ancorado(trecho, DOC) is ancorado


def test_texto_em_pt_br():
    assert reais(56_400) == "R$ 56.400"
    assert slug_do_titulo("Tela de Exportação em CSV!") == "tela-de-exportacao-em-csv"
    assert slug_do_titulo("???") == "sem-titulo"
