"""Importar o registro de riscos de um documento: tabela lida sem IA, documento sem tabela lido pela
IA com trecho e números conferidos; conversões pelo método (§5.1 e §5.2), declaradas; o que não se
lê fica em branco com o problema; nada grava sem confirmar, e confirmar é tudo ou nada."""

from __future__ import annotations

import pytest

from prumo_motor.api.importar_riscos import (
    ler_probabilidade,
    ler_tabelas,
    nota_da_probabilidade,
    nota_do_impacto,
)
from prumo_motor.biblioteca.modelo import (
    CategoriaMotivador,
    Classificacao,
    Motivador,
    RefVersao,
    Tema,
)
from prumo_motor.biblioteca.operacoes import PedidoPublicacao
from prumo_motor.exemplos import tela_exportacao as tela
from prumo_motor.ia.adaptador import IAIndisponivel

# HOJE dos testes: 20/11/2026


def _linha(*celulas: str) -> str:
    return "| " + " | ".join(celulas) + " |"


# o cabeçalho de `prumo-riscos/templates/registro-riscos.md`, com a linha de modelo vazia
CABECALHO = [
    "**ID**",
    "**Causa → evento → efeito**",
    "**Tipo**",
    "**Cat.**",
    "**P (1–5)**",
    "**I custo**",
    "**I prazo**",
    "**I escopo**",
    "**Score**",
    "**Gatilho**",
    "**Dono**",
    "**Estratégia**",
    "**Ação / custo da resposta**",
    "**Reserva?**",
    "**Status**",
]
TEMPLATE = "\n".join(
    [
        "# Registro de riscos — Portal",
        "",
        "## Registro",
        "",
        _linha(*CABECALHO),
        _linha(*["---"] * len(CABECALHO)),
        _linha(
            "R-01",
            "",
            "Ameaça / Oportunidade",
            "Téc/Org/Ext/Custo",
            "",
            "",
            "",
            "",
            "P×I máx.",
            "",
            "",
            "",
            "",
            "Cont./não",
            "Ativo",
        ),
        _linha(
            "R-3",
            "Fornecedor sem SLA → indisponibilidade no go-live → multa contratual",
            "Ameaça",
            "Ext",
            "4",
            "3",
            "5",
            "2",
            "20",
            "aviso do fornecedor",
            "Ana Souza",
            "Mitigar",
            "contrato de suporte, R$ 12 mil",
            "Cont.",
            "Ativo",
        ),
        _linha(
            "R-04",
            "Rotatividade do time → perda de conhecimento → retrabalho",
            "Ameaça",
            "Org",
            "2",
            "2",
            "2",
            "1",
            "4",
            "saída de pessoa-chave",
            "o time",
            "aceitar",
            "",
            "não",
            "Encerrado",
        ),
    ]
)
PROSA = """\
# Registro de riscos — Portal

R-05 — Por causa da migração de dados sem ensaio, pode ocorrer perda de histórico no corte, o que
resultaria em retrabalho de conciliação. Probabilidade 65%; impacto estimado em R$ 80 mil. Dono:
Bruno Alves. Estratégia: mitigar com ensaio de carga.
"""
LIDO_PELA_IA = {
    "riscos": [
        {
            "codigo": "R-05",
            "descricao": "migração sem ensaio → perda de histórico → retrabalho de conciliação",
            "probabilidade": "65%",
            "impacto": "R$ 80 mil",
            "dono": "Bruno Alves",
            "estrategia": "mitigar",
            "resposta": "ensaio de carga",
            "situacao": None,
            "trecho": "Probabilidade 65%; impacto estimado em R$ 80 mil",
        }
    ]
}


@pytest.fixture
def api(montar_api):
    a = montar_api(gravacoes={"importar_riscos": LIDO_PELA_IA})
    a.refs = tela.montar_projeto(a.c.bib)
    return a


def _base(api, ont=2_000_000):
    r = api.post(
        f"/projetos/{tela.SLUG}/linha-de-base",
        json={
            "ont": ont,
            "vigente_desde": "2026-08-01",
            "fonte": api.refs["linha_de_base"],
            "motivo": "linha de base aprovada no G1",
        },
    )
    assert r.status_code == 201, r.text


def _publicar_ris(api, conteudo: str, nome="Registro de riscos importado") -> str:
    return str(
        api.c.bib.publicar(
            tela.SLUG,
            PedidoPublicacao(
                documento=nome,
                motivador=Motivador(CategoriaMotivador.CADENCIA, "registro do cliente"),
                autor=tela.GP,
                conteudo=conteudo,
                classificacao=Classificacao.CONFIDENCIAL_CLIENTE,
                bases=(RefVersao.ler(api.refs["eap"]),),
                tema=Tema.RISCOS,
                tipo="registro-riscos-cliente",
            ),
        ).ref
    )


def _ler(api, fonte):
    return api.post(f"/projetos/{tela.SLUG}/riscos/importacao", json={"fonte": fonte})


def _itens(r):
    return {x["codigo"]: x for x in r.json()["itens"]}


# --- o método ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("p", "nota"), [(0.05, 1), (0.10, 1), (0.11, 2), (0.30, 2), (0.50, 3), (0.65, 4), (0.81, 5)]
)
def test_faixas_da_probabilidade(p, nota):
    assert nota_da_probabilidade(p) == nota


@pytest.mark.parametrize(
    ("f", "nota"), [(0.05, 1), (0.10, 2), (0.24, 2), (0.38, 3), (0.75, 4), (1.0, 4), (1.01, 5)]
)
def test_faixas_do_impacto_em_fracao_de_t(f, nota):
    assert nota_do_impacto(f) == nota


@pytest.mark.parametrize(
    ("celula", "nota", "problema"),
    [("4", 4, None), ("65%", 4, None), ("0,65", 4, None), ("0.2", 2, None), ("Alta", None, "P:")],
)
def test_probabilidade_como_escrita(celula, nota, problema):
    lida, _, prob = ler_probabilidade(celula)
    assert lida == nota and (prob or "").startswith(problema or "")


# --- tabela, sem IA ----------------------------------------------------------------------------


def test_registro_do_exemplo_converte_pelo_t_da_linha_de_base(api):
    _base(api)
    r = _ler(api, api.refs["registro_riscos"])
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["metodo"] == "tabela" and corpo["tolerancia"]["valor"] == 200_000
    assert "default" in corpo["tolerancia"]["origem"]
    itens = _itens(r)
    assert [(k, v["nota_p"], v["nota_i"]) for k, v in itens.items()] == [
        ("R-07", 4, 4),
        ("R-12", 3, 3),
        ("R-18", 2, 4),
    ]
    r07 = itens["R-07"]
    assert r07["impacto"] == 150_000 and r07["estrategia"] == "mitigar"
    assert "P 65% → nota 4 (faixa 50–80%, §5.1)" in r07["conversoes"]
    assert any("75% de T" in x for x in r07["conversoes"])
    assert r07["trecho"].startswith("| R-07 |") and not r07["problemas"]
    assert not api.c.registro.riscos(tela.SLUG)  # ler não grava


def test_impacto_em_reais_sem_linha_de_base_fica_em_branco(api):
    r = _ler(api, api.refs["registro_riscos"])
    r07 = _itens(r)["R-07"]
    assert r.json()["tolerancia"] is None and r07["nota_i"] is None
    assert any("não tem linha de base" in p for p in r07["problemas"])
    assert r07["nota_p"] == 4  # a probabilidade não depende do T


def test_template_do_metodo_maior_impacto_e_o_que_nao_se_le(api):
    r = _ler(api, _publicar_ris(api, TEMPLATE))
    itens = _itens(r)
    assert set(itens) == {"R-03", "R-04"}  # a linha de modelo vazia não entra; R-3 vira R-03
    r03 = itens["R-03"]
    assert (r03["nota_p"], r03["nota_i"]) == (4, 5)
    assert "I = o maior entre custo 3, prazo 5, escopo 2 (matriz P×I)" in r03["conversoes"]
    assert r03["dono"] == "Ana Souza" and r03["estrategia"] == "mitigar"
    assert r03["resposta"] == "contrato de suporte, R$ 12 mil"
    r04 = itens["R-04"]
    assert r04["situacao"] == "encerrado" and r04["dono"] is None
    assert any("não nomeia uma pessoa" in p for p in r04["problemas"])


@pytest.mark.parametrize(
    ("fonte", "trecho"),
    [("CUS-001 v1", "não é registro de riscos"), ("RIS-009 v1", "não está no catálogo")],
)
def test_fonte_que_nao_e_registro_de_riscos(api, fonte, trecho):
    r = _ler(api, fonte)
    assert r.status_code == 422 and trecho in r.text


def test_ler_tabelas_ignora_tabela_sem_p_ou_i():
    texto = "| ID | Marco |\n|---|---|\n| R-01 | Kickoff |\n"
    assert ler_tabelas(texto, None) == []


# --- sem tabela, pela IA ------------------------------------------------------------------------


def test_documento_em_prosa_e_lido_pela_ia_com_trecho_conferido(api):
    _base(api)
    r = _ler(api, _publicar_ris(api, PROSA))
    assert r.status_code == 200, r.text
    assert r.json()["metodo"] == "ia"
    r05 = _itens(r)["R-05"]
    assert (r05["nota_p"], r05["nota_i"], r05["impacto"]) == (4, 3, 80_000)
    assert any("40% de T" in x for x in r05["conversoes"])
    # o código não está no trecho citado: o rascunho avisa, não esconde
    assert any("não está no trecho" in p for p in r05["problemas"])


def test_ia_que_cita_trecho_inexistente_nao_passa(montar_api):
    inventado = {
        "riscos": [{**LIDO_PELA_IA["riscos"][0], "trecho": "Probabilidade 90%; impacto R$ 1 mi"}]
    }
    api = montar_api(gravacoes={"importar_riscos": inventado})
    api.refs = tela.montar_projeto(api.c.bib)
    r = _ler(api, _publicar_ris(api, PROSA))
    assert r.status_code == 502 and "não está no documento" in r.text


def test_sem_tabela_e_sem_ia_configurada(montar_api):
    class SemChave:
        modelo = "nenhum"

        def chamar(self, *a, **k):
            raise IAIndisponivel("defina a chave da IA")

    api = montar_api(motor=SemChave())
    api.refs = tela.montar_projeto(api.c.bib)
    r = _ler(api, _publicar_ris(api, PROSA))
    assert r.status_code == 503 and "registre os riscos à mão" in r.text


# --- confirmar: tudo ou nada --------------------------------------------------------------------


def _confirmar(api, fonte, itens, data="2026-11-15"):
    return api.post(
        f"/projetos/{tela.SLUG}/riscos/importacao/confirmar",
        json={"fonte": fonte, "data": data, "itens": itens},
    )


def test_confirmar_grava_o_rascunho_revisado_e_o_painel_le(api):
    _base(api)
    fonte = api.refs["registro_riscos"]
    itens = list(_itens(_ler(api, fonte)).values())
    r = _confirmar(api, fonte, itens)
    assert r.status_code == 201, r.text
    assert r.json()["registrados"] == ["R-07", "R-12", "R-18"]
    riscos = {x.codigo: x for x in api.c.registro.riscos(tela.SLUG)}
    assert riscos["R-07"].fonte == fonte and riscos["R-07"].registrado_por
    de_novo = _itens(_ler(api, fonte))
    assert all(x["ja_registrado"] and x["igual_ao_registrado"] for x in de_novo.values())


def test_um_problema_e_nada_entra(api):
    _base(api)
    fonte = api.refs["registro_riscos"]
    itens = list(_itens(_ler(api, fonte)).values())
    itens[1] = {**itens[1], "nota_p": None}
    itens[2] = {**itens[2], "com_resposta": True, "resposta": None}
    r = _confirmar(api, fonte, itens)
    assert r.status_code == 422, r.text
    assert "R-12" in r.text and "R-18: resposta" in r.text
    assert not api.c.registro.riscos(tela.SLUG)


def test_confirmar_materializado_abre_a_questao_e_pede_operar(api):
    _base(api)
    fonte = api.refs["registro_riscos"]
    r07 = _itens(_ler(api, fonte))["R-07"]
    r = _confirmar(api, fonte, [{**r07, "situacao": "materializado"}])
    assert r.status_code == 201, r.text
    pend = [p for p in api.c.bib.acervo(tela.SLUG).pendencias if "R-07" in p.descricao]
    assert pend and "questão" in pend[0].descricao
    negado = api.post(
        f"/projetos/{tela.SLUG}/riscos/importacao", api.auditor, json={"fonte": fonte}
    )
    assert negado.status_code == 403


DO_PEDIDO = "\n".join(
    [
        "# Riscos criados pelo pedido — Tela de exportação",
        "",
        "IDs provisórios: o dono do registro de riscos atribui o ID definitivo.",
        "",
        _linha("ID", "Causa", "Evento", "Efeito", "P", "I", "EMV", "Resposta sugerida", "Dono"),
        _linha(*["---"] * 9),
        _linha(
            "R-novo-1",
            "volume de exportação desconhecido",
            "timeout no relatório",
            "retrabalho da consulta",
            "4 → 65% [tabela §5.1]",
            "3 → R$ 76.000 [38% de T]",
            "R$ 49.400 [P × I]",
            "mitigar com paginação",
            "Bruno Alves",
        ),
    ]
)


def test_ris_do_rito_de_pedido_com_id_provisorio(api):
    _base(api)
    fonte = _publicar_ris(api, DO_PEDIDO, "Riscos criados pelo pedido")
    r = _ler(api, fonte)
    assert r.status_code == 200 and r.json()["metodo"] == "tabela", r.text
    item = _itens(r)["R-novo-1"]
    assert (item["nota_p"], item["nota_i"], item["impacto"]) == (4, 3, 76_000)
    assert item["descricao"] == (
        "volume de exportação desconhecido → timeout no relatório → retrabalho da consulta"
    )
    assert item["estrategia"] == "mitigar" and item["resposta"] == "com paginação"
    assert not item["codigo_definitivo"] and "provisório" in item["problemas"][0]
    assert _confirmar(api, fonte, [item]).status_code == 422  # sem o código definitivo, não
    r = _confirmar(api, fonte, [{**item, "codigo": "R-21"}])
    assert r.status_code == 201 and r.json()["registrados"] == ["R-21"], r.text
