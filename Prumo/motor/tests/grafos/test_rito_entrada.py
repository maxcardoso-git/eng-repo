"""Ritos de entrada (Abertura → G0, Assunção → GA), ponta a ponta, com a IA gravada.

O rito é escolhido por evidência, não por quem pede; cada trecho citado pela IA é conferido na
fonte; o checklist do portão é avaliado por código; o patrocinador decide (e, no GA, fixa o marco).
"""

from __future__ import annotations

from datetime import date
from typing import Any, get_args

import pytest

from prumo_motor.biblioteca.modelo import Conclusao, Estado, Precedencia, RefVersao, TipoPendencia
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.dominio.roteamento import TipoFatoExecucao
from prumo_motor.exemplos import ritos_de_entrada as ex
from prumo_motor.grafos.comum import canonizar_fontes, premissa
from prumo_motor.grafos.entrada import declarada_que_cobre, declarada_repetida
from prumo_motor.grafos.entrada_esquemas import (
    FonteIlegivel,
    LacunaProposta,
    Mandato,
    RiscosIniciais,
    RotuloPrecedencia,
    TipoFato,
)
from prumo_motor.grafos.entrada_texto import DECLARACAO_DE_CORTE
from prumo_motor.grafos.esquemas import Leitura, validar_leitura
from prumo_motor.grafos.rito import EntradaRecusada, RitoNaoAguarda
from prumo_motor.ia.adaptador import FalhaIA

ATENDIDO, FALTA, A_DECIDIR = "✓", "✗", "a decidir neste portão"


def _conteudo(bib: Biblioteca, slug: str, ref: str) -> str:
    a = bib.acervo(slug).artefato(RefVersao.ler(ref).id)
    assert a is not None
    return a.ultima.conteudo


def _estado(bib: Biblioteca, slug: str, ref: str) -> Estado:
    a = bib.acervo(slug).artefato(RefVersao.ler(ref).id)
    assert a is not None
    return a.estado


def _item(s, chave: str) -> dict[str, Any]:
    return next(i for i in s.estado["portao"]["itens"] if i["chave"] == chave)


def _so_fontes(m: Mandato | RiscosIniciais, nomes: set[str]):
    """Gravação restrita às fontes do cenário: o que cita fonte ausente sai (ou perde a fonte)."""
    dados = m.model_dump(mode="json")

    def tem(x: dict | None) -> bool:
        return x is not None and x.get("fonte") in nomes

    if isinstance(m, RiscosIniciais):
        for r in dados["riscos"]:
            if not tem(r):
                r["fonte"] = r["trecho"] = None
        return RiscosIniciais.model_validate(dados)
    for campo, v in dados.items():
        if isinstance(v, list) and v and isinstance(v[0], dict) and "fonte" in v[0]:
            dados[campo] = [x for x in v if tem(x)]
        elif isinstance(v, dict) and "fonte" in v and not tem(v):
            dados[campo] = None
    return Mandato.model_validate(dados)


# --- Abertura: contrato assinado, início futuro ---------------------------------------------


def test_abertura_sai_como_no_cenario(bib, montar_entrada, tmp_path):
    rito, motor = montar_entrada(bib)
    s = rito.iniciar(ex.ABERTURA)

    # Evidência decide: início futuro com fonte, nenhum fato de execução → Abertura, sem pergunta.
    assert s.estado["rito"] == "abertura" and s.estado["escolha"]["acao"] == "RODAR_RITO"
    assert s.estado["evidencias"]["inicio"]["ok"]
    assert s.aguardando == "decisao"

    # T = 10% × teto; R-01 alto (nota de impacto 4), sem resposta: risco 🟡, não 🔴.
    assert s.estado["t"]["valor"] == pytest.approx(120_000)
    r01 = s.estado["riscos"][0]
    assert (r01["id"], r01["p"], r01["impacto"], r01["emv"]) == pytest.approx(
        ("R-01", 0.65, 90_000, 58_500)
    )
    p = s.estado["portao"]
    assert p["gate"] == "G0" and p["veredito_nome"] == "COM_RESSALVAS"
    assert p["texto"] == "Iniciar com ressalvas"
    assert _item(s, "termo")["atendimento"] == A_DECIDIR  # aprova o patrocinador no portão
    assert all(_item(s, k)["atendimento"] == ATENDIDO for k in ("alcada", "teto", "riscos"))
    assert [d["farol"] for d in p["dimensoes"]] == ["🟢", "🟡"]
    assert "[SEM ASSEGURAÇÃO INDEPENDENTE]" in p["ressalvas"]
    assert p["nao_aplicaveis"] == []

    pub = s.estado["publicados"]
    assert set(pub) == {"termo", "constituicao", "contexto", "riscos", "custos", "checklist"}
    assert RefVersao.ler(pub["termo"]).id == "INI-001"  # termo de abertura é a raiz da árvore
    assert _estado(bib, "agenda-online", pub["termo"]) is Estado.EM_REVISAO
    assert "Pacotes de trabalho (linha de base) | [A ESTIMAR" in _conteudo(
        bib, "agenda-online", pub["custos"]
    )
    assert s.estado["varredura"]["conclusao"] == Conclusao.CONFIAVEL.value
    assert "## Entendi assim" in s.resposta and "Iniciar com ressalvas" in s.resposta
    assert len(motor.recebidos) == 4  # leitura, evidências, mandato, riscos — e mais nada

    s = rito.retomar("rito-1", ex.DECISAO_G0)
    assert s.concluido and not s.estado["contraria"]
    assert _estado(bib, "agenda-online", s.estado["ata"]) is Estado.APROVADO
    assert _estado(bib, "agenda-online", pub["termo"]) is Estado.APROVADO
    assert "Iniciar com ressalvas" in s.resposta and "G1" in s.resposta

    destino = bib.exportar("agenda-online", tmp_path)
    nomes = {x.name for x in destino.rglob("*.md")}
    assert "2026-11-20_termo-abertura_v1.md" in nomes, nomes
    assert {"CATALOGO.md", "HISTORICO.md"} <= nomes


def test_dois_riscos_altos_sem_resposta_seguram_o_g0(bib_memoria, montar_entrada):
    riscos = ex.RISCOS_ABERTURA.model_copy(deep=True)
    riscos.riscos[1].nota_i = 4  # agora dois altos sem resposta (limiar default: 2)
    rito, _ = montar_entrada(bib_memoria, mapear_riscos=riscos)
    s = rito.iniciar(ex.ABERTURA)
    p = s.estado["portao"]
    assert p["veredito_nome"] == "SEGURAR" and p["dimensoes"][1]["farol"] == "🔴"
    assert p["texto"].startswith("Recomendo não iniciar sem: risco 🔴")


# --- Assunção: entrega em produção e aditivo assinado ----------------------------------------


def test_assuncao_sai_como_no_cenario(bib, montar_entrada):
    rito, _ = montar_entrada(bib, "assuncao")
    s = rito.iniciar(ex.ASSUNCAO)
    slug = "portal-fornecedores"

    assert s.estado["rito"] == "assuncao"
    tipos = {f["tipo"] for f in s.estado["evidencias"]["fatos"]}
    assert tipos == {"entrega em produção", "aditivo assinado"}

    # O GA segura: a planilha do realizado foi declarada e não localizada.
    p = s.estado["portao"]
    assert p["gate"] == "GA" and p["veredito_nome"] == "SEGURAR"
    assert "Planilha do financeiro" in p["texto"] and "pendência #1" in p["texto"]
    assert _item(s, "marco")["atendimento"] == A_DECIDIR
    assert _item(s, "mandato")["atendimento"] == ATENDIDO
    assert p["dimensoes"][0]["farol"] == "🟡"  # ONT com fonte, saldo sem fonte
    assert p["nao_aplicaveis"] == ["G0", "G1", "G1Q"]
    assert "G3" in p["proximo"]

    # Inventário: fonte declarada (#1), capacidade, aceite do módulo. O consumo até o marco é o
    # que a planilha declarada sustenta: responde a #1, sem pendência em dobro.
    pend = bib.acervo(slug).pendencias
    assert [x.tipo for x in pend] == [
        TipoPendencia.FONTE_DECLARADA,
        TipoPendencia.LACUNA,
        TipoPendencia.LACUNA,
    ]
    assert pend[0].caminho_esperado == "99-fontes-externas/realizado-ate-outubro.xlsx"
    assert [x["numero"] for x in s.estado["pendencias"]] == [1, 2, 3]
    assert s.estado["pendencias"][0]["cobre"] == ["custo_incorrido"]

    pub = s.estado["publicados"]
    assert RefVersao.ler(pub["mapa"]).id == "INI-001"  # o mapa vem antes do termo
    lb = _conteudo(bib, slug, pub["custos"])
    assert DECLARACAO_DE_CORTE in lb and "**não se calcula**" in lb
    termo = _conteudo(bib, slug, pub["termo"])
    assert "## 5. O que este documento **não** afirma" in termo
    assert "`[ANTERIOR AO MARCO DE ASSUNÇÃO]`" in termo
    mapa = _conteudo(bib, slug, pub["mapa"])
    assert "**Declarado, não encontrado**" in mapa
    assert "| `prumo-custos` |" in mapa and "`FON-002 v1`; falta: pendência #1 |" in mapa
    assert "Custo incorrido até o marco | não consta das fontes → pendência #1" in lb

    # Decisão contrária: exige risco aceito; no GA, exige a data do marco.
    s = rito.retomar("rito-1", {**ex.DECISAO_GA, "risco_aceito": None})
    assert s.aguardando == "decisao" and "risco aceito" in " ".join(s.pergunta["problemas"])
    s = rito.retomar("rito-1", {**ex.DECISAO_GA, "data_marco": None})
    assert "data do marco" in " ".join(s.pergunta["problemas"])
    s = rito.retomar("rito-1", ex.DECISAO_GA)
    assert s.concluido and s.estado["contraria"]
    ata = _conteudo(bib, slug, s.estado["ata"])
    assert "| **Data do marco de assunção** | **2026-12-01** |" in ata
    assert "## Risco aceito" in ata
    assert _estado(bib, slug, pub["termo"]) is Estado.APROVADO
    assert any(a["origem"] == "registrar_decisao" for a in s.estado["achados"])
    assert "Marco de assunção: **2026-12-01**" in s.resposta


def test_assuncao_sem_fonte_declarada_assume_com_ressalvas(bib_memoria, montar_entrada):
    rito, _ = montar_entrada(bib_memoria, "assuncao")
    s = rito.iniciar(ex.ASSUNCAO.model_copy(update={"fontes_declaradas": []}))
    p = s.estado["portao"]
    assert p["veredito_nome"] == "COM_RESSALVAS" and p["texto"] == "Assumir com ressalvas"
    assert not p["condicoes"]


def test_sem_mandato_vigente_o_ga_vai_no_maximo_a_com_ressalvas(bib_memoria, montar_entrada):
    mandato = ex.MANDATO_ASSUNCAO.model_copy(update={"mandato_vigente": None})
    rito, _ = montar_entrada(bib_memoria, "assuncao", levantar_mandato=mandato)
    s = rito.iniciar(ex.ASSUNCAO.model_copy(update={"fontes_declaradas": []}))
    assert _item(s, "mandato")["atendimento"] == FALTA
    assert "[SEM MANDATO RASTREÁVEL]" in _item(s, "mandato")["evidencia"]
    assert s.estado["portao"]["veredito_nome"] == "COM_RESSALVAS"


# --- escolha do rito: por evidência, nunca por declaração -------------------------------------


def test_inicio_passado_sem_fato_pergunta_e_fonte_nova_reabre_a_evidencia(bib, montar_entrada):
    so_contrato = ex.ASSUNCAO.model_copy(update={"fontes": [ex.CONTRATO_PORTAL]})
    rito, motor = montar_entrada(
        bib,
        "assuncao",
        levantar_evidencias=[ex.EVIDENCIAS_SO_CONTRATO, ex.EVIDENCIAS_ASSUNCAO],
    )
    s = rito.iniciar(so_contrato.model_copy(update={"marco_proposto": None}))
    assert s.aguardando == "rito"
    assert s.pergunta["hipotese"] == "Abertura"
    assert "Pergunta" in s.resposta and "Na dúvida entre as duas, Assunção" in s.resposta
    acervo = bib.acervo("portal-fornecedores")
    assert [a.id for a in acervo.todos()] == ["FON-001"]  # só as fontes, nada construído

    s = rito.retomar(
        "rito-1",
        {
            "quem": "Jorge Prado",
            "fontes": [x.model_dump(mode="json") for x in (ex.ADITIVO_PORTAL, ex.RELATORIO_PORTAL)],
        },
    )
    assert s.estado["rito"] == "assuncao" and s.aguardando == "decisao"
    assert len(motor.chamadas("levantar_evidencias")) == 2
    assert len(motor.chamadas("ler_pedido")) == 1  # a leitura não se repete
    assert len(s.estado["fontes"]) == 3


def test_abertura_com_fato_de_execucao_e_recusada(bib_memoria, montar_entrada):
    """Contradição: o pedido diz que é projeto novo, a fonte mostra entrega em produção."""
    pedido = "Projeto novo: os serviços ainda vão começar. Precisamos abrir no escritório."
    evid = ex.EVIDENCIAS_ASSUNCAO.model_copy(
        update={"declaracao_inicio": "futuro", "declaracao_trecho": "os serviços ainda vão começar"}
    )
    rito, _ = montar_entrada(bib_memoria, "assuncao", levantar_evidencias=evid)
    s = rito.iniciar(ex.ASSUNCAO.model_copy(update={"pedido": pedido}))
    assert s.aguardando == "rito" and s.estado["escolha"]["acao"] == "EXPOR_CONTRADICAO"
    assert "Contradição" in s.resposta and "FON-001 v1" in s.pergunta["contradicao"]

    s = rito.retomar("rito-1", {"escolha": "abertura", "quem": "Jorge Prado"})
    assert s.aguardando == "rito" and "fato de execução" in s.pergunta["problemas"][0]
    s = rito.retomar("rito-1", {"escolha": "assuncao", "quem": "Jorge Prado"})
    assert s.estado["rito"] == "assuncao" and s.aguardando == "decisao"


def test_assuncao_por_declaracao_sem_fato_bloqueia_o_ga(bib_memoria, montar_entrada):
    nomes = {ex.CONTRATO_PORTAL.nome}
    rito, _ = montar_entrada(
        bib_memoria,
        "assuncao",
        levantar_evidencias=ex.EVIDENCIAS_SO_CONTRATO,
        levantar_mandato=_so_fontes(ex.MANDATO_ASSUNCAO, nomes),
        mapear_riscos=_so_fontes(ex.RISCOS_ASSUNCAO, nomes),
    )
    entrada = ex.ASSUNCAO.model_copy(
        update={"fontes": [ex.CONTRATO_PORTAL], "fontes_declaradas": [], "marco_proposto": None}
    )
    s = rito.iniciar(entrada)
    s = rito.retomar("rito-1", {"escolha": "assuncao", "quem": "Jorge Prado"})
    assert s.estado["fato_declarado"]
    p = s.estado["portao"]
    assert p["veredito_nome"] == "SEGURAR"
    assert any("fato de execução com fonte" in c for c in p["condicoes"])
    assert any(x["chave"] == "fato_execucao" for x in s.estado["pendencias"])
    # sem aditivo, sem ONT com fonte: T não existe, riscos ficam em notas
    assert s.estado["t"] is None and s.estado["riscos"][0]["impacto"] is None


# --- conferência: trecho na fonte, número no trecho ----------------------------------------


def test_trecho_que_nao_confere_vira_lacuna_e_falta_no_checklist(bib_memoria, montar_entrada):
    mandato = ex.MANDATO_ABERTURA.model_copy(deep=True)
    for a in mandato.alcada:
        a.trecho = "acima de R$ 50.000,00 decide a diretoria"  # não está no contrato
    rito, _ = montar_entrada(bib_memoria, levantar_mandato=mandato)
    s = rito.iniciar(ex.ABERTURA)
    assert _item(s, "alcada")["atendimento"] == FALTA
    assert "[SEM ALÇADA FORMALIZADA]" in _item(s, "alcada")["evidencia"]
    assert s.estado["portao"]["veredito_nome"] == "SEGURAR"
    assert "[SEM ALÇADA FORMALIZADA]" in s.estado["portao"]["natureza"]
    assert any(x["chave"] == "alcada" for x in s.estado["pendencias"])
    assert any("alcada[1]" in a["descricao"] for a in s.estado["achados"])


def test_teto_com_numero_que_nao_confere_nao_vira_teto(bib_memoria, montar_entrada):
    mandato = ex.MANDATO_ABERTURA.model_copy(deep=True)
    assert mandato.teto is not None
    mandato.teto.valor = 1_500_000  # o trecho diz R$ 1.200.000,00
    rito, _ = montar_entrada(bib_memoria, levantar_mandato=mandato)
    s = rito.iniciar(ex.ABERTURA)
    assert _item(s, "teto")["atendimento"] == FALTA
    assert s.estado["portao"]["dimensoes"][0]["farol"] == "🔴"
    assert s.estado["t"] is None  # sem teto com fonte, T não existe


# --- leitura e inventário: o que as fontes respondem não volta como pergunta nem em dobro ------


def test_leitura_do_pedido_e_feita_contra_as_fontes(bib_memoria, montar_entrada):
    """Sem as fontes, a leitura pergunta o que elas já respondem e assume o contrário delas."""
    rito, motor = montar_entrada(bib_memoria, "assuncao")
    rito.iniciar(ex.ASSUNCAO)
    leitura = motor.chamadas("ler_pedido")[0].pedido
    for f in ex.ASSUNCAO.fontes:
        assert f'<fonte nome="{f.nome}"' in leitura
    assert "<declaradas_nao_localizadas>" in leitura
    assert ex.PLANILHA_DECLARADA.descricao in leitura
    assert "não é bloqueante nem premissa" in leitura
    assert "<declaradas_nao_localizadas>" in motor.chamadas("levantar_mandato")[0].pedido


# Leitura da execução real de 2026-12-11 (GA, Claude Opus), resumida: repete números das fontes.
LEITURA_REAL = Leitura(
    titulo_curto="Assumir o Portal de Fornecedores",
    pedido="Que o escritório assuma a gestão do Portal de Fornecedores, projeto já em andamento.",
    necessidade="Retomar a gestão com uma visão confiável do estado atual. As fontes dão o valor "
    "global de R$ 2.700.000,00, a vigência até 30/06/2027 e a alçada: até R$ 100.000,00 decide o "
    "gestor do contrato, acima disso o comitê de suprimentos.",
    dor="O módulo de cadastro está em produção desde 10/09/2026 sem termo de aceite formal. A "
    "Cláusula 7 exige notificação em até 30 dias do fato.",
    para_quem="Jorge Prado, gestor do contrato 112/2025 pela Metalúrgica Vale Azul",
    solucao_embutida=False,
    bloqueantes=[
        {"pergunta": "Há cronograma aprovado até 30/06/2027?", "hipotese": "Não há."},
        {"pergunta": "Mudou algo entre outubro e hoje (20/11/2026)?", "hipotese": "Não mudou."},
    ],
    premissas=["O time segue com 6 pessoas.", "Não há aditivo além do assinado em 15/07/2026."],
)


def test_leitura_com_numero_das_fontes_passa_e_com_numero_produzido_volta(
    bib_memoria, montar_entrada
):
    """A leitura agora lê as fontes e repete números delas — pode. Produzir número, não (Art. 6)."""
    inventada = LEITURA_REAL.model_copy(
        update={"necessidade": "Saber o saldo: restam R$ 1,5 milhão, 44% do valor global."}
    )
    rito, motor = montar_entrada(bib_memoria, "assuncao", ler_pedido=[inventada, LEITURA_REAL])
    s = rito.iniciar(ex.ASSUNCAO)
    recebido = motor.chamadas("ler_pedido")[0].pedido
    assert validar_leitura(LEITURA_REAL, recebido) == []
    [leitura] = [c for c in s.estado["chamadas"] if c["no"] == "ler_pedido"]
    assert leitura["tentativas"] == 2
    assert "valor 'R$ 1,5 milhão' não está nas fontes nem no pedido" in leitura["recusas"][0][0]
    assert "valor '44%'" in leitura["recusas"][0][1]
    assert "R$ 2.700.000,00" in s.estado["leitura"]["necessidade"]


def test_lacuna_da_ia_que_repete_fonte_declarada_nao_vira_pendencia(bib_memoria, montar_entrada):
    repetida = LacunaProposta(
        descricao="Planilha do financeiro com o realizado até hoje. O e-mail cita a planilha, mas "
        "ela não foi anexada.",
        por_que_importa="sem ela não há custo incorrido",
        consequencia="envelope remanescente sem número",
        quem_tem="Área financeira da contratante",
    )
    mandato = ex.MANDATO_ASSUNCAO.model_copy(
        update={"lacunas": [*ex.MANDATO_ASSUNCAO.lacunas, repetida]}
    )
    rito, _ = montar_entrada(bib_memoria, "assuncao", levantar_mandato=mandato)
    s = rito.iniciar(ex.ASSUNCAO)
    descricoes = [x["descricao"] for x in s.estado["pendencias"]]
    assert len(descricoes) == 3
    assert not any("realizado até hoje" in d for d in descricoes)


@pytest.mark.parametrize(
    ("descricao", "repete"),
    [
        ("Planilha do financeiro com o realizado até hoje; não foi anexada", True),
        ("Planilha financeira do realizado de outubro", True),
        ("Planilha de cronograma do fornecedor", False),
        ("Termo de aceite do módulo de cadastro", False),
    ],
)
def test_lacuna_repetida_se_reconhece_pelas_palavras_da_declarada(descricao, repete):
    declaradas = [{**ex.PLANILHA_DECLARADA.model_dump(), "pendencia": 1}]
    assert (declarada_repetida(descricao, declaradas) == 1) is repete


def test_declarada_cobre_so_o_que_sustenta():
    declaradas = [{**ex.PLANILHA_DECLARADA.model_dump(), "pendencia": 1}]
    assert declarada_que_cobre("custo_incorrido", declaradas) == 1
    for chave in ("capacidade", "escopo_remanescente", "ont", "mandato_vigente", "patrocinador"):
        assert declarada_que_cobre(chave, declaradas) is None


def test_resposta_sem_recomendacao_repetida_e_com_a_dor_para_quem(bib_memoria, montar_entrada):
    rito, _ = montar_entrada(bib_memoria, "assuncao")
    s = rito.iniciar(ex.ASSUNCAO)
    assert "**Recomendação: Recomendo" not in s.resposta
    assert "**Recomendo não assumir sem:" in s.resposta
    assert "(para quem:" not in s.resposta
    assert "com entregas em andamento. Para quem: diretoria de suprimentos." in s.resposta


def test_recusa_da_validacao_fica_na_proveniencia(bib_memoria, montar_entrada):
    """A tentativa recusada também é entrada externa (Art. 1): o motivo fica registrado."""
    sem_heranca = ex.RISCOS_ASSUNCAO.model_copy(deep=True)
    for r in sem_heranca.riscos:
        r.categoria = "execucao"
    rito, _ = montar_entrada(
        bib_memoria, "assuncao", mapear_riscos=[sem_heranca, ex.RISCOS_ASSUNCAO]
    )
    s = rito.iniciar(ex.ASSUNCAO)
    [riscos] = [c for c in s.estado["chamadas"] if c["no"] == "mapear_riscos"]
    assert riscos["tentativas"] == 2 and len(riscos["recusas"]) == 1
    assert "herança" in " ".join(riscos["recusas"][0])
    checklist = _conteudo(bib_memoria, "portal-fornecedores", s.estado["publicados"]["checklist"])
    assert "Tentativas recusadas pela validação" in checklist
    assert "- mapear_riscos, tentativa 1:" in checklist


@pytest.mark.parametrize(
    ("da_ia", "fica"),
    [
        (
            "[PREMISSA A VALIDAR] Não há aditivo além do primeiro.",
            "Não há aditivo além do primeiro.",
        ),
        ("Não há aditivo além do primeiro. [A VALIDAR]", "Não há aditivo além do primeiro."),
        ("[A VALIDAR — Ana — 2026-12-25] O time segue alocado.", "O time segue alocado."),
        (
            "[DECLARADO — NÃO VERIFICADO] O projeto já está em andamento.",
            "[DECLARADO — NÃO VERIFICADO] O projeto já está em andamento.",
        ),
    ],
)
def test_premissa_sai_sem_a_marca_que_a_ia_pos(da_ia, fica):
    assert premissa(da_ia) == fica


def test_fonte_citada_pelo_ref_vale_como_o_nome(bib_memoria, montar_entrada):
    """Visto com a IA real: os riscos citavam `FON-003 v1` em vez do nome e a validação recusava
    a primeira resposta. O ref é a mesma fonte; o trecho continua conferido nela."""
    ref = {f.nome: f"FON-00{i} v1" for i, f in enumerate(ex.ASSUNCAO.fontes, 1)}
    pelo_ref = ex.RISCOS_ASSUNCAO.model_copy(deep=True)
    for r in pelo_ref.riscos:
        if r.fonte:
            r.fonte = ref[r.fonte]
    rito, _ = montar_entrada(bib_memoria, "assuncao", mapear_riscos=pelo_ref)
    s = rito.iniciar(ex.ASSUNCAO)
    [riscos] = [c for c in s.estado["chamadas"] if c["no"] == "mapear_riscos"]
    assert riscos["tentativas"] == 1 and riscos["recusas"] == []
    assert {x["fonte"] for x in riscos["saida"]["riscos"] if x["fonte"]} <= set(ref)
    assert s.estado["fontes"][ex.RELATORIO_PORTAL.nome]["ref"] == "FON-003 v1"


@pytest.mark.parametrize(
    ("citada", "vale"),
    [
        ("FON-003 v1", "Relatório de outubro"),
        ("FON-001", "Contrato 112/2025"),
        ("`FON-003 v1`", "Relatório de outubro"),
        ("  relatório de   OUTUBRO ", "Relatório de outubro"),
        ("FON-009 v1", "FON-009 v1"),  # não é fonte do rito: fica, e a validação recusa
    ],
)
def test_canonizar_fontes_so_troca_o_que_identifica_uma_fonte(citada, vale):
    fontes = {
        "Contrato 112/2025": {"ref": "FON-001 v1"},
        "Relatório de outubro": {"ref": "FON-003 v1"},
    }
    m = ex.RISCOS_ASSUNCAO.model_copy(deep=True)
    m.riscos[0].fonte = citada
    assert canonizar_fontes(m, fontes).riscos[0].fonte == vale
    assert m.riscos[0].fonte == citada  # a resposta original não muda


# --- marco de assunção: não há assunção retroativa --------------------------------------------


def test_marco_proposto_no_passado_e_recusado_na_entrada(bib_memoria, montar_entrada):
    rito, _ = montar_entrada(bib_memoria, "assuncao")
    marco = ex.ASSUNCAO.marco_proposto.model_copy(update={"data": date(2026, 11, 19)})
    with pytest.raises(EntradaRecusada, match=r"marco proposto \(2026-11-19\) já passou"):
        rito.iniciar(ex.ASSUNCAO.model_copy(update={"marco_proposto": marco}))


def test_data_do_marco_anterior_a_hoje_volta_com_o_problema(bib_memoria, montar_entrada):
    rito, _ = montar_entrada(bib_memoria, "assuncao")
    rito.iniciar(ex.ASSUNCAO)
    s = rito.retomar("rito-1", {**ex.DECISAO_GA, "data_marco": "2026-11-19"})
    assert s.aguardando == "decisao"
    assert "não há assunção retroativa" in " ".join(s.pergunta["problemas"])
    s = rito.retomar("rito-1", {**ex.DECISAO_GA, "data_marco": "2026-11-20"})  # hoje vale
    assert s.concluido


def test_cenario_para_hoje_conta_o_prazo_e_o_marco_do_dia():
    c = ex.para_hoje(ex.ASSUNCAO, date(2027, 3, 1))
    assert c.prazo_lacunas == date(2027, 3, 15)
    assert c.marco_proposto is not None and c.marco_proposto.data == date(2027, 3, 8)
    assert ex.para_hoje(ex.ABERTURA, date(2027, 3, 1)).marco_proposto is None


# --- decisão no portão ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("decisao", "problema"),
    [
        ({**ex.DECISAO_G0, "escolha": "prosseguir"}, "risco aceito"),
        ({**ex.DECISAO_G0, "data_marco": "2027-02-01"}, "data_marco é do GA"),
        ({**ex.DECISAO_G0, "quem": "prumo-gates"}, "escritório"),
        ({**ex.DECISAO_G0, "escolha": "talvez"}, "escolha"),
    ],
)
def test_decisao_invalida_volta_com_o_problema(bib_memoria, montar_entrada, decisao, problema):
    rito, _ = montar_entrada(bib_memoria)
    rito.iniciar(ex.ABERTURA)
    s = rito.retomar("rito-1", decisao)
    assert s.aguardando == "decisao"
    assert problema in " ".join(s.pergunta["problemas"])


def test_decisor_que_nao_e_o_patrocinador_das_fontes_vira_achado(bib_memoria, montar_entrada):
    rito, _ = montar_entrada(bib_memoria)
    rito.iniciar(ex.ABERTURA)
    s = rito.retomar("rito-1", {**ex.DECISAO_G0, "quem": "Rui Alves", "papel": "TI da rede"})
    assert s.concluido
    assert any(
        a["origem"] == "decidir" and "Rui Alves" in a["descricao"] for a in s.estado["achados"]
    )


def test_segurar_nao_aprova_o_termo(bib_memoria, montar_entrada):
    rito, _ = montar_entrada(bib_memoria)
    s = rito.iniciar(ex.ABERTURA)
    s = rito.retomar(
        "rito-1", {**ex.DECISAO_G0, "escolha": "segurar", "risco_aceito": "adiar o início"}
    )
    assert s.concluido
    assert _estado(bib_memoria, "agenda-online", s.estado["publicados"]["termo"]) is (
        Estado.EM_REVISAO
    )


# --- falha e retomada ---------------------------------------------------------------------------


def test_falha_na_publicacao_retoma_sem_duplicar(bib_memoria, montar_entrada, monkeypatch):
    """O nó que publica e cai antes do checkpoint roda de novo: nada sai em dobro."""
    rito, _ = montar_entrada(bib_memoria, "assuncao")
    original = bib_memoria.varrer
    chamadas = {"n": 0}

    def varrer_que_falha(*a, **kw):
        chamadas["n"] += 1
        if chamadas["n"] == 1:
            raise ConnectionError("banco caiu")
        return original(*a, **kw)

    monkeypatch.setattr(bib_memoria, "varrer", varrer_que_falha)
    with pytest.raises(ConnectionError):
        rito.iniciar(ex.ASSUNCAO)
    assert rito.situacao("rito-1").pendente_em == ("publicar_acervo",)
    s = rito.repetir_passo("rito-1")
    assert s.aguardando == "decisao"
    acervo = bib_memoria.acervo("portal-fornecedores")
    tipos = [a.tipo for a in acervo.vigentes()]
    assert len(tipos) == len(set(tipos))  # nenhum artefato em dobro
    assert len(acervo.pendencias) == 3  # nenhuma pendência em dobro


def test_falha_da_ia_para_e_repete_so_o_passo(bib_memoria, montar_entrada):
    sem_heranca = ex.RISCOS_ASSUNCAO.model_copy(deep=True)
    for r in sem_heranca.riscos:
        r.categoria = "execucao"  # o validador exige riscos de herança na Assunção
    rito, motor = montar_entrada(bib_memoria, "assuncao", mapear_riscos=sem_heranca)
    with pytest.raises(FalhaIA, match="herança"):
        rito.iniciar(ex.ASSUNCAO)
    assert rito.situacao("rito-1").pendente_em == ("mapear_riscos",)
    motor._respostas["mapear_riscos"] = [ex.RISCOS_ASSUNCAO]
    s = rito.repetir_passo("rito-1")
    assert s.aguardando == "decisao"
    assert len(motor.chamadas("levantar_mandato")) == 1
    with pytest.raises(RitoNaoAguarda):
        rito.repetir_passo("rito-1")


# --- entrada ------------------------------------------------------------------------------------


def test_entrada_recusada_nao_grava_nada(bib_memoria, montar_entrada):
    rito, _ = montar_entrada(bib_memoria)
    base = ex.ABERTURA.model_dump(mode="json")
    casos = [
        ({**base, "fontes": []}, "nenhuma fonte"),
        ({**base, "prazo_lacunas": "2026-11-01"}, "já passou"),
        ({**base, "projeto": "Agenda Online"}, "slug"),
        ({**base, "gp": "prumo-orquestrador"}, "escritório"),
        (
            {**base, "fontes": [{**base["fontes"][0], "data_documento": "2027-01-01"}]},
            "data no futuro",
        ),
    ]
    for entrada, problema in casos:
        with pytest.raises(EntradaRecusada, match=problema):
            rito.iniciar(entrada)
    rito.iniciar(ex.ABERTURA)
    with pytest.raises(EntradaRecusada, match="já existe no escritório"):
        rito.iniciar(ex.ABERTURA)


def test_preparar_valida_e_cria_o_projeto_sem_rodar_o_grafo(bib_memoria, montar_entrada):
    """A API responde 202 depois de preparar e roda o grafo em segundo plano: a recusa da entrada
    tem de sair antes, e nada da IA pode ter rodado."""
    rito, motor = montar_entrada(bib_memoria)
    with pytest.raises(EntradaRecusada, match="nenhuma fonte"):
        rito.preparar({**ex.ABERTURA.model_dump(mode="json"), "fontes": []})
    rito_id, inicial = rito.preparar(ex.ABERTURA)
    assert motor.recebidos == []
    assert not bib_memoria.acervo(ex.ABERTURA.projeto).artefatos
    s = rito.comecar(rito_id, inicial)
    assert s.aguardando == "decisao" and motor.recebidos


@pytest.mark.parametrize(
    ("registrado_por", "registro"),
    [
        ("Mariana Costa", "Mariana Costa"),
        ("jorge prado", "o próprio decisor"),
        (None, None),
    ],
)
def test_ata_separa_quem_decidiu_de_quem_registrou(
    bib_memoria, montar_entrada, registrado_por, registro
):
    rito, _ = montar_entrada(bib_memoria, "assuncao")
    rito.iniciar(ex.ASSUNCAO)
    s = rito.retomar("rito-1", {**ex.DECISAO_GA, "registrado_por": registrado_por})
    ata = _conteudo(bib_memoria, "portal-fornecedores", s.estado["ata"])
    assert "Jorge Prado" in ata
    if registro is None:
        assert "Registrada por" not in ata and "registrada por" not in s.resposta
    else:
        assert f"| Registrada por | {registro} |" in ata
        assert f"— registrada por {registro}." in s.resposta


def test_registro_em_nome_de_outro_exige_nome_de_pessoa(bib_memoria, montar_entrada):
    rito, _ = montar_entrada(bib_memoria, "assuncao")
    rito.iniciar(ex.ASSUNCAO)
    s = rito.retomar("rito-1", {**ex.DECISAO_GA, "registrado_por": "prumo-gates"})
    assert s.aguardando == "decisao" and "registrado_por" in " ".join(s.pergunta["problemas"])


ATA_DIGITALIZADA = FonteIlegivel(
    nome="Ata de kickoff assinada (digitalizada)",
    precedencia="Ata assinada",
    origem="Jorge Prado (diretor de suprimentos)",
    motivo="PDF sem camada de texto (imagem digitalizada)",
    sustenta="escopo remanescente acordado no kickoff",
)


def test_fonte_ilegivel_tem_id_e_segura_o_portao_sem_ir_para_a_ia(bib_memoria, montar_entrada):
    """Encontrado e ilegível: mesma regra da declarada e não localizada — bloqueia o que depende
    dele, com a razão declarada. O arquivo existe, então recebe ID; o conteúdo, ninguém leu."""
    rito, motor = montar_entrada(bib_memoria, "assuncao")
    s = rito.iniciar(
        ex.ASSUNCAO.model_copy(
            update={"fontes_declaradas": [], "fontes_ilegiveis": [ATA_DIGITALIZADA]}
        )
    )
    slug = "portal-fornecedores"
    [d] = s.estado["declaradas"]
    assert d["ilegivel"] and d["pendencia"] == 1 and d["declarado_por"] == ex.GP

    # Sem a ilegível, o GA iria com ressalvas; com ela, segura, e a condição diz por quê.
    p = s.estado["portao"]
    assert p["veredito_nome"] == "SEGURAR"
    assert any(
        "encontrado e ilegível (PDF sem camada de texto" in c and "pendência #1" in c
        for c in p["condicoes"]
    )

    # Catálogo: o arquivo tem FON; a pendência é de fonte, aponta para ele e pede a versão legível.
    fon = bib_memoria.acervo(slug).artefato(RefVersao.ler(d["ref"]).id)
    assert fon is not None and fon.documento == ATA_DIGITALIZADA.nome
    [pend] = [x for x in bib_memoria.acervo(slug).pendencias if x.numero == 1]
    assert pend.tipo is TipoPendencia.FONTE_DECLARADA and str(pend.referencia) == d["ref"]
    assert pend.caminho_esperado.endswith("(versão legível)")

    mapa = _conteudo(bib_memoria, slug, s.estado["publicados"]["mapa"])
    assert (
        f"| `{d['ref']}` | {ATA_DIGITALIZADA.nome} (Ata assinada) | **Encontrado, ilegível** — "
        "PDF sem camada de texto (imagem digitalizada) | → pendência #1 |"
    ) in mapa
    assert ATA_DIGITALIZADA.nome not in s.estado["fontes"]

    # A IA sabe que a pendência existe, mas não recebe o arquivo como fonte.
    for r in motor.recebidos:
        assert "Nada foi extraído" not in r.pedido
        assert f'<fonte nome="{ATA_DIGITALIZADA.nome}"' not in r.pedido
    assert "encontrado, ilegível: PDF sem camada" in motor.chamadas("ler_pedido")[0].pedido


def test_fonte_ilegivel_com_nome_de_fonte_legivel_e_recusada(bib_memoria, montar_entrada):
    rito, _ = montar_entrada(bib_memoria, "assuncao")
    repetida = ATA_DIGITALIZADA.model_copy(update={"nome": ex.ASSUNCAO.fontes[0].nome})
    with pytest.raises(EntradaRecusada, match="mesmo nome"):
        rito.iniciar(ex.ASSUNCAO.model_copy(update={"fontes_ilegiveis": [repetida]}))


def test_literais_dos_esquemas_iguais_ao_dominio():
    assert set(get_args(RotuloPrecedencia)) == {p.rotulo for p in Precedencia}
    assert set(get_args(TipoFato)) == {t.value for t in TipoFatoExecucao}
