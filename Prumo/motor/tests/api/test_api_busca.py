"""Busca de projetos: texto sem acento e sem caixa, com o trecho de onde saiu; pessoas por papel;
fase e farol iguais aos do painel; tema, motivador, período e orçamento; critério inválido volta
com o problema."""

from __future__ import annotations

import pytest

from prumo_motor.api.busca import Texto, dobrar, termos_da_busca, trecho
from prumo_motor.api.semente import semear_indicadores
from prumo_motor.exemplos import tela_exportacao as tela


@pytest.fixture
def api(montar_api):
    a = montar_api(gravacoes=tela.GRAVACOES)
    a.refs = tela.montar_projeto(a.c.bib)
    semear_indicadores(a.c.bib, a.c.registro)
    return a


def _buscar(api, **params):
    r = api.get("/busca", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def _slugs(resposta):
    return sorted(a["slug"] for a in resposta["achados"])


def _pedir(api):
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


def test_texto_dobrado_e_termos_entre_aspas():
    assert dobrar("Migração AÇÃO") == "migracao acao"
    assert termos_da_busca('"Linha de  Base" migração Migracao, x') == [
        "linha de base",
        "migracao",
        "x",
    ]
    t = Texto.de("## Plano de **Migração** | VP | 800.000 |")
    assert t.original == "Plano de Migração VP 800.000"
    assert t.ocorrencias("migracao") == [(9, 17)]
    partes = trecho(t, ["migracao"])
    assert {"t": "Migração", "m": True} in partes
    assert "".join(p["t"] for p in partes) == t.original


def test_trecho_longo_corta_em_palavra_e_marca_cada_termo():
    longo = " ".join(["palavra"] * 60) + " o contrato de exportação " + " ".join(["fim"] * 60)
    partes = trecho(Texto.de(longo), ["contrato", "exportacao"])
    assert partes[0] == {"t": "…", "m": False} and partes[-1] == {"t": "…", "m": False}
    assert [p["t"] for p in partes if p["m"]] == ["contrato", "exportação"]
    meio = "".join(p["t"] for p in partes[1:-1])
    assert not meio.startswith(" ") and len(meio) <= 170


def test_sem_criterio_lista_todos_pela_atividade(api):
    r = _buscar(api)
    assert r["total"] == 3 and r["ordem"] == "atividade" and r["termos"] == []
    assert _slugs(r) == ["crm-vendas", "migracao-erp", tela.SLUG]
    atividades = [a["ultima_atividade"] for a in r["achados"]]
    assert atividades == sorted(atividades, reverse=True)
    crm = next(a for a in r["achados"] if a["slug"] == "crm-vendas")
    assert crm["gerente"] == "Rafael Moura" and crm["ont"] == 900_000
    assert crm["farol"]["geral"] == "verde" and crm["fases"] == ["sem"]
    assert crm["trechos"] == [] and crm["artefatos"] >= 1


def test_texto_sem_acento_acha_e_diz_onde(api):
    r = _buscar(api, q="migracao")
    assert _slugs(r) == ["migracao-erp"] and r["ordem"] == "relevancia"
    t = r["achados"][0]["trechos"][0]
    assert t["onde"] == "nome" and {"t": "Migração", "m": True} in t["partes"]


def test_todo_termo_precisa_aparecer_e_a_frase_vale_inteira(api):
    assert _buscar(api, q="crm termo-que-nao-existe")["achados"] == []
    r = _buscar(api, q='"status do periodo"')
    assert _slugs(r) == ["crm-vendas", "migracao-erp", tela.SLUG]
    trechos = r["achados"][0]["trechos"]
    assert all(t["ref"] and t["ref"].startswith("CTL-") for t in trechos)
    refs = [t["ref"] for t in trechos]
    assert len(refs) == len(set(refs)) == 4  # uma linha por artefato: um status por mês
    assert {t["onde"] for t in trechos} == {"conteudo"}  # o texto diz mais que o título


def test_conteudo_do_artefato_conta_e_pesa_menos_que_o_nome(api):
    r = _buscar(api, q="900.000")  # só no corpo do status do CRM
    assert _slugs(r) == ["crm-vendas"]
    assert {t["onde"] for t in r["achados"][0]["trechos"]} == {"conteudo"}
    nome = _buscar(api, q="vendas")["achados"][0]
    assert nome["slug"] == "crm-vendas" and nome["relevancia"] >= 8


def test_pessoa_por_papel(api):
    assert _slugs(_buscar(api, pessoa="julia", papel="gerente")) == ["migracao-erp"]
    assert _buscar(api, pessoa="julia", papel="solicitante")["achados"] == []
    assert _buscar(api, pessoa="paula")["achados"] == []
    _pedir(api)
    r = _buscar(api, pessoa="paula reis")
    assert _slugs(r) == [tela.SLUG]
    assert {p["papel"] for p in r["achados"][0]["pessoas"]} == {"solicitante"}
    assert _slugs(_buscar(api, q="paula")) == [tela.SLUG]  # o nome também se acha pelo texto


def test_fase_e_farol_sao_os_do_painel(api):
    painel = api.get("/painel").json()["projetos"]
    vermelhos = sorted(p["slug"] for p in painel if p["farol"]["geral"] == "vermelho")
    assert _slugs(_buscar(api, farol="vermelho")) == vermelhos
    assert _buscar(api, fase="pendente")["achados"] == []
    _pedir(api)
    assert _slugs(_buscar(api, fase="pendente")) == [tela.SLUG]
    assert _slugs(_buscar(api, fase=["pendente", "sem"])) == [
        "crm-vendas",
        "migracao-erp",
        tela.SLUG,
    ]


def test_tema_motivador_orcamento_e_periodo(api):
    assert len(_buscar(api, tema="CTL")["achados"]) == 3
    assert _buscar(api, tema="ENC")["achados"] == []
    assert len(_buscar(api, motivador="Cadência")["achados"]) == 3
    assert _slugs(_buscar(api, ont_min=1_000_000)) == ["migracao-erp", tela.SLUG]
    assert _slugs(_buscar(api, ont_max=1_000_000)) == ["crm-vendas"]
    ordem = [a["slug"] for a in _buscar(api, ordem="ont")["achados"]]
    assert ordem == [tela.SLUG, "migracao-erp", "crm-vendas"]
    # a semente mede até 30/11/2026; criação é o dia da semente
    assert _slugs(_buscar(api, de="2026-11-25", ate="2026-11-30")) == [
        "crm-vendas",
        "migracao-erp",
        tela.SLUG,
    ]
    assert _buscar(api, data="criacao", de="2026-11-25")["achados"] == []


def test_pendencias(api):
    r = _buscar(api)
    com_abertas = sorted(a["slug"] for a in r["achados"] if a["pendencias"]["abertas"])
    assert _slugs(_buscar(api, pendencias="abertas")) == com_abertas
    sem = sorted(a["slug"] for a in r["achados"] if not a["pendencias"]["abertas"])
    assert _slugs(_buscar(api, pendencias="nenhuma")) == sem


@pytest.mark.parametrize(
    "params, trecho_do_problema",
    [
        ({"tema": "XYZ"}, "prefixo"),
        ({"motivador": "Capricho"}, "categoria"),
        ({"de": "2026-12-01", "ate": "2026-11-01"}, "período"),
        ({"ont_min": 10, "ont_max": 5}, "ONT"),
        ({"papel": "gerente"}, "nome da pessoa"),
    ],
)
def test_criterio_incoerente_volta_com_o_problema(api, params, trecho_do_problema):
    r = api.get("/busca", params=params)
    assert r.status_code == 422 and trecho_do_problema in r.text


def test_valor_fora_da_lista_e_permissao(api):
    assert api.get("/busca", params={"farol": "roxo"}).status_code == 422
    assert api.get("/busca", api.auditor).status_code == 403
    assert api.get("/busca/opcoes", api.auditor).status_code == 403


def test_opcoes_vem_do_que_existe(api):
    o = api.get("/busca/opcoes").json()
    assert {"Júlia Teixeira", "Rafael Moura", tela.GP} <= set(o["pessoas"])
    assert {"valor": "CTL", "rotulo": "Controle e status"} in o["temas"]
    assert "Cadência" in o["motivadores"] and o["papeis"][0]["valor"] == "gerente"
