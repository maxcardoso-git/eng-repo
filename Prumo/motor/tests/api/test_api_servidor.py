"""O servidor que o time acessa: web app em `/`, API em `/api`, cabeçalhos de segurança no web."""

from __future__ import annotations

import pytest
from apoio_api import HOJE
from fastapi.testclient import TestClient

from prumo_motor.api.autenticacao import criar_token
from prumo_motor.api.config import Config, montar
from prumo_motor.api.execucao import Sincrono
from prumo_motor.api.servidor import criar_servidor, pasta_do_web
from prumo_motor.ia.gravado import MotorGravado


@pytest.fixture
def web(tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<!doctype html><div id=raiz></div>")
    (tmp_path / "assets" / "app-123.js").write_text("console.log(1)")
    (tmp_path / "favicon.svg").write_text("<svg/>")
    return tmp_path


@pytest.fixture
def servidor(web):
    c = montar(Config(), motor=MotorGravado({}), executor=Sincrono(), hoje=lambda: HOJE)
    token = criar_token(c.registro, "Mariana Costa", "pessoa", ["ler"], "teste", c.agora())
    with TestClient(criar_servidor(c, web)) as cliente:
        yield cliente, token


def test_rotas_do_navegador_devolvem_o_web_app_com_cabecalhos(servidor):
    cliente, _ = servidor
    for caminho in ("/", "/projetos/portal-fornecedores", "/ritos/abc"):
        r = cliente.get(caminho)
        assert r.status_code == 200 and "id=raiz" in r.text
        assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
        assert r.headers["x-content-type-options"] == "nosniff"
        assert r.headers["cache-control"] == "no-cache"
    assert cliente.get("/assets/app-123.js").text == "console.log(1)"
    assert cliente.get("/favicon.svg").text == "<svg/>"


def test_api_responde_em_api_e_nao_cai_no_web_app(servidor):
    cliente, token = servidor
    r = cliente.get("/api/eu", headers={"Authorization": f"Bearer {token}"})
    assert r.json()["nome"] == "Mariana Costa" and "content-security-policy" not in r.headers
    assert cliente.get("/api/nao-existe").status_code == 404
    assert cliente.get("/api/projetos").status_code == 401
    assert cliente.get("/api/config").json()["entra"] is None


def test_caminho_que_sai_da_pasta_do_build_nao_e_servido(servidor):
    cliente, _ = servidor
    r = cliente.get("/..%2F..%2Fetc%2Fpasswd")
    assert r.status_code == 200 and "id=raiz" in r.text


def test_sem_build_sobe_so_a_api(tmp_path):
    assert pasta_do_web(str(tmp_path)) is None
    c = montar(Config(), motor=MotorGravado({}), executor=Sincrono())
    with TestClient(criar_servidor(c, None)) as cliente:
        assert cliente.get("/api/saude").json() == {"ok": True}
        assert cliente.get("/").status_code == 404
