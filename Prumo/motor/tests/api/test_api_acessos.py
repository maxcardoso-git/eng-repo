"""Acessos pela tela: só quem administra cria, lista e revoga tokens; o token aparece uma vez e
fora do cache; quem cria é quem está logado; ninguém revoga o próprio token; a auditoria guarda o
prefixo, nunca o token."""

from __future__ import annotations

import pytest

from prumo_motor.api.autenticacao import criar_token


@pytest.fixture
def api(montar_api):
    a = montar_api()
    a.admin = criar_token(
        a.c.registro, "Max Cardoso", "pessoa", ["administrar"], "teste", a.c.agora()
    )
    return a


def _criar(api, **corpo):
    base = {"nome": "Paula Reis", "tipo": "pessoa", "escopos": ["ler"]}
    return api.post("/admin/acessos", api.admin, json={**base, **corpo})


def test_criar_mostra_o_token_uma_vez_e_ele_vale_com_os_escopos_dados(api):
    r = _criar(api, escopos=["ler", "operar"])
    assert r.status_code == 201, r.text
    assert r.headers["cache-control"] == "no-store"
    novo = r.json()
    token = novo["token"]
    assert token.startswith("prumo_") and novo["prefixo"] == token[:14]
    assert novo["escopos"] == ["ler", "operar"] and novo["criado_por"] == "Max Cardoso"
    assert api.get("/eu", token).json()["nome"] == "Paula Reis"
    assert api.get("/painel", token).status_code == 200
    assert api.get("/admin/acessos", token).status_code == 403

    lista = api.get("/admin/acessos", api.admin)
    assert token not in lista.text and "hash" not in lista.text
    paula = next(x for x in lista.json()["acessos"] if x["prefixo"] == novo["prefixo"])
    assert paula["ativo"] and not paula["voce"]
    eu = next(x for x in lista.json()["acessos"] if x["nome"] == "Max Cardoso")
    assert eu["voce"]
    assert set(lista.json()["escopos"]) == {"ler", "operar", "auditar", "administrar"}


def test_servico_leva_qualquer_nome_e_pessoa_leva_nome_de_pessoa(api):
    assert _criar(api, nome="Integração Teams", tipo="servico").status_code == 201
    r = _criar(api, nome="eu")
    assert r.status_code == 422 and "não nomeia uma pessoa" in r.text


@pytest.mark.parametrize(
    ("corpo", "trecho"),
    [
        ({"escopos": []}, "escopos"),
        ({"escopos": ["tudo"]}, "escopos"),
        ({"tipo": "robo"}, "tipo"),
        ({"nome": ""}, "nome"),
        ({"criado_por": "Outra Pessoa"}, "criado_por"),  # quem cria é quem está logado
    ],
)
def test_acesso_incoerente_volta_com_o_problema(api, corpo, trecho):
    r = _criar(api, **corpo)
    assert r.status_code == 422 and trecho in r.text, r.text


def test_revogar_tira_o_acesso_e_nao_se_repete(api):
    novo = _criar(api).json()
    r = api.post(f"/admin/acessos/{novo['prefixo']}/revogar", api.admin)
    assert r.status_code == 200 and not r.json()["ativo"] and r.json()["revogado_em"]
    assert api.get("/eu", novo["token"]).status_code == 401
    assert api.post(f"/admin/acessos/{novo['prefixo']}/revogar", api.admin).status_code == 409
    assert api.post("/admin/acessos/prumo_naoexiste/revogar", api.admin).status_code == 404


def test_ninguem_revoga_o_proprio_token(api):
    r = api.post(f"/admin/acessos/{api.admin[:14]}/revogar", api.admin)
    assert r.status_code == 422 and "token desta sessão" in r.text
    assert api.get("/eu", api.admin).status_code == 200


def test_acessos_pedem_administrar(api):
    assert api.get("/admin/acessos").status_code == 403  # operadora: ler e operar
    assert api.post("/admin/acessos", json={}).status_code == 403
    assert api.post(f"/admin/acessos/{api.token[:14]}/revogar").status_code == 403
    assert api.get("/eu", api.token).status_code == 200


def test_auditoria_guarda_o_prefixo_nunca_o_token(api):
    novo = _criar(api).json()
    api.post(f"/admin/acessos/{novo['prefixo']}/revogar", api.admin)
    auditor = criar_token(api.c.registro, "Ana Auditora", "pessoa", ["auditar"], "t", api.c.agora())
    r = api.get("/auditoria", auditor)
    assert novo["token"] not in r.text
    itens = [i for i in r.json() if i["caminho"].startswith("/admin/acessos")]
    assert [i["status"] for i in itens] == [201, 200]
    assert all(i["detalhe"]["acesso"] == novo["prefixo"] for i in itens)
    assert itens[0]["nome"] == "Max Cardoso"
