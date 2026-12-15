"""Entregas e aceite ligados ao VA: a regra de medição (0/100, 50/50, percentual) reconhece o VA;
aceite só depois da verificação (8.3 → 5.5) e com o nome de quem aceitou; com as entregas cobrindo
o ONT, o VA da medição é o que elas reconhecem — VA otimista volta com o problema."""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from prumo_motor.api.config import Config
from prumo_motor.api.registro import EventoEntrega
from prumo_motor.biblioteca.modelo import (
    CategoriaMotivador,
    Classificacao,
    Motivador,
    RefVersao,
    Tema,
)
from prumo_motor.biblioteca.operacoes import PedidoPublicacao
from prumo_motor.exemplos import tela_exportacao as tela

MEDICAO = {
    "data_corte": "2026-11-15",
    "vp": 1_800_000,
    "cr": 1_700_000,
    "fonte": "CTL-001 v1",
    "formula_ent": "DESEMPENHO_ATUAL",
    "justificativa_ent": "desempenho estável desde o início",
}


@pytest.fixture
def api(montar_api):
    a = montar_api(gravacoes=tela.GRAVACOES)
    a.refs = tela.montar_projeto(a.c.bib)
    r = a.post(
        f"/projetos/{tela.SLUG}/linha-de-base",
        json={
            "ont": 2_000_000,
            "vigente_desde": "2026-08-01",
            "fonte": a.refs["linha_de_base"],
            "motivo": "linha de base aprovada no G1",
        },
    )
    assert r.status_code == 201, r.text
    base = RefVersao.ler(a.refs["eap"])
    a.exe = {
        nome: str(
            a.c.bib.publicar(
                tela.SLUG,
                PedidoPublicacao(
                    documento=nome,
                    motivador=Motivador(CategoriaMotivador.CADENCIA, "entrega do período"),
                    autor=tela.GP,
                    conteudo=f"# {nome}\n",
                    classificacao=Classificacao.CONFIDENCIAL_CLIENTE,
                    bases=(base,),
                    tema=Tema.EXECUCAO,
                    tipo=tipo,
                ),
            ).ref
        )
        for nome, tipo in (
            ("Relatório de testes da onda 1", "relatorio-testes-onda-1"),
            ("Termo de aceite da onda 1", "termo-aceite-onda-1"),
        )
    }
    return a


def _evento(api, **corpo):
    return api.post(f"/projetos/{tela.SLUG}/entregas", json=corpo)


def _planejar(api, codigo, nome, valor, regra, **troca):
    return _evento(
        api,
        codigo=codigo,
        evento="planejada",
        data="2026-08-01",
        fonte=api.refs["linha_de_base"],
        nome=nome,
        valor=valor,
        regra=regra,
        **troca,
    )


def _onda_1_aceita(api):
    assert _planejar(api, "E-01", "Onda 1", 1_200_000, "0/100").status_code == 201
    assert _planejar(api, "E-02", "Onda 2", 800_000, "50/50").status_code == 201
    verif = {
        "evento": "verificada",
        "data": "2026-10-20",
        "fonte": api.exe["Relatório de testes da onda 1"],
    }
    assert _evento(api, codigo="E-01", **verif).status_code == 201
    aceite = {
        "evento": "aceita",
        "data": "2026-10-25",
        "fonte": api.exe["Termo de aceite da onda 1"],
        "quem": "Paula Reis",
    }
    assert _evento(api, codigo="E-01", **aceite).status_code == 201
    inicio = {"evento": "iniciada", "data": "2026-11-01", "fonte": api.refs["status"]}
    assert _evento(api, codigo="E-02", **inicio).status_code == 201


def test_regra_de_medicao_reconhece_o_va(api):
    _onda_1_aceita(api)
    r = api.get(f"/projetos/{tela.SLUG}/entregas").json()
    assert r["valor_total"] == 2_000_000 and r["aceitas"] == 1
    itens = {x["codigo"]: x for x in r["itens"]}
    assert itens["E-01"]["situacao"] == "aceita" and itens["E-01"]["aceita_por"] == "Paula Reis"
    assert itens["E-02"]["fracao"] == 0.5  # 50/50 iniciada
    assert r["va_reconhecido"] == 1_200_000 + 400_000


def test_com_o_ont_coberto_o_va_da_medicao_vem_das_entregas(api):
    _onda_1_aceita(api)
    otimista = api.post(f"/projetos/{tela.SLUG}/medicoes", json={**MEDICAO, "va": 1_700_000})
    assert otimista.status_code == 422
    assert "o time acha que fez" in otimista.text and "R$ 1.600.000" in otimista.text
    ok = api.post(f"/projetos/{tela.SLUG}/medicoes", json=MEDICAO)  # sem VA: vem da regra
    assert ok.status_code == 201, ok.text
    assert ok.json()["va"] == 1_600_000
    assert ok.json()["va_entregas"] == {"va": 1_600_000, "confere": True}


def test_cobertura_parcial_o_va_ainda_e_o_do_status(api):
    assert _planejar(api, "E-01", "Onda 1", 1_200_000, "0/100").status_code == 201
    r = api.post(f"/projetos/{tela.SLUG}/medicoes", json=MEDICAO)
    assert r.status_code == 422 and "ainda não cobrem o ONT" in r.text
    r = api.post(f"/projetos/{tela.SLUG}/medicoes", json={**MEDICAO, "va": 900_000})
    assert r.status_code == 201 and r.json()["va_entregas"] is None
    p = next(x for x in api.get("/painel").json()["projetos"] if x["slug"] == tela.SLUG)
    assert p["entregas"]["cobertura"] == pytest.approx(0.6) and not p["entregas"]["estrita"]


def test_aceite_sem_verificacao_nao_passa_e_e_nominal(api):
    assert _planejar(api, "E-01", "Onda 1", 1_200_000, "0/100").status_code == 201
    aceite = {
        "evento": "aceita",
        "data": "2026-10-25",
        "fonte": api.exe["Termo de aceite da onda 1"],
    }
    r = _evento(api, codigo="E-01", quem="Paula Reis", **aceite)
    assert r.status_code == 422 and "8.3" in r.text
    _evento(
        api,
        codigo="E-01",
        evento="verificada",
        data="2026-10-20",
        fonte=api.exe["Relatório de testes da onda 1"],
    )
    r = _evento(api, codigo="E-01", **aceite)
    assert r.status_code == 422 and "nominal" in r.text
    r = _evento(api, codigo="E-01", quem="o time", **aceite)
    assert r.status_code == 422 and "não nomeia" in r.text
    r = _evento(api, codigo="E-01", quem="Paula Reis", **{**aceite, "fonte": api.refs["status"]})
    assert r.status_code == 422 and "06-execucao" in r.text


@pytest.mark.parametrize(
    "corpo, trecho",
    [
        ({"codigo": "E-09", "evento": "iniciada", "data": "2026-10-01"}, "não planejada"),
        (
            {"codigo": "E-01", "evento": "percentual", "data": "2026-10-01", "percentual": 0.3},
            "físico não conta",
        ),
        ({"codigo": "E-01", "evento": "iniciada", "data": "2026-12-01"}, "no futuro"),
        ({"codigo": "E-01", "evento": "iniciada", "data": "2026-07-01"}, "antes do plano"),
        ({"codigo": "Onda 1", "evento": "iniciada", "data": "2026-10-01"}, "codigo"),
    ],
)
def test_passo_incoerente_volta_com_o_problema(api, corpo, trecho):
    assert _planejar(api, "E-01", "Onda 1", 1_200_000, "0/100").status_code == 201
    r = _evento(api, fonte=api.refs["status"], **corpo)
    assert r.status_code == 422 and trecho in r.text, r.text


def test_replanejar_a_entrega_pede_a_ata_e_plano_aprovado(api, montar_api):
    assert _planejar(api, "E-01", "Onda 1", 1_200_000, "0/100").status_code == 201
    r = _planejar(api, "E-01", "Onda 1", 1_400_000, "0/100")
    assert r.status_code == 422 and "ata da decisão" in r.text
    outro = montar_api(gravacoes=tela.GRAVACOES)
    outro.refs = tela.montar_projeto(outro.c.bib, aprovar=False)
    r = _planejar(outro, "E-01", "Onda 1", 1_200_000, "0/100")
    assert r.status_code == 422 and "não está aprovado" in r.text


def test_g3_le_o_escopo_pelas_entregas(api):
    assert _planejar(api, "E-01", "Onda 1", 1_200_000, "0/100").status_code == 201
    _evento(
        api,
        codigo="E-01",
        evento="verificada",
        data="2026-10-20",
        fonte=api.exe["Relatório de testes da onda 1"],
    )
    api.post(f"/projetos/{tela.SLUG}/medicoes", json={**MEDICAO, "va": 900_000})
    r = api.post(
        "/ritos/controle",
        json={"projeto": tela.SLUG, "data_corte": "2026-11-15", "gp": tela.GP, "alcada": "CCB"},
    )
    g = api.get(f"/ritos/{r.json()['id']}", params={"completo": True}).json()["estado_do_grafo"]
    escopo = next(d for d in g["avaliacao"]["dimensoes"] if d["dimensao"] == "Escopo / entrega")
    assert escopo["farol"] == "amarelo"
    assert "0 de 1 entrega(s) aceita(s)" in escopo["evidencia"]
    assert "aguardando aceite" in escopo["evidencia"]


@pytest.mark.parametrize(
    "sql", ["UPDATE entrega_evento SET valor = 1", "DELETE FROM entrega_evento"]
)
def test_entrega_nao_se_reescreve_nem_pelo_banco(montar_api, url_postgres, postgres_limpo, sql):
    api = montar_api(config=Config(url_banco=url_postgres))
    api.c.registro.gravar_evento_entrega(
        EventoEntrega(
            projeto=tela.SLUG,
            codigo="E-01",
            evento="planejada",
            data=date(2026, 8, 1),
            fonte="CUS-001 v1",
            nome="Onda 1",
            valor=1_200_000,
            regra="0/100",
            registrado_por="Ana",
            registrado_em=api.c.agora(),
        )
    )
    with pytest.raises(DBAPIError, match="prumo:"), api.c.registro._engine.begin() as c:
        c.execute(text(sql))
