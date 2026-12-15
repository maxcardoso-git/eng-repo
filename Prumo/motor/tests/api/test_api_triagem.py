"""Triagem do pedido em texto livre: a IA classifica e extrai com trecho; o código decide o rito e
monta o rascunho; nada começa sem a pessoa confirmar. E o que o web app precisa para mostrar o
rito — formulário da pergunta e linha do tempo — sem guardar regra."""

from __future__ import annotations

import re
from typing import Any

import pytest
from apoio_api import OPERADORA

from prumo_motor.exemplos import ritos_de_entrada as ex
from prumo_motor.exemplos import tela_exportacao as tela
from prumo_motor.grafos.triagem import Arquivo, Triagem, validar_triagem

TEXTO = (
    "Sou Jorge Prado, diretor de suprimentos. A Lúcia saiu da gestão do Portal de Fornecedores em "
    "outubro e precisamos que o escritório assuma o projeto, que já está rodando. A gerente agora "
    "é Ana Souza."
)
ARQUIVOS = {
    "contrato.txt": ex.CONTRATO_PORTAL,
    "aditivo.txt": ex.ADITIVO_PORTAL,
    "relatorio.txt": ex.RELATORIO_PORTAL,
}
DATAS = {
    "contrato.txt": None,
    "aditivo.txt": ("2026-07-15", "Assinado em 15/07/2026"),
    "relatorio.txt": None,
}


def triagem_gravada(pedido: str) -> dict[str, Any]:
    """O que a IA responderia: os ids dos arquivos vêm do próprio pedido."""
    ids = dict(
        (nome, i) for i, nome in re.findall(r'<arquivo id="([^"]+)" nome_arquivo="([^"]+)"', pedido)
    )
    fontes = []
    for nome_arquivo, f in ARQUIVOS.items():
        data = DATAS[nome_arquivo]
        fontes.append(
            {
                "arquivo_id": ids[nome_arquivo],
                "nome": f.nome,
                "precedencia": f.precedencia,
                "data_documento": data[0] if data else None,
                "data_trecho": data[1] if data else None,
            }
        )
    return {
        "gatilho": "Abertura ou Assunção",
        "trecho_gatilho": "precisamos que o escritório assuma o projeto, que já está rodando",
        "agentes": ["iniciacao"],
        "solucao_embutida": False,
        "nome_projeto": {"valor": "Portal de Fornecedores", "trecho": "Portal de Fornecedores"},
        "gp": {"valor": "Ana Souza", "trecho": "A gerente agora é Ana Souza"},
        "solicitante": {"valor": "Jorge Prado", "trecho": "Sou Jorge Prado, diretor"},
        "fontes": fontes,
    }


def _enviar(api, arquivos=ARQUIVOS) -> list[str]:
    ids = []
    for nome, f in arquivos.items():
        r = api.post("/fontes", files={"arquivo": (nome, f.conteudo.encode())})
        assert r.status_code == 201, r.text
        ids.append(r.json()["id"])
    return ids


def test_triagem_propoe_o_rito_de_entrada_e_o_rascunho_vai_direto_ao_rito(montar_api):
    api = montar_api(gravacoes={**ex.GRAVACOES_ASSUNCAO, "triagem": triagem_gravada})
    ids = _enviar(api)
    r = api.post("/triagem", json={"texto": TEXTO, "arquivos": ids})
    assert r.status_code == 200, r.text
    p = r.json()
    assert p["rito"] == "entrada" and p["gatilho"] == "Abertura ou Assunção"
    assert p["agente"]["nome"] == "prumo-iniciacao"
    assert p["chamada"]["no"] == "triagem" and p["chamada"]["agente"] == "prumo-orquestrador"
    e = p["entrada"]
    assert (e["projeto"], e["nome_projeto"], e["gp"], e["solicitante"]) == (
        "portal-de-fornecedores",
        "Portal de Fornecedores",
        "Ana Souza",
        "Jorge Prado",
    )
    assert e["pedido"] == TEXTO and e["prazo_lacunas"] == "2026-12-04"
    assert [f["nome"] for f in e["fontes"]] == [f.nome for f in ARQUIVOS.values()]
    assert e["fontes"][1]["data_documento"] == "2026-07-15"
    assert all(f["origem"] == f"enviado por {OPERADORA} pela web" for f in e["fontes"])
    assert p["faltando"] == [] and p["sugeridos"] == ["prazo_lacunas", "classificacao"]

    # A triagem não começa nada; a pessoa confirma o rascunho e o rito corre.
    assert api.get("/ritos").json() == []
    s = api.post("/ritos/entrada", json=e).json()
    assert s["estado"] == "aguardando" and s["projeto"] == "portal-de-fornecedores"

    # Auditoria: a triagem fica registrada com o gatilho e o rito proposto.
    triagem = next(
        i for i in api.get("/auditoria", api.auditor).json() if i["caminho"] == "/triagem"
    )
    assert triagem["detalhe"] == {"gatilho": "Abertura ou Assunção", "rito": "entrada"}


def test_trecho_que_nao_confere_volta_para_a_ia_e_o_que_nao_esta_escrito_fica_vazio(montar_api):
    def inventada(pedido: str) -> dict[str, Any]:
        t = triagem_gravada(pedido)
        return {**t, "gp": {"valor": "Carlos Lima", "trecho": "o gerente é Carlos Lima"}}

    def sem_gp(pedido: str) -> dict[str, Any]:
        return {**triagem_gravada(pedido), "gp": None}

    api = montar_api(gravacoes={"triagem": [inventada, sem_gp]})
    p = api.post("/triagem", json={"texto": TEXTO, "arquivos": _enviar(api)}).json()
    assert p["entrada"]["gp"] is None and "gerente do projeto: o pedido não diz" in p["faltando"]
    assert p["chamada"]["tentativas"] == 2
    assert "gp: o trecho citado não está" in p["chamada"]["recusas"][0][0]


def test_triagem_que_nao_sai_aponta_o_formulario_sem_triagem(montar_api):
    def inventada(pedido: str) -> dict[str, Any]:
        return {**triagem_gravada(pedido), "trecho_gatilho": "assumir já"}

    api = montar_api(gravacoes={"triagem": inventada})
    r = api.post("/triagem", json={"texto": TEXTO, "arquivos": _enviar(api)})
    assert r.status_code == 502 and "formulário sem triagem" in r.json()["detail"]
    assert any("trecho_gatilho" in x for x in r.json()["problemas"])


def test_arquivo_ilegivel_entra_no_rascunho_pedindo_o_que_sustenta(montar_api):
    api = montar_api(gravacoes={**ex.GRAVACOES_ASSUNCAO, "triagem": triagem_gravada})
    ids = _enviar(api)
    scan = api.post("/fontes", files={"arquivo": ("ata.png", b"\x89PNG\r\n\x1a\n" + b"\0" * 8)})
    p = api.post("/triagem", json={"texto": TEXTO, "arquivos": [*ids, scan.json()["id"]]}).json()
    [ilegivel] = p["entrada"]["fontes_ilegiveis"]
    assert ilegivel["nome"] == "ata.png" and ilegivel["sustenta"] is None
    assert any(x.startswith("ata.png: ilegível") for x in p["faltando"])

    # Sem dizer o que sustenta, o rito não começa; dito, o rascunho vai como está.
    e = p["entrada"]
    ilegivel["precedencia"] = "Ata assinada"
    r = api.post("/ritos/entrada", json=e)
    assert r.status_code == 422 and "sustenta" in r.text
    ilegivel["sustenta"] = "a passagem de bastão da gestão"
    s = api.post("/ritos/entrada", json=e)
    assert s.status_code == 202, s.text[:300]
    projeto = api.get("/projetos/portal-de-fornecedores").json()
    assert any(
        x["tipo"] == "fonte declarada não localizada" and "ata.png" in x["descricao"]
        for x in projeto["pendencias"]
    )


def _triagem_no_projeto(gatilho: str, trecho: str):
    def gravada(pedido: str) -> dict[str, Any]:
        return {
            "gatilho": gatilho,
            "trecho_gatilho": trecho,
            "agentes": ["custos"],
            "solucao_embutida": False,
            "solicitante": {"valor": "Paula Reis", "trecho": "Paula Reis pediu"},
            "fontes": [],
        }

    return gravada


def test_dentro_do_projeto_pedido_fora_da_base_vem_com_as_referencias_do_catalogo(montar_api):
    gravada = _triagem_no_projeto("Pedido fora da base", "só mais essa tela de exportação")
    api = montar_api(gravacoes={**tela.GRAVACOES, "triagem": gravada})
    tela.montar_projeto(api.c.bib)
    texto = "Paula Reis pediu só mais essa tela de exportação em CSV para o time de operações."
    p = api.post("/triagem", json={"texto": texto, "projeto": tela.SLUG}).json()
    assert p["rito"] == "pedido" and p["entrada"]["projeto"] == tela.SLUG
    ctx = p["entrada"]["contexto"]
    assert ctx["eap"].startswith("PLA-") and ctx["fonte_medicao"].startswith("CTL-")
    assert ctx["gp"] == tela.GP and ctx["medicao"] == {
        "vp": None,
        "va": None,
        "cr": None,
        "ont": None,
    }
    assert p["candidatos"]["eap"][0]["ref"] == ctx["eap"]
    assert any(x.startswith("medição do período") for x in p["faltando"])
    assert p["entrada"]["solicitante"] == "Paula Reis"


@pytest.mark.parametrize(
    ("gatilho", "trecho", "motivo"),
    [
        ("Incidente", "o servidor caiu de novo", "o motor ainda não roda"),
        ("Abertura ou Assunção", "o servidor caiu de novo", "rito de entrada não se repete"),
        ("nenhum", None, "Não identifiquei"),
    ],
)
def test_dentro_do_projeto_o_que_o_motor_nao_roda_e_dito(montar_api, gatilho, trecho, motivo):
    api = montar_api(gravacoes={"triagem": _triagem_no_projeto(gatilho, trecho)})
    tela.montar_projeto(api.c.bib)
    texto = "Paula Reis pediu ajuda: o servidor caiu de novo."
    p = api.post("/triagem", json={"texto": texto, "projeto": tela.SLUG}).json()
    assert p["rito"] is None and motivo in p["motivo"] and p["entrada"] is None


def test_triagem_em_projeto_que_nao_existe_e_422(montar_api):
    api = montar_api(gravacoes={"triagem": triagem_gravada})
    r = api.post("/triagem", json={"texto": TEXTO, "projeto": "nao-existe"})
    assert r.status_code == 422 and "não existe" in r.json()["problemas"][0]


def test_rascunhos_sem_triagem_nao_chamam_a_ia(montar_api):
    api = montar_api(gravacoes={})
    tela.montar_projeto(api.c.bib)
    e = api.get("/rascunhos/entrada").json()
    assert e["rito"] == "entrada" and e["gatilho"] is None and e["entrada"]["gp"] is None
    assert "fontes: sem arquivo legível, o rito não tem do que tirar evidência" in e["faltando"]
    p = api.get(f"/projetos/{tela.SLUG}/rascunho-pedido").json()
    assert p["rito"] == "pedido" and p["entrada"]["contexto"]["eap"].startswith("PLA-")
    leitor_sem_operar = api.auditor
    assert api.get("/rascunhos/entrada", leitor_sem_operar).status_code == 403


def test_validar_triagem_recusa_escritorio_como_gp_e_data_sem_trecho():
    arquivo = Arquivo("a1", "contrato.txt", ex.CONTRATO_PORTAL.conteudo)
    t = Triagem.model_validate(
        {
            "gatilho": "Abertura ou Assunção",
            "trecho_gatilho": "assuma o projeto, que já está rodando",
            "gp": {"valor": "prumo-orquestrador", "trecho": "assuma o projeto, que já"},
            "fontes": [
                {
                    "arquivo_id": "a1",
                    "nome": "Contrato",
                    "precedencia": "Contrato",
                    "data_documento": "2025-02-20",
                    "data_trecho": None,
                }
            ],
        }
    )
    problemas = validar_triagem(
        t, "Precisamos que o escritório assuma o projeto, que já está rodando.", [arquivo]
    )
    assert any("o valor 'prumo-orquestrador' não aparece" in x for x in problemas)
    assert any("a data 2025-02-20 precisa de trecho" in x for x in problemas)


# --- o que o web app precisa ------------------------------------------------------------------


def test_config_publica_diz_como_entrar_e_as_listas_do_metodo(montar_api):
    api = montar_api()
    c = api.cliente.get("/config").json()
    assert c["entra"]["escopo"].startswith("api://") and "Contrato" in c["precedencias"]
    assert "Confidencial — cliente" in c["classificacoes"]


def test_projetos_listados_e_varredura_no_painel(montar_api):
    api = montar_api()
    api.post("/ritos/entrada", json=ex.ASSUNCAO.model_dump(mode="json"))
    [p] = api.get("/projetos").json()
    assert p["slug"] == "portal-fornecedores" and p["curador"] == ex.GP
    v = api.get("/projetos/portal-fornecedores").json()["ultima_varredura"]
    assert v["gate"] == "GA" and len(v["verificacoes"]) == 9


def test_formulario_e_linha_do_tempo_da_decisao_no_ga(montar_api):
    api = montar_api()
    s = api.post("/ritos/entrada", json=ex.ASSUNCAO.model_dump(mode="json")).json()
    campos = {c["nome"]: c for c in s["formulario"]}
    assert list(campos) == ["escolha", "quem", "papel", "data_marco", "risco_aceito", "observacao"]
    assert "registrado_por" not in campos
    assert [o["rotulo"] for o in campos["escolha"]["opcoes"]] == [
        "Assumir",
        "Assumir com ressalvas",
        "Não assumir — recomendada",
    ]
    assert [(i["autor"], i["tipo"]) for i in s["linha_do_tempo"]] == [
        ("pessoa", "pedido"),
        ("escritorio", "resposta"),
    ]
    s = api.post(f"/ritos/{s['id']}/respostas", json=ex.DECISAO_GA).json()
    assert s["formulario"] == []
    assert [i["tipo"] for i in s["linha_do_tempo"]] == ["pedido", "resposta", "decisao", "resposta"]
    decisao = s["linha_do_tempo"][2]
    assert decisao["nome"] == "Jorge Prado" and f"Registrada por {OPERADORA}." in decisao["texto"]
    assert "**Data do marco:** 2026-12-01" in decisao["texto"]


def test_formulario_da_estimativa_no_pedido_fora_da_base(montar_api):
    api = montar_api(gravacoes=tela.GRAVACOES)
    refs = tela.montar_projeto(api.c.bib)
    corpo = {
        "projeto": tela.SLUG,
        "pedido": tela.PEDIDO,
        "solicitante": tela.SOLICITANTE,
        "contexto": tela.contexto(refs).model_dump(mode="json"),
    }
    s = api.post("/ritos/pedido", json=corpo).json()
    assert s["aguardando"] == "estimativa"
    assert [c["nome"] for c in s["formulario"]] == ["valor", "base", "quem"]
    assert s["linha_do_tempo"][-1]["autor"] == "escritorio"  # a moldura sem estimativa
    s = api.post(f"/ritos/{s['id']}/respostas", json=tela.ESTIMATIVA.model_dump(mode="json")).json()
    assert s["aguardando"] == "decisao"
    assert [c["nome"] for c in s["formulario"]][:3] == ["escolha", "quem", "papel"]
    assert "**Estimativa:** R$" in s["linha_do_tempo"][1]["texto"]


class _MotorQueFalha:
    modelo = "falha"

    def __init__(self, erro: Exception) -> None:
        self.erro = erro

    def chamar(self, no, contexto, pedido, esquema):
        raise self.erro


def test_sem_chave_da_ia_a_triagem_diz_o_motivo_e_aponta_o_formulario(montar_api, monkeypatch):
    from prumo_motor.api.config import MotorPreguicoso

    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    api = montar_api(motor=MotorPreguicoso())
    r = api.post("/triagem", json={"texto": TEXTO})
    assert r.status_code == 503
    assert "formulário sem triagem" in r.json()["detail"]
    assert "ANTHROPIC_API_KEY" in r.json()["problemas"][0]
    # o formulário sem triagem continua de pé
    assert api.get("/rascunhos/entrada").status_code == 200


def test_ia_fora_do_ar_na_triagem_vira_502_com_o_motivo(montar_api):
    import anthropic
    import httpx

    erro = anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com"))
    api = montar_api(motor=_MotorQueFalha(erro))
    r = api.post("/triagem", json={"texto": TEXTO})
    assert r.status_code == 502 and "APIConnectionError" in r.json()["problemas"][0]
