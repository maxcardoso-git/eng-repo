"""Quem chama: token da API ou Entra ID; o que pode, por escopo; o que fica na auditoria."""

from __future__ import annotations

import io
import time

import pytest
from apoio_api import CLIENTE, OPERADORA, TENANT, token_entra
from cryptography.hazmat.primitives.asymmetric import rsa

from prumo_motor.api import tokens
from prumo_motor.api.autenticacao import criar_token, hash_token
from prumo_motor.api.config import Config
from prumo_motor.api.registro import RegistroMemoria


def test_saude_responde_sem_credencial(montar_api):
    api = montar_api()
    assert api.cliente.get("/saude").json() == {"ok": True}


def test_token_da_api_identifica_e_limita_por_escopo(montar_api):
    api = montar_api()
    eu = api.get("/eu").json()
    assert eu["nome"] == OPERADORA and eu["origem"] == "token" and eu["tipo"] == "pessoa"
    assert eu["escopos"] == ["ler", "operar"] and eu["id"].startswith("token:prumo_")
    # O token não fica guardado: só o hash.
    [t] = [x for x in api.c.registro.tokens() if x.nome == OPERADORA]
    assert t.hash == hash_token(api.token) and api.token not in repr(t)

    r = api.get("/auditoria")
    assert r.status_code == 403 and "auditar" in r.json()["detail"]


@pytest.mark.parametrize(
    ("cabecalho", "motivo"),
    [
        (None, "falta o cabeçalho"),
        ("Basic abc", "falta o cabeçalho"),
        ("Bearer prumo_naoexiste", "desconhecido ou revogado"),
    ],
)
def test_sem_credencial_valida_e_401_e_fica_na_auditoria(montar_api, cabecalho, motivo):
    api = montar_api()
    headers = {"Authorization": cabecalho} if cabecalho else {}
    r = api.cliente.get("/ritos", headers=headers)
    assert r.status_code == 401 and motivo in r.json()["detail"]
    assert r.headers["www-authenticate"] == "Bearer"
    [item] = api.get("/auditoria", api.auditor).json()
    assert item["status"] == 401 and item["metodo"] == "GET" and item["caminho"] == "/ritos"
    assert item["principal"] is None and motivo in item["detalhe"]["motivo"]


def test_token_revogado_deixa_de_valer(montar_api):
    api = montar_api()
    prefixo = api.token[:14]
    assert api.c.registro.revogar_token(prefixo, api.c.agora())
    assert api.get("/eu").status_code == 401
    assert not api.c.registro.revogar_token(prefixo, api.c.agora())  # revoga-se uma vez


def test_acesso_negado_por_escopo_fica_na_auditoria(montar_api):
    api = montar_api()
    leitor = criar_token(api.c.registro, "Leitor", "servico", ["ler"], "teste", api.c.agora())
    r = api.post("/ritos/x/repetir", leitor)
    assert r.status_code == 403
    [item] = api.get("/auditoria", api.auditor).json()
    assert item["status"] == 403 and item["nome"] == "Leitor" and item["origem"] == "token"
    assert item["detalhe"] == {"motivo": "falta o escopo operar"}


# --- Entra ID -------------------------------------------------------------------------------


def test_entra_id_identifica_a_pessoa_e_os_papeis_dao_os_escopos(montar_api):
    api = montar_api()
    eu = api.get("/eu", token_entra()).json()
    assert eu["nome"] == "Jorge Prado" and eu["origem"] == "entra" and eu["tipo"] == "pessoa"
    assert eu["escopos"] == ["ler", "operar"]
    assert eu["id"] == "entra:0f0f0f0f-aaaa-bbbb-cccc-000000000001"

    sem_papel = token_entra(roles=None)
    assert api.get("/eu", sem_papel).json()["escopos"] == ["ler"]
    assert api.post("/ritos/x/repetir", sem_papel).status_code == 403
    auditor = token_entra(roles=["Prumo.Auditar"])
    assert api.get("/auditoria", auditor).status_code == 200
    # Público com o URI do aplicativo também vale (é o mesmo aplicativo).
    assert api.get("/eu", token_entra(aud=f"api://{CLIENTE}")).status_code == 200


@pytest.mark.parametrize(
    ("muda", "motivo"),
    [
        ({"aud": "outro-aplicativo"}, "Audience"),
        ({"iss": "https://sts.windows.net/x/"}, "issuer"),
        ({"exp": int(time.time()) - 3600}, "expired"),
        ({"oid": None}, "oid"),
        ({"tid": "99999999-0000-0000-0000-000000000000"}, "outro tenant"),
    ],
)
def test_token_do_entra_que_nao_confere_e_recusado(montar_api, muda, motivo):
    api = montar_api()
    r = api.get("/eu", token_entra(**muda))
    assert r.status_code == 401 and motivo.lower() in r.json()["detail"].lower()


def test_token_do_entra_assinado_por_outra_chave_e_recusado(montar_api):
    api = montar_api()
    outra = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    r = api.get("/eu", token_entra(chave=outra))
    assert r.status_code == 401 and "signature" in r.json()["detail"].lower()


def test_sem_entra_configurado_so_token_da_api_entra(montar_api):
    api = montar_api(config=Config())
    assert api.get("/eu").status_code == 200
    r = api.get("/eu", token_entra())
    assert r.status_code == 401 and "Entra ID não configurado" in r.json()["detail"]


def test_entra_pela_metade_nao_sobe():
    with pytest.raises(ValueError, match="vão juntas"):
        Config.do_ambiente({"PRUMO_ENTRA_TENANT": TENANT})


# --- linha de comando dos tokens ------------------------------------------------------------


def test_linha_de_comando_cria_lista_e_revoga():
    registro, saida = RegistroMemoria(), io.StringIO()
    args = ["criar", "--nome", "Integração Slack", "--tipo", "servico"]
    assert tokens.executar(registro, [*args, "--escopos", "ler,operar", "--por", "Max"], saida) == 0
    token = saida.getvalue().strip()
    assert token.startswith("prumo_") and registro.token(hash_token(token)) is not None

    saida = io.StringIO()
    tokens.executar(registro, ["listar"], saida)
    assert token[:14] in saida.getvalue() and token not in saida.getvalue()
    assert "ler,operar" in saida.getvalue() and "ativo" in saida.getvalue()

    assert tokens.executar(registro, ["revogar", token[:14]], io.StringIO()) == 0
    assert tokens.executar(registro, ["revogar", token[:14]], io.StringIO()) == 1
    ruim = [*args, "--escopos", "tudo", "--por", "Max"]
    assert tokens.executar(registro, ruim, io.StringIO()) == 2
