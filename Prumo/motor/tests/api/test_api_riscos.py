"""Riscos e reserva vivos: o registro de riscos como dado (a última reavaliação vale),
materializado vira questão, resposta tem dono, a reserva se compara ao avanço — e o G3 lê o que
está registrado."""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from prumo_motor.api.config import Config
from prumo_motor.api.registro import MovimentoReserva, RiscoRegistrado
from prumo_motor.exemplos import tela_exportacao as tela

R07 = {
    "codigo": "R-07",
    "descricao": "API de faturamento instável → retrabalho na integração → atraso da onda 2",
    "nota_p": 4,
    "nota_i": 4,
    "dono": "Bruno Alves",
    "data": "2026-11-15",
}
R18 = {
    "codigo": "R-18",
    "descricao": "Fornecedor muda o contrato de interface → integração refeita",
    "nota_p": 3,
    "nota_i": 4,
    "dono": "Carla Dias",
    "data": "2026-11-15",
}


@pytest.fixture
def api(montar_api):
    a = montar_api(gravacoes=tela.GRAVACOES)
    a.refs = tela.montar_projeto(a.c.bib)
    r = a.post(
        f"/projetos/{tela.SLUG}/linha-de-base",
        json={
            "ont": 2_000_000,
            "contingencia": 300_000,
            "vigente_desde": "2026-08-01",
            "fonte": a.refs["linha_de_base"],
            "motivo": "linha de base aprovada no G1",
        },
    )
    assert r.status_code == 201, r.text
    for corte, vp, va, cr in [
        ("2026-09-30", 400_000, 352_000, 400_000),
        ("2026-10-31", 600_000, 522_000, 600_000),
        ("2026-11-15", 800_000, 680_000, 790_000),
    ]:
        a.post(
            f"/projetos/{tela.SLUG}/medicoes",
            json={
                "data_corte": corte,
                "vp": vp,
                "va": va,
                "cr": cr,
                "fonte": a.refs["status"],
                "formula_ent": "DESEMPENHO_ATUAL",
                "justificativa_ent": "desvio sistêmico em três períodos",
            },
        )
    return a


def _risco(api, **corpo):
    return api.post(
        f"/projetos/{tela.SLUG}/riscos", json={"fonte": api.refs["registro_riscos"], **corpo}
    )


def _reserva(api, **corpo):
    base = {
        "data": "2026-11-10",
        "valor": 180_000,
        "tipo": "contingencia",
        "risco": "R-07",
        "justificativa": "retrabalho da integração com a API de faturamento",
        "fonte": api.refs["status"],
    }
    return api.post(f"/projetos/{tela.SLUG}/reserva", json={**base, **corpo})


def _painel(api):
    return next(x for x in api.get("/painel").json()["projetos"] if x["slug"] == tela.SLUG)


def test_registro_como_dado_matriz_e_altos_sem_resposta(api):
    assert _risco(api, **R07).status_code == 201
    assert _risco(api, **R18).status_code == 201
    r = _painel(api)["riscos"]
    assert r["matriz"][3][3] == 1 and r["matriz"][2][3] == 1  # P4×I4 e P3×I4
    assert r["altos_sem_resposta"] == ["R-07", "R-18"]
    # reavaliar com resposta implementada (com dono) tira o R-07 da lista
    r2 = _risco(
        api,
        **{**R07, "data": "2026-11-18"},
        estrategia="mitigar",
        resposta="spike da integração, teto R$ 25 mil",
        com_resposta=True,
    )
    assert r2.status_code == 201, r2.text
    assert _painel(api)["riscos"]["altos_sem_resposta"] == ["R-18"]


def test_resposta_sem_dono_e_reavaliacao_que_volta_no_tempo_nao_entram(api):
    r = _risco(api, **{**R07, "dono": None}, resposta="spike", com_resposta=True)
    assert r.status_code == 422 and "sem dono" in r.text
    assert _risco(api, **R07).status_code == 201
    r = _risco(api, **{**R07, "data": "2026-11-01"})
    assert r.status_code == 422 and "antes da última reavaliação" in r.text
    r = _risco(api, **{**R18, "fonte": api.refs["status"]})
    assert r.status_code == 422 and "05-riscos" in r.text  # o risco entra pelo registro


def test_materializado_vira_questao(api):
    assert _risco(api, **R07).status_code == 201
    assert _risco(api, **{**R07, "data": "2026-11-18"}, situacao="materializado").status_code == 201
    abertas = [p for p in api.c.bib.acervo(tela.SLUG).pendencias if p.aberta]
    assert any("R-07 materializado" in p.descricao and p.dono == "Bruno Alves" for p in abertas)
    r = _painel(api)["riscos"]
    assert r["materializados"] == ["R-07"] and r["matriz"][3][3] == 0


def test_reserva_se_compara_ao_avanco(api):
    assert _risco(api, **R07).status_code == 201
    assert _reserva(api, risco=None).status_code == 422
    r = _reserva(api, risco="R-99")
    assert r.status_code == 422 and "não está no registro" in r.text
    r = _reserva(api, tipo="gerenciamento", risco=None)
    assert r.status_code == 422 and "patrocinador" in r.text
    assert _reserva(api).status_code == 201
    res = _painel(api)["riscos"]["reserva"]
    assert res["consumida"] == 180_000 and res["consumo"] == pytest.approx(0.6)
    assert res["avanco"] == pytest.approx(0.34) and res["folga_pp"] == pytest.approx(0.26)
    serie = _painel(api)["reserva_serie"]
    assert [x["consumo"] for x in serie] == [0, 0, pytest.approx(0.6)]


def test_g3_le_o_registro_e_a_reserva(api):
    assert _risco(api, **R07).status_code == 201
    assert _risco(api, **R18).status_code == 201
    assert _reserva(api).status_code == 201
    r = api.post(
        "/ritos/controle",
        json={"projeto": tela.SLUG, "data_corte": "2026-11-15", "gp": tela.GP, "alcada": "CCB"},
    )
    g = api.get(f"/ritos/{r.json()['id']}", params={"completo": True}).json()["estado_do_grafo"]
    risco = next(d for d in g["avaliacao"]["dimensoes"] if d["dimensao"] == "Risco")
    assert risco["farol"] == "vermelho"
    assert "registro de riscos (dado)" in risco["evidencia"]
    assert "R-07, R-18" in risco["evidencia"] and "+26%" in risco["evidencia"]
    assert g["avaliacao"]["veredito"] == "Recomendo segurar"


def test_contingencia_esgotada_bloqueia(api):
    assert _risco(api, **{**R07, "nota_p": 2, "nota_i": 2}).status_code == 201
    assert _reserva(api, valor=300_000).status_code == 201
    r = api.post(
        "/ritos/controle",
        json={"projeto": tela.SLUG, "data_corte": "2026-11-15", "gp": tela.GP, "alcada": "CCB"},
    )
    g = api.get(f"/ritos/{r.json()['id']}", params={"completo": True}).json()["estado_do_grafo"]
    risco = next(d for d in g["avaliacao"]["dimensoes"] if d["dimensao"] == "Risco")
    assert risco["farol"] == "vermelho"
    assert any("esgotada" in a["descricao"] for a in g["achados"])


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE risco_posicao SET nota_p = 1",
        "DELETE FROM risco_posicao",
        "UPDATE reserva_movimento SET valor = 1",
        "DELETE FROM reserva_movimento",
    ],
)
def test_riscos_e_reserva_nao_se_reescrevem_nem_pelo_banco(
    montar_api, url_postgres, postgres_limpo, sql
):
    api = montar_api(config=Config(url_banco=url_postgres))
    agora = api.c.agora()
    api.c.registro.gravar_risco(
        RiscoRegistrado(
            projeto=tela.SLUG,
            codigo="R-07",
            descricao="API instável",
            nota_p=4,
            nota_i=4,
            com_resposta=False,
            situacao="aberto",
            data=date(2026, 11, 15),
            fonte="RIS-001 v1",
            registrado_por="Ana",
            registrado_em=agora,
        )
    )
    api.c.registro.gravar_movimento_reserva(
        MovimentoReserva(
            projeto=tela.SLUG,
            data=date(2026, 11, 10),
            valor=1000,
            tipo="contingencia",
            justificativa="retrabalho da integração",
            fonte="CTL-001 v1",
            registrado_por="Ana",
            registrado_em=agora,
            risco="R-07",
        )
    )
    with pytest.raises(DBAPIError, match="prumo:"), api.c.registro._engine.begin() as c:
        c.execute(text(sql))
