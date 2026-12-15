"""Calibração do G1 como dado: sem ela valem os defaults — e o veredito diz que são defaults; com
ela, painel, faróis, G3 e avisos usam os limiares do projeto, com a fonte."""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from prumo_motor.api.config import Config
from prumo_motor.api.registro import CalibracaoRegistrada
from prumo_motor.dominio.limiares import Limiares, limiares_de
from prumo_motor.exemplos import tela_exportacao as tela

# HOJE dos testes: 20/11/2026


@pytest.fixture
def api(montar_api):
    a = montar_api(gravacoes=tela.GRAVACOES)
    a.refs = tela.montar_projeto(a.c.bib)  # registro de riscos e linha de base aprovados
    return a


def _calibrar(api, **troca):
    corpo = {
        "valores": {"idc_atencao": 0.97, "idc_bloqueio": 0.93, "periodos_sustentado": 2},
        "cadencia_dias": 14,
        "vigente_desde": "2026-08-01",
        "fonte": api.refs["registro_riscos"],
        "motivo": "calibrado com o patrocinador no G1: contrato de preço fixo, margem curta",
        **troca,
    }
    return api.post(f"/projetos/{tela.SLUG}/calibracao", json=corpo)


def _medir(api, corte, vp, va, cr):
    r = api.post(
        f"/projetos/{tela.SLUG}/medicoes",
        json={
            "data_corte": corte,
            "vp": vp,
            "va": va,
            "cr": cr,
            "ont": 2_000_000,
            "fonte": api.refs["status"],
            "formula_ent": "DESEMPENHO_ATUAL",
            "justificativa_ent": "desempenho dos últimos períodos deve continuar",
        },
    )
    assert r.status_code == 201, r.text


def _painel(api):
    return next(x for x in api.get("/painel").json()["projetos"] if x["slug"] == tela.SLUG)


def test_sem_calibracao_os_defaults_e_a_declaracao_diz(api):
    p = _painel(api)
    assert p["calibracao"] is None and p["cadencia_dias"] == 30
    assert p["declaracao_limiares"] == "Limiares: defaults do framework"
    assert p["limiares"]["idc_bloqueio"] == 0.9


def test_calibrado_muda_o_farol_e_declara_a_fonte(api):
    _medir(api, "2026-10-31", 600_000, 570_000, 600_000)  # IDC 0,95
    assert _painel(api)["farol"]["custo"] == "verde"  # default: atenção 0,95
    r = _calibrar(api)
    assert r.status_code == 201, r.text
    p = _painel(api)
    assert p["farol"]["custo"] == "amarelo"  # calibrado: atenção 0,97
    assert p["limiares"]["idc_atencao"] == 0.97 and p["cadencia_dias"] == 14
    assert "parcialmente calibrados" in p["declaracao_limiares"]
    lista = api.get(f"/projetos/{tela.SLUG}/calibracao").json()
    assert lista["atual"]["versao"] == 1 and lista["defaults"]["idc_atencao"] == 0.95


@pytest.mark.parametrize(
    "troca, trecho",
    [
        ({"valores": {"idc_atencao": 0.9, "idc_bloqueio": 0.92}}, "abaixo da atenção"),
        ({"valores": {"inventado": 1}}, "desconhecido"),
        ({"valores": {"tolerancia_custo": 0.9}}, "fora de"),
        ({"valores": {"periodos_sustentado": 2.5}}, "inteiro"),
        ({"fonte": "CTL-001 v1"}, "não é ata"),
        ({"vigente_desde": "2027-01-01"}, "no futuro"),
        ({"valores": {}, "cadencia_dias": None}, "o que muda"),
        ({"cadencia_dias": 200}, "cadencia_dias"),
    ],
)
def test_calibracao_incoerente_volta_com_o_problema(api, troca, trecho):
    r = _calibrar(api, **troca)
    assert r.status_code == 422 and trecho in r.text, r.text


def test_fonte_nao_aprovada_nao_vale(montar_api):
    api = montar_api(gravacoes=tela.GRAVACOES)
    api.refs = tela.montar_projeto(api.c.bib, aprovar=False)
    r = _calibrar(api)
    assert r.status_code == 422 and "não está aprovado" in r.text


def test_g3_usa_os_limiares_do_projeto_na_data_de_corte(api):
    assert _calibrar(api).status_code == 201
    _medir(api, "2026-10-31", 600_000, 552_000, 600_000)  # IDC 0,92
    _medir(api, "2026-11-15", 800_000, 736_000, 800_000)  # IDC 0,92
    r = api.post(
        "/ritos/controle",
        json={"projeto": tela.SLUG, "data_corte": "2026-11-15", "gp": tela.GP, "alcada": "CCB"},
    )
    g = api.get(f"/ritos/{r.json()['id']}", params={"completo": True}).json()["estado_do_grafo"]
    custo = next(d for d in g["avaliacao"]["dimensoes"] if d["dimensao"] == "Custo")
    # com os defaults (0,90 · 3 períodos) seria atenção; calibrado (0,93 · 2) é bloqueio
    assert custo["farol"] == "vermelho"
    assert "parcialmente calibrados" in g["limiares"]
    assert "parcialmente calibrados" in g["avaliacao"]["declaracao_limiares"]


def test_aviso_de_status_segue_a_cadencia_calibrada(api):
    assert _calibrar(api).status_code == 201
    _medir(api, "2026-10-15", 400_000, 380_000, 400_000)
    avisos = [a for a in api.get("/avisos").json()["avisos"] if a["projeto"] == tela.SLUG]
    assert any(a["titulo"] == "Sem medição na cadência de 14 dias" for a in avisos)


def test_limiares_de_aplica_so_o_calibrado():
    lim = limiares_de({"valores": {"idc_bloqueio": 0.93}, "fonte": "GOV-001 v1"})
    assert lim.idc_bloqueio.valor == 0.93 and lim.idc_atencao == Limiares().idc_atencao
    assert lim.calibrados() == ["idc_bloqueio"]
    assert limiares_de(None).declaracao() == "Limiares: defaults do framework"


@pytest.mark.parametrize("sql", ["UPDATE calibracao SET versao = 9", "DELETE FROM calibracao"])
def test_calibracao_nao_se_reescreve_nem_pelo_banco(montar_api, url_postgres, postgres_limpo, sql):
    api = montar_api(config=Config(url_banco=url_postgres))
    api.c.registro.gravar_calibracao(
        CalibracaoRegistrada(
            projeto=tela.SLUG,
            versao=1,
            valores={"idc_bloqueio": 0.93},
            vigente_desde=date(2026, 8, 1),
            fonte="GOV-001 v1",
            motivo="calibrado no G1",
            registrado_por="Ana",
            registrado_em=api.c.agora(),
        )
    )
    with pytest.raises(DBAPIError, match="prumo:"), api.c.registro._engine.begin() as c:
        c.execute(text(sql))
