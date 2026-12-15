"""Ciclo de controle (G3) pela API: o exemplo preenchido de G3 (`comum/exemplos-preenchidos.md` §3)
reproduzido a partir do que foi registrado — medições com fonte, linha de base com contingência,
riscos reavaliados —, a decisão nominal e o que ela abre: a nova linha de base cita a ata do G3."""

from __future__ import annotations

import pytest

from prumo_motor.biblioteca.modelo import (
    CategoriaMotivador,
    Classificacao,
    ClassificacaoImpacto,
    Estado,
    Motivador,
    RefVersao,
    Tema,
)
from prumo_motor.biblioteca.operacoes import AvaliacaoDerivado, PedidoPublicacao
from prumo_motor.exemplos import tela_exportacao as tela

MEDICOES = [
    ("2026-09-30", 400_000, 352_000, 400_000),
    ("2026-10-31", 600_000, 522_000, 600_000),
    ("2026-11-15", 800_000, 680_000, 790_000),
]
RISCOS = [  # exemplo §3: R-07 e R-18, altos e sem resposta implementada
    {"id": "R-07", "nota_p": 4, "nota_i": 4, "dono": "Arquitetura"},
    {"id": "R-18", "nota_p": 3, "nota_i": 4, "dono": "Fornecedor Z"},
]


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
    for corte, vp, va, cr in MEDICOES:
        r = a.post(
            f"/projetos/{tela.SLUG}/medicoes",
            json={
                "data_corte": corte,
                "vp": vp,
                "va": va,
                "cr": cr,
                "fonte": a.refs["status"],
                "formula_ent": "DESEMPENHO_ATUAL",
                "justificativa_ent": "o desvio é sistêmico: três períodos abaixo do estimado",
            },
        )
        assert r.status_code == 201, r.text
    return a


def _ciclo(api, **troca):
    corpo = {
        "projeto": tela.SLUG,
        "data_corte": "2026-11-15",
        "gp": tela.GP,
        "alcada": "patrocinador / CCB (termo de abertura INI-001)",
        "registro_riscos": api.refs["registro_riscos"],
        "riscos": RISCOS,
        "consumo_contingencia": 180_000,  # 60% da contingência
        "fonte_contingencia": api.refs["status"],
        **troca,
    }
    return api.post("/ritos/controle", json=corpo)


def _responder(api, rito_id, **decisao):
    corpo = {"quem": "Carlos Lima", "papel": "patrocinador", **decisao}
    r = api.post(f"/ritos/{rito_id}/respostas", json=corpo)
    assert r.status_code == 202, r.text
    return api.get(f"/ritos/{rito_id}").json()


def test_g3_do_exemplo_segura_com_custo_e_risco_vermelhos(api):
    r = _ciclo(api)
    assert r.status_code == 202, r.text
    s = api.get(f"/ritos/{r.json()['id']}").json()
    assert s["tipo"] == "controle" and s["estado"] == "aguardando" and s["aguardando"] == "decisao"
    g = api.get(f"/ritos/{s['id']}", params={"completo": True}).json()["estado_do_grafo"]
    av = g["avaliacao"]
    assert av["veredito"] == "Recomendo segurar"
    farois = {d["dimensao"]: d["farol"] for d in av["dimensoes"]}
    assert farois["Custo"] == "vermelho" and farois["Risco"] == "vermelho"
    custo = next(d for d in av["dimensoes"] if d["dimensao"] == "Custo")
    assert "0,861" in custo["evidencia"] and "gatilho válido" in custo["evidencia"]
    risco = next(d for d in av["dimensoes"] if d["dimensao"] == "Risco")
    assert "R-07, R-18" in risco["evidencia"] and "+26%" in risco["evidencia"]
    assert g["alternativas"]["alinhadas"] == ["C", "L", "V"]
    assert g["alternativas"]["recomendada"] is None
    # o parecer está no catálogo, no formato fixo
    parecer = RefVersao.ler(s["publicados"]["parecer"])
    texto = api.c.bib.acervo(tela.SLUG).versao(parecer).conteudo
    for secao in ("1. Dados do período", "2. Indicadores", "3. Veredito", "4. Checklist"):
        assert secao in texto
    assert "RECOMENDO SEGURAR" in texto and "linha de base v1" in texto
    # o formulário da decisão vem do servidor
    campos = {c["nome"]: c for c in s["formulario"]}
    assert {"escolha", "quem", "papel", "prazo", "dono", "risco_aceito"} <= set(campos)
    rotulos = [o["rotulo"] for o in campos["escolha"]["opcoes"]]
    assert any("contrária" in x for x in rotulos if x.startswith("P —"))


def test_replanejar_abre_a_nova_linha_de_base_com_a_ata_como_decisao(api):
    rito_id = _ciclo(api).json()["id"]
    s = _responder(api, rito_id, escolha="L", prazo="2026-12-15")
    assert s["estado"] == "concluido", s
    ata = RefVersao.ler(s["ata"])
    acervo = api.c.bib.acervo(tela.SLUG)
    artefato = acervo.artefato(ata.id)
    assert artefato.tema is Tema.GOVERNANCA and artefato.aprovador == "Carlos Lima"
    pend = [p for p in acervo.pendencias if p.aberta and "linha de base v2" in p.descricao]
    assert len(pend) == 1 and str(ata) in pend[0].descricao and pend[0].dono == tela.GP
    # o ciclo fechou: a ata do G3 é a decisão que a versão 2 da base pede
    cus = RefVersao.ler(api.refs["linha_de_base"])
    derivados = {d.id for d in acervo.derivados(cus.id)}
    nova = api.c.bib.publicar(
        tela.SLUG,
        PedidoPublicacao(
            documento="Linha de base de custos",
            motivador=Motivador(CategoriaMotivador.DECISAO, f"replanejamento decidido em {ata}"),
            autor=tela.GP,
            conteudo="# Linha de base de custos\n\nONT replanejado = R$ 2.350.000.\n",
            classificacao=Classificacao.CONFIDENCIAL_CLIENTE,
            bases=(ata,),
            id=cus.id,
            tema=Tema.CUSTOS,
            tipo="linha-base-custos",
            estado=Estado.APROVADO,
            aprovador="Carlos Lima",
            impacto={d: AvaliacaoDerivado(ClassificacaoImpacto.CONTINUA_VALIDO) for d in derivados},
        ),
    ).ref
    r = api.post(
        f"/projetos/{tela.SLUG}/linha-de-base",
        json={
            "ont": 2_350_000,
            "vigente_desde": "2026-11-16",
            "fonte": str(nova),
            "decisao": str(ata),
            "motivo": "replanejamento decidido no G3 do período 15/11/2026",
        },
    )
    assert r.status_code == 201, r.text
    assert r.json()["versao"] == 2


def test_decisao_contraria_pede_o_risco_aceito_e_plano_pede_prazo(api):
    rito_id = _ciclo(api).json()["id"]
    s = _responder(api, rito_id, escolha="P")
    assert s["estado"] == "aguardando"
    assert any("risco aceito" in p for p in s["pergunta"]["problemas"])
    s = _responder(api, rito_id, escolha="C")
    assert any("prazo" in p for p in s["pergunta"]["problemas"])
    s = _responder(api, rito_id, escolha="P", risco_aceito="VNT −R$ 323 mil; reserva comprometida")
    assert s["estado"] == "concluido"
    g = api.get(f"/ritos/{rito_id}", params={"completo": True}).json()["estado_do_grafo"]
    assert g["contraria"] is True
    assert any("contrária" in a["descricao"] for a in g["achados"])


def test_sem_medicao_e_sem_riscos_o_periodo_e_essa_a_informacao(api):
    rito_id = _ciclo(
        api, data_corte="2026-11-20", riscos=[], consumo_contingencia=None, fonte_contingencia=None
    ).json()["id"]
    g = api.get(f"/ritos/{rito_id}", params={"completo": True}).json()["estado_do_grafo"]
    av = g["avaliacao"]
    farois = {d["dimensao"]: d["farol"] for d in av["dimensoes"]}
    assert farois["Custo"] == "amarelo" and farois["Risco"] == "amarelo"
    assert av["veredito"] == "Prosseguir com ressalvas"
    assert "sem medição" in g["resposta"]
    s = _responder(api, rito_id, escolha="R", prazo="2026-12-10", dono="Bruno Alves")
    assert s["estado"] == "concluido"
    abertas = [p for p in api.c.bib.acervo(tela.SLUG).pendencias if p.aberta]
    assert any("Medição do período 20/11/2026 ausente" in p.descricao for p in abertas)
    ressalvas = [p for p in abertas if p.descricao.startswith("Ressalva do G3")]
    assert ressalvas and all(p.dono == "Bruno Alves" for p in ressalvas)


def test_pedido_em_aberto_entra_como_mudanca(api):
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
    rito_id = _ciclo(api).json()["id"]
    g = api.get(f"/ritos/{rito_id}", params={"completo": True}).json()["estado_do_grafo"]
    assert len(g["dados"]["mudancas"]) == 1
    mud = next(d for d in g["avaliacao"]["dimensoes"] if d["dimensao"] == "Mudanças em aberto")
    assert mud["farol"] == "amarelo" and "aguardando decisão" in mud["evidencia"]


@pytest.mark.parametrize(
    "troca, trecho",
    [
        ({"data_corte": "2027-01-31"}, "no futuro"),
        ({"fonte_contingencia": None}, "fonte_contingencia"),
        ({"registro_riscos": "CTL-001 v1"}, "05-riscos"),
        ({"gp": "eu"}, "não nomeia"),
        ({"riscos": [RISCOS[0], RISCOS[0]]}, "duas vezes"),
        ({"data_corte": "ontem"}, "data_corte"),
    ],
)
def test_entrada_incoerente_volta_com_o_problema(api, troca, trecho):
    r = _ciclo(api, **troca)
    assert r.status_code == 422 and trecho in r.text, r.text


def test_abrir_o_ciclo_pede_operar_e_projeto_que_existe(api):
    assert api.post("/ritos/controle", api.auditor, json={}).status_code == 403
    assert _ciclo(api, projeto="nao-existe").status_code == 404
