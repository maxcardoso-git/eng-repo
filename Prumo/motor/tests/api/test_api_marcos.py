"""Prazo por marcos e Earned Schedule: o marco entra pela linha de base de cronograma aprovada,
cada status traz a posição, mudar a data-base pede a ata; o painel e o G3 leem o deslize, e no
trecho final o G3 usa o IDP(t) em vez do IDP que converge a 1,0."""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from prumo_motor.api.config import Config
from prumo_motor.api.registro import MarcoRegistrado
from prumo_motor.api.semente import semear_indicadores
from prumo_motor.biblioteca.modelo import (
    CategoriaMotivador,
    Classificacao,
    Motivador,
    RefVersao,
    Tema,
)
from prumo_motor.biblioteca.operacoes import PedidoPublicacao
from prumo_motor.exemplos import tela_exportacao as tela

# HOJE dos testes: 20/11/2026


@pytest.fixture
def api(montar_api):
    a = montar_api(gravacoes=tela.GRAVACOES)
    a.refs = tela.montar_projeto(a.c.bib)  # PLA-001 (EAP) aprovado
    return a


def _marco(api, **troca):
    corpo = {
        "codigo": "M-03",
        "nome": "Onda 2 em produção",
        "contratual": True,
        "data_base": "2026-12-15",
        "data_corte": "2026-08-01",
        "fonte": api.refs["eap"],
        **troca,
    }
    return api.post(f"/projetos/{tela.SLUG}/marcos", json=corpo)


def _ata(api):
    return str(
        api.c.bib.publicar(
            tela.SLUG,
            PedidoPublicacao(
                documento="Ata do CCB — novo prazo da onda 2",
                motivador=Motivador(CategoriaMotivador.DECISAO, "replanejamento de prazo"),
                autor=tela.GP,
                conteudo="# Ata\n",
                classificacao=Classificacao.CONFIDENCIAL_CLIENTE,
                bases=(RefVersao.ler(api.refs["eap"]),),
                tema=Tema.GOVERNANCA,
                tipo="ata-ccb",
            ),
        ).ref
    )


def test_marco_entra_pela_linha_de_base_de_cronograma_e_cada_status_traz_a_posicao(api):
    r = _marco(api)
    assert r.status_code == 201, r.text
    assert r.json()["farol"] == "verde" and r.json()["situacao"] == "sem_posicao"
    r = _marco(api, data_corte="2026-11-15", fonte=api.refs["status"], previsto="2027-01-12")
    assert r.status_code == 201, r.text
    m = r.json()
    assert m["deslize_dias"] == 28 and m["farol"] == "vermelho"  # contratual: multa e pleito
    lista = api.get(f"/projetos/{tela.SLUG}/marcos").json()
    assert [x["codigo"] for x in lista["marcos"]] == ["M-03"] and len(lista["historico"]) == 2


def test_deslize_sem_contrato_e_amarelo_e_vencido_e_vermelho(api):
    _marco(api, codigo="M-01", contratual=False, data_base="2026-10-15")
    r = _marco(
        api,
        codigo="M-01",
        contratual=False,
        data_base="2026-10-15",
        data_corte="2026-10-31",
        fonte=api.refs["status"],
        previsto="2026-11-05",
    )
    assert r.json()["farol"] == "vermelho" and r.json()["vencido"]  # previsto já passou
    _marco(api, codigo="M-02", contratual=False, data_base="2026-12-01")
    r = _marco(
        api,
        codigo="M-02",
        contratual=False,
        data_base="2026-12-01",
        data_corte="2026-11-15",
        fonte=api.refs["status"],
        previsto="2026-12-10",
    )
    assert r.json()["farol"] == "amarelo" and r.json()["deslize_dias"] == 9
    r = _marco(
        api,
        codigo="M-02",
        contratual=False,
        data_base="2026-12-01",
        data_corte="2026-11-20",
        fonte=api.refs["status"],
        concluido_em="2026-11-18",
    )
    assert r.json()["farol"] == "verde" and r.json()["situacao"] == "concluido"


def test_mudar_a_data_base_pede_a_ata_da_decisao(api):
    assert _marco(api).status_code == 201
    r = _marco(api, data_base="2027-01-15", data_corte="2026-11-15", fonte=api.refs["status"])
    assert r.status_code == 422 and "ata da decisão" in r.text
    ata = _ata(api)
    r = _marco(
        api, data_base="2027-01-15", data_corte="2026-11-15", fonte=api.refs["status"], decisao=ata
    )
    assert r.status_code == 201, r.text
    assert r.json()["bases_anteriores"] == ["2026-12-15"] and r.json()["data_base"] == "2027-01-15"


@pytest.mark.parametrize(
    "troca, trecho",
    [
        ({"codigo": "Marco 3"}, "codigo"),
        ({"data_corte": "2026-12-01"}, "no futuro"),
        ({"previsto": "2027-01-01", "concluido_em": "2026-08-01"}, "juntos"),
        ({"concluido_em": "2026-09-01"}, "depois da data do status"),
        ({"fonte": "CTL-001 v1"}, "03-planejamento"),
    ],
)
def test_posicao_incoerente_volta_com_o_problema(api, troca, trecho):
    r = _marco(api, **troca)
    assert r.status_code == 422 and trecho in r.text, r.text


def test_linha_de_base_de_cronograma_nao_aprovada_nao_vale(montar_api):
    api = montar_api(gravacoes=tela.GRAVACOES)
    api.refs = tela.montar_projeto(api.c.bib, aprovar=False)
    r = _marco(api)
    assert r.status_code == 422 and "não está aprovado" in r.text


def test_posicao_nao_volta_no_tempo_e_registrar_pede_operar(api):
    assert _marco(api, data_corte="2026-11-15", fonte=api.refs["eap"]).status_code == 201
    r = _marco(api, data_corte="2026-10-31", fonte=api.refs["status"], previsto="2026-12-20")
    assert r.status_code == 422 and "anda para a frente" in r.text
    assert api.post(f"/projetos/{tela.SLUG}/marcos", api.auditor, json={}).status_code == 403


def test_painel_traz_marcos_e_earned_schedule(api):
    semear_indicadores(api.c.bib, api.c.registro)
    projetos = {p["slug"]: p for p in api.get("/painel").json()["projetos"]}
    erp = projetos["migracao-erp"]
    m02 = next(x for x in erp["marcos"] if x["codigo"] == "M-02")
    assert m02["contratual"] and m02["farol"] == "vermelho" and m02["deslize_dias"] == 62
    ultima = projetos[tela.SLUG]["medicoes"][-1]["indicadores"]
    # VA 680 mil em 30/11: o VP valia 680 mil 12 dias depois de 31/10 (31 dias de 600 a 800 mil)
    assert ultima["at_dias"] == 121
    assert ultima["es_dias"] == pytest.approx(91 + 0.4 * 30, abs=0.1)
    assert ultima["idp_t"] == pytest.approx((91 + 12) / 121, abs=1e-3)
    assert ultima["vpr_t_dias"] < 0


def test_g3_no_trecho_final_le_idp_t_e_marco_como_estava_no_corte(api):
    r = api.post(
        f"/projetos/{tela.SLUG}/linha-de-base",
        json={
            "ont": 2_000_000,
            "vigente_desde": "2026-08-01",
            "fonte": api.refs["linha_de_base"],
            "motivo": "linha de base aprovada no G1",
        },
    )
    assert r.status_code == 201, r.text
    for corte, vp, va, cr in [
        ("2026-09-30", 400_000, 352_000, 400_000),
        ("2026-10-31", 600_000, 522_000, 600_000),
        ("2026-11-15", 800_000, 680_000, 790_000),
    ]:
        api.post(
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
    assert _marco(api).status_code == 201
    posicao = _marco(api, data_corte="2026-11-15", fonte=api.refs["status"], previsto="2027-01-12")
    assert posicao.status_code == 201
    # posição registrada depois do corte não entra no G3 do período
    _marco(api, data_corte="2026-11-20", fonte=api.refs["status"], previsto="2027-03-01")

    r = api.post(
        "/ritos/controle",
        json={
            "projeto": tela.SLUG,
            "data_corte": "2026-11-15",
            "gp": tela.GP,
            "alcada": "patrocinador",
            "trecho_final": True,
        },
    )
    assert r.status_code == 202, r.text
    g = api.get(f"/ritos/{r.json()['id']}", params={"completo": True}).json()["estado_do_grafo"]
    prazo = next(d for d in g["avaliacao"]["dimensoes"] if d["dimensao"] == "Prazo")
    assert prazo["farol"] == "vermelho"
    assert "IDP(t)" in prazo["evidencia"] and "Earned Schedule" in prazo["evidencia"]
    assert "M-03 (contratual) +28 dias" in prazo["evidencia"]
    assert any("Marco contratual" in a["descricao"] for a in g["achados"])
    parecer = RefVersao.ler(g["publicados"]["parecer"])
    texto = api.c.bib.acervo(tela.SLUG).versao(parecer).conteudo
    assert "Marcos do cronograma" in texto and "IDP(t) — Earned Schedule" in texto
    assert "previsto 12/01/2027" in texto


@pytest.mark.parametrize("sql", ["UPDATE marco SET nome = 'x'", "DELETE FROM marco"])
def test_marco_nao_se_reescreve_nem_pelo_banco(montar_api, url_postgres, postgres_limpo, sql):
    api = montar_api(config=Config(url_banco=url_postgres))
    api.c.registro.gravar_marco(
        MarcoRegistrado(
            projeto=tela.SLUG,
            codigo="M-01",
            nome="Kickoff",
            contratual=False,
            data_base=date(2026, 8, 15),
            data_corte=date(2026, 8, 1),
            fonte="PLA-001 v1",
            registrado_por="Ana",
            registrado_em=api.c.agora(),
        )
    )
    with pytest.raises(DBAPIError, match="prumo:"), api.c.registro._engine.begin() as c:
        c.execute(text(sql))
