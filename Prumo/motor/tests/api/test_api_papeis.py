"""Papéis do projeto e alçada verificada (Art. 2): o papel sai do documento aprovado que nomeia a
pessoa; com papéis registrados, a decisão de quem não tem a alçada é recusada e o aceite de entrega
é do aceitante ou do patrocinador; sem papéis, a decisão passa e a ata diz
`[SEM ALÇADA FORMALIZADA]`. O revisor independente não é o GP."""

from __future__ import annotations

from datetime import date

import pytest
from apoio_api import OPERADORA
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from prumo_motor.api.config import Config
from prumo_motor.api.papeis import conferir_alcada, pode_aceitar, vigentes
from prumo_motor.api.registro import PapelRegistrado, RegistroMemoria
from prumo_motor.biblioteca.modelo import (
    CategoriaMotivador,
    Classificacao,
    Estado,
    Motivador,
    RefVersao,
    Tema,
)
from prumo_motor.biblioteca.operacoes import PedidoPublicacao
from prumo_motor.exemplos import tela_exportacao as tela

# HOJE dos testes: 20/11/2026
INI = "INI-001 v1"  # termo de abertura do exemplo, aprovado por Carlos Lima (o patrocinador)
KICKOFF = """# Ata de kickoff

| Papel | Pessoa |
|---|---|
| Gerente do projeto | Ana Souza |
| CCB | Renata Campos |
| Aceitante do cliente | Paula Reis |
| PMO / revisor independente | Beatriz Rocha |
"""


@pytest.fixture
def api(montar_api):
    a = montar_api(gravacoes=tela.GRAVACOES)
    a.refs = tela.montar_projeto(a.c.bib)
    a.refs["kickoff"] = str(
        a.c.bib.publicar(
            tela.SLUG,
            PedidoPublicacao(
                documento="Ata de kickoff",
                motivador=Motivador(CategoriaMotivador.DECISAO, "papéis definidos no kickoff"),
                autor=tela.GP,
                conteudo=KICKOFF,
                classificacao=Classificacao.CONFIDENCIAL_CLIENTE,
                bases=(RefVersao.ler(INI),),
                tema=Tema.GOVERNANCA,
                tipo="ata-kickoff",
                estado=Estado.APROVADO,
                aprovador=tela.PATROCINADOR,
            ),
        ).ref
    )
    return a


def _papel(api, papel, pessoa, fonte=INI, **troca):
    corpo = {"papel": papel, "pessoa": pessoa, "desde": "2026-08-01", "fonte": fonte, **troca}
    return api.post(f"/projetos/{tela.SLUG}/papeis", json=corpo)


def _preparar_g3(api):
    r = api.post(
        f"/projetos/{tela.SLUG}/linha-de-base",
        json={
            "ont": 2_000_000,
            "contingencia": 300_000,
            "vigente_desde": "2026-08-01",
            "fonte": api.refs["linha_de_base"],
            "motivo": "linha de base aprovada no G1",
        },
    )
    assert r.status_code == 201, r.text
    r = api.post(
        f"/projetos/{tela.SLUG}/medicoes",
        json={
            "data_corte": "2026-11-15",
            "vp": 800_000,
            "va": 680_000,
            "cr": 790_000,
            "fonte": api.refs["status"],
            "formula_ent": "DESEMPENHO_ATUAL",
            "justificativa_ent": "o desvio é sistêmico: três períodos abaixo do estimado",
        },
    )
    assert r.status_code == 201, r.text


def _ciclo(api, **troca):
    corpo = {
        "projeto": tela.SLUG,
        "data_corte": "2026-11-15",
        "gp": tela.GP,
        "alcada": "patrocinador",
        **troca,
    }
    return api.post("/ritos/controle", json=corpo)


def _decidir(api, rito_id, quem, papel="patrocinador", **troca):
    corpo = {"escolha": "R", "quem": quem, "papel": papel, "prazo": "2026-12-10", **troca}
    return api.post(f"/ritos/{rito_id}/respostas", json=corpo)


def _ata(api, rito_id) -> str:
    s = api.get(f"/ritos/{rito_id}").json()
    assert s["ata"], s
    ref = RefVersao.ler(s["ata"])
    versao = api.c.bib.acervo(tela.SLUG).versao(ref)
    assert versao is not None
    return versao.conteudo


# --- o papel sai do documento ------------------------------------------------------------------


def test_papel_registrado_aparece_no_painel_e_na_lista(api):
    assert _papel(api, "patrocinador", "Carlos Lima").status_code == 201  # aprovou o termo
    r = _papel(api, "ccb", "Renata Campos", api.refs["kickoff"])  # nomeada na ata
    assert r.status_code == 201, r.text
    lista = api.get(f"/projetos/{tela.SLUG}/papeis").json()
    assert {(x["papel"], x["pessoa"]) for x in lista["atuais"]} == {
        ("patrocinador", "Carlos Lima"),
        ("ccb", "Renata Campos"),
    }
    assert lista["alcada"]["encerramento"] == ["Patrocinador"]
    painel = next(x for x in api.get("/painel").json()["projetos"] if x["slug"] == tela.SLUG)
    assert {x["pessoa"] for x in painel["papeis"]} == {"Carlos Lima", "Renata Campos"}


@pytest.mark.parametrize(
    ("papel", "pessoa", "fonte", "troca", "trecho"),
    [
        ("ccb", "Fulano Novo", INI, {}, "não aparece em INI-001 v1"),
        ("patrocinador", "Carlos Lima", "CUS-001 v1", {}, "não é termo de abertura"),
        ("patrocinador", "Carlos Lima", "INI-009 v1", {}, "não está no catálogo"),
        ("patrocinador", "Carlos Lima", "termo", {}, "escreva a referência"),
        ("patrocinador", "Carlos Lima", INI, {"desde": "2027-01-01"}, "no futuro"),
        ("patrocinador", "o time", INI, {}, "não nomeia uma pessoa"),
        ("patrocinador", "Carlos Lima", INI, {"ativo": False}, "nada a retirar"),
        ("dono", "Carlos Lima", INI, {}, "papel"),
    ],
)
def test_papel_sem_documento_que_o_atribua_volta_com_o_problema(
    api, papel, pessoa, fonte, troca, trecho
):
    r = _papel(api, papel, pessoa, fonte, **troca)
    assert r.status_code == 422 and trecho in r.text, r.text


def test_fonte_nao_aprovada_nao_vale(montar_api):
    api = montar_api(gravacoes=tela.GRAVACOES)
    tela.montar_projeto(api.c.bib, aprovar=False)
    r = _papel(api, "ccb", "Ana Souza", "PLA-001 v1")
    assert r.status_code == 422 and "não está aprovado" in r.text


def test_papel_nao_se_duplica_e_retirar_e_registro_novo(api):
    assert _papel(api, "patrocinador", "Carlos Lima").status_code == 201
    r = _papel(api, "patrocinador", "carlos lima")
    assert r.status_code == 422 and "já é patrocinador" in r.text
    r = _papel(api, "patrocinador", "Carlos Lima", ativo=False, motivo="trocou de área")
    assert r.status_code == 201, r.text
    lista = api.get(f"/projetos/{tela.SLUG}/papeis").json()
    assert lista["atuais"] == [] and len(lista["historico"]) == 2
    assert lista["historico"][1]["registrado_por"] == OPERADORA


def test_registrar_papel_pede_operar(api):
    assert api.post(f"/projetos/{tela.SLUG}/papeis", api.auditor, json={}).status_code == 403


# --- alçada na decisão -------------------------------------------------------------------------


def test_sem_papeis_a_decisao_passa_e_a_ata_diz_sem_alcada(api):
    _preparar_g3(api)
    rito_id = _ciclo(api).json()["id"]
    assert api.get(f"/ritos/{rito_id}").json()["quem_decide"] == []
    assert _decidir(api, rito_id, "Bruno Alves").status_code == 202
    assert "[SEM ALÇADA FORMALIZADA]" in _ata(api, rito_id)


def test_com_papeis_quem_nao_tem_a_alcada_e_recusado(api):
    assert _papel(api, "patrocinador", "Carlos Lima").status_code == 201
    assert _papel(api, "aceitante", "Paula Reis", api.refs["kickoff"]).status_code == 201
    _preparar_g3(api)
    rito_id = _ciclo(api).json()["id"]
    s = api.get(f"/ritos/{rito_id}").json()
    assert [x["pessoa"] for x in s["quem_decide"]] == ["Carlos Lima"]

    r = _decidir(api, rito_id, "Paula Reis")  # aceitante não decide o G3
    assert r.status_code == 422 and "não tem a alçada" in r.text, r.text
    assert "Carlos Lima (patrocinador)" in r.text
    assert api.get(f"/ritos/{rito_id}").json()["estado"] == "aguardando"

    assert _decidir(api, rito_id, "carlos lima").status_code == 202  # caixa e acento não contam
    ata = _ata(api, rito_id)
    assert "Patrocinador registrado (INI-001 v1)" in ata
    assert "SEM ALÇADA" not in ata


def test_nome_que_nao_nomeia_pessoa_fica_com_a_validacao_do_rito(api):
    assert _papel(api, "patrocinador", "Carlos Lima").status_code == 201
    _preparar_g3(api)
    rito_id = _ciclo(api).json()["id"]
    assert _decidir(api, rito_id, "eu").status_code == 202  # o rito devolve a pergunta
    s = api.get(f"/ritos/{rito_id}").json()
    assert s["aguardando"] == "decisao"
    assert any("não nomeia uma pessoa" in x for x in s["pergunta"]["problemas"])


# --- independência e aceite --------------------------------------------------------------------


def test_revisor_independente_nao_e_o_gp(api):
    _preparar_g3(api)
    r = _ciclo(api, revisor_independente="ana souza")
    assert r.status_code == 422 and "não pode ser o GP" in r.text, r.text
    assert _papel(api, "gp", "Ana Souza", api.refs["kickoff"]).status_code == 201
    r = _ciclo(api, gp="Bruno Alves", revisor_independente="Ana Souza")
    assert r.status_code == 422 and "gerente do projeto registrado" in r.text, r.text


def test_com_papeis_o_aceite_e_do_aceitante_ou_do_patrocinador():
    reg = RegistroMemoria()
    assert pode_aceitar(reg, "p", "Qualquer Pessoa")  # sem papéis, o aceite é nominal e basta

    def gravar(papel: str, pessoa: str, ativo: bool = True) -> None:
        reg.gravar_papel(
            PapelRegistrado("p", papel, pessoa, ativo, date(2026, 8, 1), INI, "Ana", None)  # type: ignore[arg-type]
        )

    gravar("patrocinador", "Carlos Lima")
    gravar("aceitante", "Paula Reis")
    assert pode_aceitar(reg, "p", "paula reis") and pode_aceitar(reg, "p", "Carlos Lima")
    assert not pode_aceitar(reg, "p", "Ana Souza")
    gravar("aceitante", "Paula Reis", ativo=False)
    assert not pode_aceitar(reg, "p", "Paula Reis")
    assert [x.pessoa for x in vigentes(reg.papeis("p"))] == ["Carlos Lima"]
    ok, nota = conferir_alcada(reg, "p", "pedido", "Carlos Lima")
    assert ok and nota.startswith("Patrocinador registrado")
    ok, nota = conferir_alcada(reg, "p", "pedido", "Ana Souza")
    assert not ok and "ccb (comitê de mudanças) ou patrocinador" in nota


# --- portfólio: conformidade e busca -----------------------------------------------------------


def test_conformidade_e_busca_leem_os_papeis(api):
    conf = next(x for x in api.get("/avisos").json()["conformidade"] if x["slug"] == tela.SLUG)
    assert conf["criterios"]["papeis"] == {"ok": False, "nota": "sem alçada formalizada"}
    assert _papel(api, "ccb", "Renata Campos", api.refs["kickoff"]).status_code == 201
    conf = next(x for x in api.get("/avisos").json()["conformidade"] if x["slug"] == tela.SLUG)
    assert conf["criterios"]["papeis"]["nota"] == "1 papel(is), sem patrocinador"
    assert _papel(api, "patrocinador", "Carlos Lima").status_code == 201
    conf = next(x for x in api.get("/avisos").json()["conformidade"] if x["slug"] == tela.SLUG)
    assert conf["criterios"]["papeis"]["ok"]

    r = api.get("/busca", params={"pessoa": "Renata", "papel": "ccb"}).json()
    assert [x["slug"] for x in r["achados"]] == [tela.SLUG]
    assert "Renata Campos" in api.get("/busca/opcoes").json()["pessoas"]


@pytest.mark.parametrize("sql", ["UPDATE papel SET ativo = false", "DELETE FROM papel"])
def test_papel_nao_se_reescreve_nem_pelo_banco(montar_api, url_postgres, postgres_limpo, sql):
    api = montar_api(config=Config(url_banco=url_postgres))
    x = api.c.registro.gravar_papel(
        PapelRegistrado(
            projeto=tela.SLUG,
            papel="patrocinador",
            pessoa="Carlos Lima",
            ativo=True,
            desde=date(2026, 8, 1),
            fonte=INI,
            registrado_por="Ana",
            registrado_em=api.c.agora(),
        )
    )
    assert x.id is not None and api.c.registro.papeis(tela.SLUG)[0].pessoa == "Carlos Lima"
    with pytest.raises(DBAPIError, match="prumo:"), api.c.registro._engine.begin() as c:
        c.execute(text(sql))


def test_semente_registra_papeis_so_na_migracao_e_do_termo_que_os_nomeia():
    from prumo_motor.api.semente import INDICADORES, semear_indicadores, semear_projeto
    from prumo_motor.biblioteca.armazem import ArmazemMemoria
    from prumo_motor.biblioteca.servico import Biblioteca

    bib, reg = Biblioteca(ArmazemMemoria(), lambda: date(2026, 12, 12)), RegistroMemoria()
    semear_projeto(bib)
    semear_indicadores(bib, reg)
    semear_indicadores(bib, reg)
    papeis = reg.papeis("migracao-erp")
    assert {x.papel for x in papeis} == {"patrocinador", "gp", "ccb", "aceitante", "pmo"}
    assert len(papeis) == 5  # a segunda rodada não duplica
    fonte = RefVersao.ler(papeis[0].fonte)
    acervo = bib.acervo("migracao-erp")
    termo, artefato = acervo.versao(fonte), acervo.artefato(fonte.id)
    assert termo is not None and artefato is not None
    assert artefato.tema is Tema.INICIACAO and fonte.versao in artefato.aprovacoes
    assert all(x.pessoa in termo.conteudo for x in papeis)
    assert all(not reg.papeis(p.slug) for p in INDICADORES if p.slug != "migracao-erp")


# --- quórum do CCB e quem pediu (achado 33, decidido em 12/12/2026) ---------------------------

PLANO_DE_MUDANCAS = """# Plano de gerenciamento de mudanças

CCB: Renata Campos e Otávio Nunes. Quórum: 2 membros presentes, registrados em ata.
"""


def _publicar(api, documento, tema, tipo, conteudo, aprovado=True) -> str:
    return str(
        api.c.bib.publicar(
            tela.SLUG,
            PedidoPublicacao(
                documento=documento,
                motivador=Motivador(CategoriaMotivador.DECISAO, "reunião do CCB"),
                autor=tela.GP,
                conteudo=conteudo,
                classificacao=Classificacao.CONFIDENCIAL_CLIENTE,
                bases=(RefVersao.ler(INI),),
                tema=tema,
                tipo=tipo,
                **({"estado": Estado.APROVADO, "aprovador": tela.PATROCINADOR} if aprovado else {}),
            ),
        ).ref
    )


def _reuniao(api, *presentes: str, aprovado=True) -> str:
    conteudo = "# Ata da reunião do CCB\n\nPresentes: " + ", ".join(presentes) + ".\n"
    tipo = f"ata-ccb-{len(api.c.bib.acervo(tela.SLUG).artefatos)}"  # uma reunião, um documento
    return _publicar(api, "Ata da reunião do CCB", Tema.GOVERNANCA, tipo, conteudo, aprovado)


def _quorum(api, quorum, **troca):
    corpo = {
        "quorum": quorum,
        "vigente_desde": "2026-08-01",
        "fonte": api.refs["plano"],
        "motivo": "plano de gerenciamento de mudanças aprovado",
        **troca,
    }
    return api.post(f"/projetos/{tela.SLUG}/papeis/quorum-ccb", json=corpo)


@pytest.fixture
def ccb(api):
    """Patrocinador Carlos Lima; CCB Renata Campos e Otávio Nunes; plano de mudanças aprovado."""
    api.refs["plano"] = _publicar(
        api,
        "Plano de gerenciamento de mudanças",
        Tema.PLANEJAMENTO,
        "plano-mudancas",
        PLANO_DE_MUDANCAS,
    )
    assert _papel(api, "patrocinador", "Carlos Lima").status_code == 201
    assert _papel(api, "ccb", "Renata Campos", api.refs["kickoff"]).status_code == 201
    return api


def test_quorum_pede_membros_registrados_e_fonte_aprovada(ccb):
    api = ccb
    r = _quorum(api, 2)
    assert r.status_code == 422 and "mais que os 1 membro(s) do CCB" in r.text
    assert _papel(api, "ccb", "Otávio Nunes", api.refs["plano"]).status_code == 201
    r = _quorum(api, 2, fonte="CUS-001 v1")
    assert r.status_code == 422 and "não é termo de abertura" in r.text
    assert _quorum(api, 2, vigente_desde="2027-01-01").status_code == 422
    r = _quorum(api, 2)
    assert r.status_code == 201, r.text
    assert api.get(f"/projetos/{tela.SLUG}/papeis").json()["quorum_ccb"]["quorum"] == 2
    painel = next(x for x in api.get("/painel").json()["projetos"] if x["slug"] == tela.SLUG)
    assert painel["quorum_ccb"]["fonte"] == api.refs["plano"]
    r = _quorum(api, 2)
    assert r.status_code == 422 and "já é o quórum vigente" in r.text


def test_sem_quorum_registrado_o_ccb_decide_com_1_e_a_ata_diz(ccb):
    api = ccb
    _preparar_g3(api)
    rito_id = _ciclo(api).json()["id"]
    assert _decidir(api, rito_id, "Renata Campos", "CCB").status_code == 202
    assert "quórum do CCB não formalizado (vale 1)" in _ata(api, rito_id)


def test_g3_pelo_ccb_com_quorum_2_confere_a_ata_da_reuniao(ccb):
    api = ccb
    assert _papel(api, "ccb", "Otávio Nunes", api.refs["plano"]).status_code == 201
    assert _quorum(api, 2).status_code == 201
    _preparar_g3(api)
    rito_id = _ciclo(api).json()["id"]
    s = api.get(f"/ritos/{rito_id}").json()
    assert s["quorum_ccb"]["quorum"] == 2 and s["quem_pediu"] == tela.GP
    assert [f["nome"] for f in s["formulario"]].count("ata_ccb") == 1

    r = _decidir(api, rito_id, "Renata Campos", "CCB")
    assert r.status_code == 422 and "cite a ata da reunião" in r.text
    so_ela = _reuniao(api, "Renata Campos")
    r = _decidir(api, rito_id, "Renata Campos", "CCB", ata_ccb=so_ela)
    assert r.status_code == 422 and "nomeia 1 membro(s) do CCB" in r.text
    r = _decidir(api, rito_id, "Otávio Nunes", "CCB", ata_ccb=so_ela)
    assert r.status_code == 422 and "não está na" in r.text
    rascunho = _reuniao(api, "Renata Campos", "Otávio Nunes", aprovado=False)
    r = _decidir(api, rito_id, "Renata Campos", "CCB", ata_ccb=rascunho)
    assert r.status_code == 422 and "não está aprovado" in r.text

    os_dois = _reuniao(api, "Renata Campos", "Otávio Nunes")
    assert _decidir(api, rito_id, "Renata Campos", "CCB", ata_ccb=os_dois).status_code == 202
    ata = _ata(api, rito_id)
    assert f"quórum 2 ({api.refs['plano']}): Otávio Nunes, Renata Campos na {os_dois}" in ata


def test_patrocinador_decide_sem_o_quorum_do_ccb(ccb):
    api = ccb
    assert _papel(api, "ccb", "Otávio Nunes", api.refs["plano"]).status_code == 201
    assert _quorum(api, 2).status_code == 201
    _preparar_g3(api)
    rito_id = _ciclo(api).json()["id"]
    assert _decidir(api, rito_id, "Carlos Lima").status_code == 202
    assert "quórum" not in _ata(api, rito_id)


def test_sem_papeis_quem_pediu_nao_aprova_sozinho(api):
    _preparar_g3(api)
    rito_id = _ciclo(api).json()["id"]  # o GP do ciclo é Ana Souza
    r = _decidir(api, rito_id, "ana souza")
    assert r.status_code == 422 and "pediu esta mudança e não a aprova sozinho" in r.text


def test_quem_pediu_aprova_com_outro_membro_na_ata(ccb):
    api = ccb
    assert _papel(api, "ccb", tela.GP, api.refs["kickoff"]).status_code == 201  # Ana Souza
    _preparar_g3(api)
    rito_id = _ciclo(api).json()["id"]
    r = _decidir(api, rito_id, tela.GP, "CCB")
    assert r.status_code == 422 and "cite em ata_ccb a ata da reunião com os demais" in r.text
    sozinha = _reuniao(api, tela.GP)
    assert _decidir(api, rito_id, tela.GP, "CCB", ata_ccb=sozinha).status_code == 422
    com_renata = _reuniao(api, tela.GP, "Renata Campos")
    assert _decidir(api, rito_id, tela.GP, "CCB", ata_ccb=com_renata).status_code == 202
    assert f"pedida por {tela.GP}; aprovada também por Renata Campos na {com_renata}" in _ata(
        api, rito_id
    )


def test_quem_pediu_no_pedido_e_o_solicitante_sem_o_complemento():
    from prumo_motor.api.papeis import quem_pediu

    assert quem_pediu("pedido", {"solicitante": "Paula Reis (coordenação de operações)"}) == (
        "Paula Reis (coordenação de operações)"
    )
    assert quem_pediu("controle", {"entrada": {"gp": "Ana Souza"}}) == "Ana Souza"
    assert quem_pediu("encerramento", {"entrada": {"gp": "Ana Souza"}}) is None


@pytest.mark.parametrize("sql", ["UPDATE quorum_ccb SET quorum = 1", "DELETE FROM quorum_ccb"])
def test_quorum_nao_se_reescreve_nem_pelo_banco(montar_api, url_postgres, postgres_limpo, sql):
    from prumo_motor.api.registro import QuorumRegistrado

    api = montar_api(config=Config(url_banco=url_postgres))
    api.c.registro.gravar_quorum(
        QuorumRegistrado(
            projeto=tela.SLUG,
            versao=1,
            quorum=2,
            vigente_desde=date(2026, 8, 1),
            fonte="PLA-002 v1",
            motivo="plano de mudanças aprovado",
            registrado_por="Ana",
            registrado_em=api.c.agora(),
        )
    )
    assert api.c.registro.quoruns(tela.SLUG)[0].quorum == 2
    with pytest.raises(DBAPIError, match="prumo:"), api.c.registro._engine.begin() as c:
        c.execute(text(sql))
