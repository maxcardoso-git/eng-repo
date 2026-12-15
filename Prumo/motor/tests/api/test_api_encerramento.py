"""Encerramento (G4): o checklist do G4 sai do que está registrado; sem revisão de benefício (ou
sem quem mede, quando e com qual métrica) não encerra; a medição futura do benefício, as lições e
os riscos residuais viram pendências com dono; o portão G4 aparece no painel."""

from __future__ import annotations

import pytest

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
    a.refs = tela.montar_projeto(a.c.bib)
    a.post(
        f"/projetos/{tela.SLUG}/linha-de-base",
        json={
            "ont": 2_000_000,
            "vigente_desde": "2026-08-01",
            "fonte": a.refs["linha_de_base"],
            "motivo": "linha de base aprovada no G1",
        },
    )
    a.post(
        f"/projetos/{tela.SLUG}/medicoes",
        json={
            "data_corte": "2026-11-15",
            "vp": 2_000_000,
            "va": 2_000_000,
            "cr": 2_100_000,
            "fonte": a.refs["status"],
            "formula_ent": "DESVIO_PONTUAL",
            "justificativa_ent": "desvio pontual de fim de projeto, encerrado",
        },
    )
    a.post(
        f"/projetos/{tela.SLUG}/riscos",
        json={
            "codigo": "R-07",
            "descricao": "Rate limit do gateway em produção → degradação do portal",
            "nota_p": 2,
            "nota_i": 3,
            "dono": "Bruno Alves",
            "data": "2026-11-15",
            "fonte": a.refs["registro_riscos"],
        },
    )
    return a


def _entregas_aceitas(api):
    base = RefVersao.ler(api.refs["eap"])
    exe = {}
    for nome, tipo in (
        ("Relatório de testes final", "testes-final"),
        ("Termo de aceite final", "aceite-final"),
    ):
        exe[nome] = str(
            api.c.bib.publicar(
                tela.SLUG,
                PedidoPublicacao(
                    documento=nome,
                    motivador=Motivador(CategoriaMotivador.CADENCIA, "entrega final"),
                    autor=tela.GP,
                    conteudo=f"# {nome}\n",
                    classificacao=Classificacao.CONFIDENCIAL_CLIENTE,
                    bases=(base,),
                    tema=Tema.EXECUCAO,
                    tipo=tipo,
                ),
            ).ref
        )
    rota = f"/projetos/{tela.SLUG}/entregas"
    for corpo in (
        {
            "evento": "planejada",
            "data": "2026-08-01",
            "fonte": api.refs["linha_de_base"],
            "nome": "Portal completo",
            "valor": 2_000_000,
            "regra": "0/100",
        },
        {"evento": "verificada", "data": "2026-11-10", "fonte": exe["Relatório de testes final"]},
        {
            "evento": "aceita",
            "data": "2026-11-12",
            "fonte": exe["Termo de aceite final"],
            "quem": "Paula Reis",
        },
    ):
        assert api.post(rota, json={"codigo": "E-01", **corpo}).status_code == 201


def _encerrar(api, **troca):
    corpo = {
        "projeto": tela.SLUG,
        "data": "2026-11-20",
        "gp": tela.GP,
        "alcada": "patrocinador",
        **troca,
    }
    return api.post("/ritos/encerramento", json=corpo)


COMPLETO = {
    "beneficio": {
        "quem_mede": "Paula Reis",
        "quando": "2027-05-31",
        "metrica": "chamados de exportação manual por mês (meta: −80%)",
    },
    "licoes": [
        {
            "licao": "Rate limit do gateway definido tarde demais travou o teste de carga",
            "acao": "exigir política de rate limit no G1Q dos próximos projetos",
            "dono": "Ana Souza",
        }
    ],
    "residuais": [{"codigo": "R-07", "dono_operacional": "Equipe de sustentação"}],
    "contratos": "contrato encerrado; nenhum pleito aberto (CTL-001 v1)",
    "transferencia": "acervo entregue à operação, catálogo como porta de entrada",
    "revisor_independente": "Marta Lins",
}


def _estado(api, r):
    return api.get(f"/ritos/{r.json()['id']}", params={"completo": True}).json()["estado_do_grafo"]


def test_sem_revisao_de_beneficio_nao_encerra(api):
    _entregas_aceitas(api)
    r = _encerrar(api)
    assert r.status_code == 202, r.text
    g = _estado(api, r)
    assert g["avaliacao"]["veredito"] == "Não encerrar ainda"
    beneficio = next(c for c in g["avaliacao"]["checklist"] if "benefício" in c["item"])
    assert beneficio["bloqueia"] and not beneficio["ok"]
    assert g["alternativas"]["recomendada"] == "N"
    s = api.post(
        f"/ritos/{r.json()['id']}/respostas",
        json={
            "escolha": "N",
            "quem": "Carlos Lima",
            "papel": "patrocinador",
            "prazo": "2026-12-15",
        },
    )
    assert s.status_code == 202
    abertas = [p for p in api.c.bib.acervo(tela.SLUG).pendencias if p.aberta]
    assert any(p.descricao.startswith("Falta para encerrar: Revisão de benefício") for p in abertas)


def test_encerra_e_o_beneficio_fica_com_quem_mede(api):
    _entregas_aceitas(api)
    r = _encerrar(api, **COMPLETO)
    g = _estado(api, r)
    assert g["avaliacao"]["veredito"] == "Recomendo encerrar", g["avaliacao"]["checklist"]
    relatorio = RefVersao.ler(g["publicados"]["relatorio"])
    acervo = api.c.bib.acervo(tela.SLUG)
    assert acervo.artefato(relatorio.id).tema is Tema.ENCERRAMENTO
    texto = acervo.versao(relatorio).conteudo
    for secao in (
        "Escopo entregue",
        "Custo real × linha de base",
        "Revisão de benefício",
        "Lições",
    ):
        assert secao in texto
    s = api.post(
        f"/ritos/{r.json()['id']}/respostas",
        json={"escolha": "E", "quem": "Carlos Lima", "papel": "patrocinador"},
    )
    assert s.status_code == 202
    situacao = api.get(f"/ritos/{r.json()['id']}").json()
    assert situacao["estado"] == "concluido"
    abertas = {p.descricao: p for p in api.c.bib.acervo(tela.SLUG).pendencias if p.aberta}
    medir = abertas["Medir o benefício: chamados de exportação manual por mês (meta: −80%)"]
    assert medir.dono == "Paula Reis" and medir.prazo.isoformat() == "2027-05-31"
    assert any(d.startswith("Lição aprendida:") for d in abertas)
    assert abertas["Risco residual R-07 transferido à operação"].dono == "Equipe de sustentação"
    p = next(x for x in api.get("/painel").json()["projetos"] if x["slug"] == tela.SLUG)
    assert p["portao"]["gate"] == "G4"


def test_entrega_sem_aceite_segura_o_projeto_mas_nao_a_fase(api):
    r = _encerrar(api, **COMPLETO)  # sem entregas registradas: item sem lastro, não bloqueia
    assert _estado(api, r)["avaliacao"]["veredito"] == "Encerrar com ressalvas"
    rota = f"/projetos/{tela.SLUG}/entregas"
    api.post(
        rota,
        json={
            "codigo": "E-01",
            "evento": "planejada",
            "data": "2026-08-01",
            "fonte": api.refs["linha_de_base"],
            "nome": "Portal completo",
            "valor": 2_000_000,
            "regra": "0/100",
        },
    )
    assert _estado(api, _encerrar(api, **COMPLETO))["avaliacao"]["veredito"] == "Não encerrar ainda"
    fase = _estado(api, _encerrar(api, alcance="fase", **COMPLETO))
    assert fase["avaliacao"]["veredito"] == "Encerrar com ressalvas"


def test_decisao_contraria_pede_o_risco_aceito(api):
    r = _encerrar(api)
    s = api.post(
        f"/ritos/{r.json()['id']}/respostas",
        json={"escolha": "E", "quem": "Carlos Lima", "papel": "patrocinador"},
    )
    assert s.status_code == 202
    situacao = api.get(f"/ritos/{r.json()['id']}").json()
    assert situacao["estado"] == "aguardando"
    assert any("risco aceito" in p for p in situacao["pergunta"]["problemas"])


@pytest.mark.parametrize(
    "troca, trecho",
    [
        ({"data": "2026-12-31"}, "no futuro"),
        (
            {"residuais": [{"codigo": "R-99", "dono_operacional": "Equipe de sustentação"}]},
            "não é risco aberto",
        ),
        (
            {"beneficio": {"quem_mede": "Paula Reis", "quando": "2026-11-01", "metrica": "x"}},
            "depois do encerramento",
        ),
        ({"gp": "o time"}, "não nomeia"),
    ],
)
def test_entrada_incoerente_volta_com_o_problema(api, troca, trecho):
    r = _encerrar(api, **troca)
    assert r.status_code == 422 and trecho in r.text, r.text


def test_ciclo_de_controle_nao_conta_como_pedido_fora_da_base(api):
    api.post(
        "/ritos/controle",
        json={"projeto": tela.SLUG, "data_corte": "2026-11-15", "gp": tela.GP, "alcada": "CCB"},
    )
    p = next(x for x in api.get("/painel").json()["projetos"] if x["slug"] == tela.SLUG)
    assert p["pedidos_fora_da_base"] == 0 and p["decisao_pendente"] is True
