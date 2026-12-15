"""O assistente: responde sobre os projetos com o que as ferramentas trazem; os gráficos são
montados com os dados registrados; todo valor que exige fonte é conferido contra o consultado; a
resposta sai em streaming (SSE) e pede só `ler`."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from prumo_motor.api.assistente import FERRAMENTAS, SISTEMA
from prumo_motor.api.semente import semear_indicadores
from prumo_motor.exemplos import tela_exportacao as tela
from prumo_motor.ia.conversa import ConversaClaude, ConversaGravada, ConversaPreguicosa


@pytest.fixture
def api(montar_api):
    a = montar_api(gravacoes=tela.GRAVACOES)
    tela.montar_projeto(a.c.bib)
    semear_indicadores(a.c.bib, a.c.registro)
    return a


def _perguntar(api, voltas, texto="Como está o portfólio?", **extra):
    api.c.conversa = ConversaGravada(voltas)
    corpo = {"mensagens": [{"papel": "usuario", "texto": texto}], **extra}
    r = api.post("/assistente", json=corpo)
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("text/event-stream")
    eventos = [json.loads(x[6:]) for x in r.text.split("\n\n") if x.startswith("data: ")]
    return eventos


def _texto(eventos) -> str:
    return "".join(e["texto"] for e in eventos if e["tipo"] == "texto")


def test_consulta_mostra_o_grafico_e_cita_as_fontes(api):
    resposta = (
        "A VNT somada do portfólio é −R$ 377 mil, e o "
        "[Portal do Cliente](/painel?foco=portal-cliente) responde por −R$ 324 mil."
    )
    eventos = _perguntar(
        api,
        [
            [
                {"ferramenta": "portfolio"},
                {"ferramenta": "grafico", "entrada": {"tipo": "vnt_portfolio"}},
            ],
            [resposta],
        ],
    )
    tipos = [e["tipo"] for e in eventos]
    assert tipos[0] == "inicio" and tipos[-1] == "fim"
    assert tipos.index("consulta") < tipos.index("grafico") < tipos.index("texto")
    assert [e["rotulo"] for e in eventos if e["tipo"] == "consulta"] == [
        "Lendo o painel do portfólio",
        "Montando o gráfico",
    ]
    g = next(e["grafico"] for e in eventos if e["tipo"] == "grafico")
    assert g["tipo"] == "vnt_portfolio" and g["id"] == "g1"
    assert {x["nome"] for x in g["dados"]["itens"]} == {
        "CRM de Vendas",
        "Migração do ERP",
        "Portal do Cliente",
    }
    assert _texto(eventos) == resposta
    fim = eventos[-1]
    assert fim["sem_fonte"] == []  # os dois valores vieram do portfólio
    assert {"rotulo": "Painel de indicadores", "link": "/painel"} in fim["fontes"]


def test_valor_que_nao_veio_das_ferramentas_fica_a_validar(api):
    eventos = _perguntar(
        api,
        [[{"ferramenta": "portfolio"}], ["O portfólio vale R$ 9,9 mi e 87% está entregue."]],
    )
    assert eventos[-1]["sem_fonte"] == ["R$ 9,9 mi", "87%"]


def test_numero_que_a_pessoa_escreveu_pode_voltar(api):
    eventos = _perguntar(
        api,
        [["Com orçamento de R$ 50 mil, não há registro que compare."]],
        texto="Cabe um aditivo de R$ 50 mil?",
    )
    assert eventos[-1]["sem_fonte"] == []


def test_o_modelo_recebe_resultado_e_erro_das_ferramentas(api):
    eventos = _perguntar(
        api,
        [
            [
                {"ferramenta": "projeto", "entrada": {"projeto": "Migração do ERP"}},
                {"ferramenta": "riscos", "entrada": {"projeto": "projeto-que-nao-existe"}},
                {"ferramenta": "grafico", "entrada": {"tipo": "curva_s"}},
            ],
            ["Pronto."],
        ],
    )
    conversa: ConversaGravada = api.c.conversa
    resultados = conversa.recebidos[1]["mensagens"][-1]["content"]
    assert [r.get("is_error", False) for r in resultados] == [False, True, True]
    detalhe = json.loads(resultados[0]["content"])
    assert detalhe["nome"] == "Migração do ERP" and detalhe["ultima_medicao"]["fonte"]["ref"]
    assert "os projetos são" in resultados[1]["content"]
    assert "pede o projeto" in resultados[2]["content"]
    assert not any(e["tipo"] == "grafico" for e in eventos)


def test_contexto_tem_a_data_quem_pergunta_e_o_projeto_da_tela(api):
    _perguntar(api, [["Ok."]], projeto="migracao-erp")
    sistema = api.c.conversa.recebidos[0]["sistema"]
    assert sistema[0]["text"] == SISTEMA and sistema[0]["cache_control"] == {"type": "ephemeral"}
    assert "cache_control" not in sistema[1]  # o que muda fica depois do cache
    assert "Hoje: 20/11/2026" in sistema[1]["text"]
    assert "tela do projeto migracao-erp" in sistema[1]["text"]


def test_historico_vai_como_conversa(api):
    api.c.conversa = ConversaGravada([["Sim."]])
    corpo = {
        "mensagens": [
            {"papel": "usuario", "texto": "Como está o CRM?"},
            {"papel": "assistente", "texto": "No verde."},
            {"papel": "usuario", "texto": "E o prazo?"},
        ]
    }
    assert api.post("/assistente", json=corpo).status_code == 200
    msgs = api.c.conversa.recebidos[0]["mensagens"]
    assert [m["role"] for m in msgs] == ["user", "assistant", "user"]


def test_limite_de_voltas(api):
    eventos = _perguntar(api, [[{"ferramenta": "avisos"}]] * 8)
    assert "limite de etapas" in _texto(eventos)


@pytest.mark.parametrize(
    "mensagens",
    [[], [{"papel": "assistente", "texto": "oi"}], [{"papel": "usuario", "texto": ""}]],
)
def test_pergunta_invalida_volta_422(api, mensagens):
    assert api.post("/assistente", json={"mensagens": mensagens}).status_code == 422


def test_pede_ler(api):
    corpo = {"mensagens": [{"papel": "usuario", "texto": "oi"}]}
    assert api.post("/assistente", api.auditor, json=corpo).status_code == 403


def test_sem_chave_da_ia_o_erro_vem_no_fluxo(api, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    api.c.conversa = ConversaPreguicosa()
    r = api.post("/assistente", json={"mensagens": [{"papel": "usuario", "texto": "oi"}]})
    eventos = [json.loads(x[6:]) for x in r.text.split("\n\n") if x.startswith("data: ")]
    assert eventos[-1] == {
        "tipo": "erro",
        "mensagem": "a IA não está configurada neste servidor — fale com quem administra o Prumo",
    }


def test_ferramentas_estaveis_para_o_cache():
    nomes = [f["name"] for f in FERRAMENTAS]
    assert nomes == [
        "portfolio",
        "projeto",
        "medicoes",
        "riscos",
        "avisos",
        "buscar",
        "documento",
        "grafico",
    ]


# --- o adaptador Claude, com um cliente falso ---------------------------------------------------


class _Bloco(SimpleNamespace):
    def model_dump(self, **_):
        return {k: v for k, v in vars(self).items() if v is not None}


class _Fluxo:
    def __init__(self, recebido):
        self.recebido = recebido

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def __iter__(self):
        for t in ("Olá, ", "portfólio."):
            yield SimpleNamespace(
                type="content_block_delta", delta=SimpleNamespace(type="text_delta", text=t)
            )

    def get_final_message(self):
        return SimpleNamespace(
            content=[_Bloco(type="text", text="Olá, portfólio.")],
            stop_reason="end_turn",
            usage=SimpleNamespace(
                input_tokens=10,
                output_tokens=5,
                cache_read_input_tokens=900,
                cache_creation_input_tokens=0,
            ),
        )


def test_conversa_claude_pede_streaming_com_cache_e_esforco_medio():
    recebido: dict = {}

    def stream(**kw):
        recebido.update(kw)
        return _Fluxo(kw)

    cliente = SimpleNamespace(messages=SimpleNamespace(stream=stream))
    conversa = ConversaClaude(cliente=cliente, modelo="modelo-x")
    gen = conversa.turno([{"type": "text", "text": "s"}], [{"role": "user", "content": "oi"}], [])
    pedacos = []
    while True:
        try:
            pedacos.append(next(gen))
        except StopIteration as fim:
            turno = fim.value
            break
    assert pedacos == ["Olá, ", "portfólio."]
    assert (
        turno.blocos == [{"type": "text", "text": "Olá, portfólio."}] and turno.parada == "end_turn"
    )
    assert turno.uso["cache_lido"] == 900
    assert recebido["model"] == "modelo-x" and recebido["thinking"] == {"type": "adaptive"}
    assert recebido["output_config"] == {"effort": "medium"}
    assert recebido["cache_control"] == {"type": "ephemeral"}
