"""Avisos e conformidade: o que pede ação sai do registro (status atrasado, gatilho do G3, marco
contratual, riscos altos sem resposta, reserva à frente do avanço) e a conformidade diz quem segue
o método — linha de base, status do mês, ciclo na cadência, varredura, riscos, marcos."""

from __future__ import annotations

import pytest

from prumo_motor.api.semente import semear_indicadores
from prumo_motor.exemplos import tela_exportacao as tela

# HOJE dos testes: 20/11/2026 — o último mês fechado é outubro


@pytest.fixture
def api(montar_api):
    a = montar_api(gravacoes=tela.GRAVACOES)
    a.refs = tela.montar_projeto(a.c.bib)
    return a


def _base(api, contingencia=None):
    r = api.post(
        f"/projetos/{tela.SLUG}/linha-de-base",
        json={
            "ont": 2_000_000,
            "contingencia": contingencia,
            "vigente_desde": "2026-08-01",
            "fonte": api.refs["linha_de_base"],
            "motivo": "linha de base aprovada no G1",
        },
    )
    assert r.status_code == 201, r.text


def _medir(api, corte, vp, va, cr):
    r = api.post(
        f"/projetos/{tela.SLUG}/medicoes",
        json={
            "data_corte": corte,
            "vp": vp,
            "va": va,
            "cr": cr,
            "fonte": api.refs["status"],
            "formula_ent": "DESEMPENHO_ATUAL",
            "justificativa_ent": "desvio sistêmico em três períodos",
        },
    )
    assert r.status_code == 201, r.text


def _avisos(api, slug=tela.SLUG):
    return [a for a in api.get("/avisos").json()["avisos"] if a["projeto"] == slug]


def test_status_atrasado_e_gatilho_do_g3(api):
    _base(api)
    _medir(api, "2026-09-30", 400_000, 352_000, 400_000)
    tipos = {a["tipo"]: a for a in _avisos(api)}
    assert tipos["status"]["titulo"] == "Sem medição de 10/2026"
    _medir(api, "2026-10-31", 600_000, 522_000, 600_000)
    _medir(api, "2026-11-15", 800_000, 680_000, 790_000)
    tipos = {a["tipo"]: a for a in _avisos(api)}
    assert "status" not in tipos
    assert tipos["g3"]["gravidade"] == "vermelho" and "ciclo de controle" in tipos["g3"]["detalhe"]


def test_marco_contratual_vencido_e_riscos_e_reserva(api):
    _base(api, contingencia=300_000)
    _medir(api, "2026-11-15", 800_000, 680_000, 790_000)
    api.post(
        f"/projetos/{tela.SLUG}/marcos",
        json={
            "codigo": "M-02",
            "nome": "Onda 1 em produção",
            "contratual": True,
            "data_base": "2026-11-01",
            "data_corte": "2026-08-01",
            "fonte": api.refs["eap"],
        },
    )
    for codigo, p, i in (("R-07", 4, 4), ("R-18", 3, 4)):
        api.post(
            f"/projetos/{tela.SLUG}/riscos",
            json={
                "codigo": codigo,
                "descricao": f"risco {codigo} do exemplo",
                "nota_p": p,
                "nota_i": i,
                "dono": "Bruno Alves",
                "data": "2026-11-15",
                "fonte": api.refs["registro_riscos"],
            },
        )
    api.post(
        f"/projetos/{tela.SLUG}/reserva",
        json={
            "data": "2026-11-10",
            "valor": 180_000,
            "tipo": "contingencia",
            "risco": "R-07",
            "justificativa": "retrabalho da integração",
            "fonte": api.refs["status"],
        },
    )
    tipos = {a["tipo"]: a for a in _avisos(api)}
    assert tipos["marco"]["gravidade"] == "vermelho" and "M-02" in tipos["marco"]["titulo"]
    assert tipos["risco"]["gravidade"] == "vermelho" and "R-07, R-18" in tipos["risco"]["detalhe"]
    assert tipos["reserva"]["titulo"] == "Reserva 26 p.p. à frente do avanço"
    ordem = [a["gravidade"] for a in api.get("/avisos").json()["avisos"]]
    assert ordem == sorted(ordem, key=lambda g: g != "vermelho")


def test_conformidade_do_portfolio(api):
    semear_indicadores(api.c.bib, api.c.registro)
    r = api.get("/avisos").json()
    conf = {x["slug"]: x["criterios"] for x in r["conformidade"]}
    assert conf["crm-vendas"]["linha_de_base"]["ok"] and conf["crm-vendas"]["marcos"]["ok"]
    assert not conf["crm-vendas"]["ciclo_g3"]["ok"] and not conf["crm-vendas"]["riscos"]["ok"]
    assert conf[tela.SLUG]["riscos"]["ok"]  # reavaliados pela semente
    assert r["resumo"]["linha_de_base"] == 1.0 and r["resumo"]["ciclo_g3"] == 0.0
    api.post(
        "/ritos/controle",
        json={
            "projeto": "crm-vendas",
            "data_corte": "2026-10-31",
            "gp": "Rafael Moura",
            "alcada": "CCB",
        },
    )
    conf = {x["slug"]: x["criterios"] for x in api.get("/avisos").json()["conformidade"]}
    assert conf["crm-vendas"]["ciclo_g3"]["ok"]
    assert conf["crm-vendas"]["varredura"]["nota"].startswith("20/11/2026")


def test_avisos_pedem_ler(api):
    assert api.get("/avisos", api.auditor).status_code == 403
