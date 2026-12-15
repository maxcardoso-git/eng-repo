"""Painel: a medição entra com a fonte (o status do período) e a fórmula de ENT declarada; os
índices saem das fórmulas do motor, o farol dos limiares do método, e o contexto dos ritos."""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from prumo_motor.api.config import Config
from prumo_motor.api.registro import MedicaoRegistrada, RegistroMemoria
from prumo_motor.api.semente import INDICADORES, semear_indicadores, semear_projeto
from prumo_motor.biblioteca.armazem import ArmazemMemoria
from prumo_motor.biblioteca.modelo import RefVersao, Tema
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.exemplos import tela_exportacao as tela

MEDICAO = {
    "data_corte": "2026-11-15",
    "vp": 800_000,
    "va": 680_000,
    "cr": 790_000,
    "ont": 2_000_000,
    "fonte": "CTL-001 v1",
    "formula_ent": "DESEMPENHO_ATUAL",
    "justificativa_ent": "o desvio de custo se repete há três meses",
}


@pytest.fixture
def api(montar_api):
    a = montar_api(gravacoes=tela.GRAVACOES)
    a.refs = tela.montar_projeto(a.c.bib)
    return a


def _medir(api, **troca):
    return api.post(f"/projetos/{tela.SLUG}/medicoes", json={**MEDICAO, **troca})


def test_indices_saem_das_formulas_com_a_formula_do_ent_declarada(api):
    r = _medir(api)
    assert r.status_code == 201, r.json()
    m = r.json()
    i = m["indicadores"]
    assert i["idc"] == pytest.approx(680 / 790, abs=1e-6)
    assert i["idp"] == pytest.approx(0.85)
    assert i["vc"] == -110_000 and i["vpr"] == -120_000
    assert i["ent"] == pytest.approx(2_000_000 / (680 / 790), rel=1e-6)
    assert i["vnt"] == pytest.approx(2_000_000 - i["ent"], rel=1e-6)
    assert i["ept"] == pytest.approx(i["ent"] - 790_000, rel=1e-6)
    assert i["idpt"] == pytest.approx((2_000_000 - 680_000) / (2_000_000 - 790_000), rel=1e-6)
    assert i["ent_formula"] == "ONT / IDC" and i["maturidade"] == "gatilho válido"
    assert m["registrado_por"] == "Mariana Costa" and m["fonte"] == "CTL-001 v1"


@pytest.mark.parametrize(
    ("troca", "trecho"),
    [
        ({"fonte": "CTL-999 v1"}, "não está no catálogo"),
        ({"fonte": "PLA-001 v1"}, "não é status do período"),
        ({"fonte": "o status de novembro"}, "referência do status"),
        ({"va": 2_500_000}, "não passa do orçamento"),
        ({"data_corte": "2027-12-31"}, "no futuro"),
        ({"formula_ent": "CHUTE"}, "fórmula de ENT desconhecida"),
        ({"formula_ent": "BOTTOM_UP"}, "pede a EPT"),
        ({"justificativa_ent": "porque"}, "justificativa_ent"),
        ({"ont": 0}, "ont"),
    ],
)
def test_medicao_sem_fonte_ou_incoerente_volta_com_o_problema(api, troca, trecho):
    r = _medir(api, **troca)
    assert r.status_code == 422
    assert trecho in str(r.json()["problemas"])


def test_medicao_pede_operar_e_projeto_que_existe(api):
    assert api.post(f"/projetos/{tela.SLUG}/medicoes", api.auditor, json=MEDICAO).status_code == 403
    assert api.post("/projetos/nao-existe/medicoes", json=MEDICAO).status_code == 404


def test_corrigir_e_registrar_de_novo_na_mesma_data(api):
    _medir(api)
    r = _medir(api, cr=780_000).json()
    assert r["retifica"] == 1
    serie = api.get(f"/projetos/{tela.SLUG}/medicoes").json()
    assert len(serie) == 1 and serie[0]["cr"] == 780_000 and serie[0]["retifica"] == 1


def test_farol_pelos_limiares_e_contexto_pelos_ritos(api):
    for corte, vp, va, cr in [
        ("2026-09-30", 400_000, 352_000, 400_000),
        ("2026-10-31", 600_000, 522_000, 600_000),
        ("2026-11-15", 800_000, 680_000, 790_000),
    ]:
        _medir(api, data_corte=corte, vp=vp, va=va, cr=cr)
    api.post(
        "/ritos/pedido",
        json={
            "projeto": tela.SLUG,
            "pedido": tela.PEDIDO,
            "solicitante": tela.SOLICITANTE,
            "contexto": tela.contexto(api.refs).model_dump(mode="json"),
            "estimativa": tela.ESTIMATIVA.model_dump(mode="json"),
        },
    )
    p = next(x for x in api.get("/painel").json()["projetos"] if x["slug"] == tela.SLUG)
    assert p["farol"]["custo"] == "vermelho" and p["farol"]["prazo"] == "vermelho"
    assert p["farol"]["geral"] == "vermelho"
    assert p["idc_abaixo_do_bloqueio"] == 3  # 0,88 · 0,87 · 0,861: sustentado (default 3)
    assert [m["data_corte"] for m in p["medicoes"]] == ["2026-09-30", "2026-10-31", "2026-11-15"]
    assert p["gerente"] == tela.GP and tela.SOLICITANTE in p["solicitantes"]
    assert p["decisao_pendente"] is True and p["pedidos_fora_da_base"] == 1


def test_idc_com_va_abaixo_do_minimo_informa_mas_nao_acende_alarme(api):
    _medir(api, vp=200_000, va=150_000, cr=200_000)  # VA 7,5% do ONT
    p = next(x for x in api.get("/painel").json()["projetos"] if x["slug"] == tela.SLUG)
    assert p["medicoes"][0]["indicadores"]["maturidade"] == "indicativo"
    assert p["farol"]["custo"] == "indicativo" and p["farol"]["prazo"] == "vermelho"


def test_indice_indefinido_fica_vazio_nunca_inventado(api):
    _medir(api, vp=0, va=0, cr=0)
    i = api.get(f"/projetos/{tela.SLUG}/medicoes").json()[0]["indicadores"]
    assert i["idc"] is None and i["idp"] is None and i["ent"] is None and i["vnt"] is None
    p = next(x for x in api.get("/painel").json()["projetos"] if x["slug"] == tela.SLUG)
    assert p["farol"]["custo"] == "sem_dado"


def test_semente_cita_um_status_por_medicao_e_nao_duplica():
    bib, reg = Biblioteca(ArmazemMemoria(), lambda: date(2026, 12, 12)), RegistroMemoria()
    semear_projeto(bib)
    semear_indicadores(bib, reg)
    semear_indicadores(bib, reg)
    assert len(reg.medicoes()) == sum(len(p.meses) for p in INDICADORES)
    for m in reg.medicoes():
        acervo = bib.acervo(m.projeto)
        ref = RefVersao.ler(m.fonte)
        assert acervo.versao(ref) is not None
        artefato = acervo.artefato(ref.id)
        assert artefato is not None and artefato.tema is Tema.CONTROLE
    assert {m.fonte for m in reg.medicoes(tela.SLUG)} >= {"CTL-001 v1"}  # o mês 4 que já existia


@pytest.mark.parametrize("sql", ["UPDATE medicao SET va = 0", "DELETE FROM medicao"])
def test_medicao_nao_se_reescreve_nem_pelo_banco(montar_api, url_postgres, postgres_limpo, sql):
    api = montar_api(config=Config(url_banco=url_postgres))
    api.c.registro.gravar_medicao(
        MedicaoRegistrada(
            projeto=tela.SLUG,
            data_corte=date(2026, 11, 30),
            vp=1,
            va=1,
            cr=1,
            ont=2,
            fonte="CTL-001 v1",
            formula_ent="DESEMPENHO_ATUAL",
            justificativa_ent="desempenho estável",
            registrado_por="Ana",
            registrado_em=api.c.agora(),
        )
    )
    with pytest.raises(DBAPIError, match="prumo:"), api.c.registro._engine.begin() as c:
        c.execute(text(sql))
