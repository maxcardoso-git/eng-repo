"""Linha de base controlada: a versão 1 sai do documento de custos aprovado; as seguintes, também
da ata da decisão; o ONT da medição é o da base vigente na data de corte, e ONT diferente volta com
o problema (mudança sem aprovação é achado — prumo-controle, Frente 2)."""

from __future__ import annotations

from datetime import date

import pytest
from apoio_api import OPERADORA
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from prumo_motor.api.config import Config
from prumo_motor.api.linha_de_base import vigente_em
from prumo_motor.api.registro import LinhaDeBaseRegistrada, RegistroMemoria, VersaoJaRegistrada
from prumo_motor.api.semente import INDICADORES, semear_indicadores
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

MEDICAO = {
    "data_corte": "2026-11-15",
    "vp": 800_000,
    "va": 680_000,
    "cr": 790_000,
    "fonte": "CTL-001 v1",
    "formula_ent": "DESEMPENHO_ATUAL",
    "justificativa_ent": "o desvio de custo se repete há três meses",
}


@pytest.fixture
def api(montar_api):
    a = montar_api(gravacoes=tela.GRAVACOES)
    a.refs = tela.montar_projeto(a.c.bib)
    return a


def _v1(**troca):
    return {
        "ont": 2_000_000,
        "vigente_desde": "2026-08-01",
        "fonte": "CUS-001 v1",
        "motivo": "linha de base aprovada no G1",
        **troca,
    }


def _base(api, **troca):
    return api.post(f"/projetos/{tela.SLUG}/linha-de-base", json=_v1(**troca))


def _pedido(documento, tema, tipo, bases, **kw):
    return PedidoPublicacao(
        documento=documento,
        motivador=Motivador(CategoriaMotivador.DECISAO, "replanejamento decidido no CCB"),
        autor=tela.GP,
        conteudo=f"# {documento}\n",
        classificacao=Classificacao.CONFIDENCIAL_CLIENTE,
        tema=tema,
        tipo=tipo,
        bases=bases,
        **kw,
    )


def _replanejar(api):
    """Ata do CCB e a versão nova (aprovada) do documento de custos, que ela replaneja."""
    bib, base = api.c.bib, RefVersao.ler(api.refs["linha_de_base"])
    ata = bib.publicar(
        tela.SLUG, _pedido("Ata do CCB — replanejamento", Tema.GOVERNANCA, "ata-ccb", (base,))
    ).ref
    derivados = {d.id for d in bib.acervo(tela.SLUG).derivados(base.id)}
    cus = bib.publicar(
        tela.SLUG,
        _pedido(
            "Linha de base de custos",
            Tema.CUSTOS,
            "linha-base-custos",
            (ata,),
            id=base.id,
            estado=Estado.APROVADO,
            aprovador="Carlos Lima",
            impacto={d: AvaliacaoDerivado(ClassificacaoImpacto.CONTINUA_VALIDO) for d in derivados},
        ),
    ).ref
    return str(ata), str(cus)


def test_versao_1_sai_do_documento_de_custos_aprovado(api):
    assert api.refs["linha_de_base"] == "CUS-001 v1"
    r = _base(api)
    assert r.status_code == 201, r.text
    assert r.json()["versao"] == 1 and r.json()["registrado_por"] == OPERADORA
    lista = api.get(f"/projetos/{tela.SLUG}/linha-de-base").json()
    assert [x["versao"] for x in lista] == [1] and lista[0]["decisao"] is None


def test_documento_nao_aprovado_ou_de_outro_tema_nao_vale(montar_api):
    api = montar_api(gravacoes=tela.GRAVACOES)
    api.refs = tela.montar_projeto(api.c.bib, aprovar=False)
    r = _base(api)
    assert r.status_code == 422 and "não está aprovado" in r.text
    r = _base(api, fonte="CTL-001 v1")
    assert r.status_code == 422 and "documento de custos" in r.text
    r = _base(api, fonte="CUS-099 v1")
    assert r.status_code == 422 and "não está no catálogo" in r.text


@pytest.mark.parametrize(
    "troca, trecho",
    [
        ({"decisao": None}, "cite a ata da decisão"),
        ({"decisao": "CTL-001 v1"}, "ata da decisão"),
        ({"vigente_desde": "2026-07-01"}, "antes da versão 1"),
        ({"vigente_desde": "2027-01-01"}, "no futuro"),
        ({"fonte": "CUS-001 v1"}, "mesmo documento da versão 1"),
        ({"motivo": "ajuste"}, "motivo"),
    ],
)
def test_mudar_a_base_pede_a_decisao_registrada(api, troca, trecho):
    assert _base(api).status_code == 201
    ata, cus = _replanejar(api)
    corpo = _v1(ont=2_350_000, vigente_desde="2026-11-01", fonte=cus, decisao=ata)
    r = api.post(f"/projetos/{tela.SLUG}/linha-de-base", json={**corpo, **troca})
    assert r.status_code == 422 and trecho in r.text, r.text


def test_versao_2_com_a_ata_muda_o_ont_daqui_para_a_frente(api):
    assert _base(api).status_code == 201
    ata, cus = _replanejar(api)
    r = _base(api, ont=2_350_000, vigente_desde="2026-11-01", fonte=cus, decisao=ata)
    assert r.status_code == 201 and r.json()["versao"] == 2
    linhas = api.c.registro.linhas_de_base(tela.SLUG)
    assert vigente_em(linhas, date(2026, 10, 31)).versao == 1
    assert vigente_em(linhas, date(2026, 11, 15)).ont == 2_350_000
    assert vigente_em(linhas, date(2026, 7, 1)) is None


def test_medicao_usa_o_ont_da_base_e_recusa_o_divergente(api):
    sem_base = api.post(f"/projetos/{tela.SLUG}/medicoes", json=MEDICAO)
    assert sem_base.status_code == 422 and "sem linha de base" in sem_base.text
    assert _base(api).status_code == 201
    divergente = api.post(f"/projetos/{tela.SLUG}/medicoes", json={**MEDICAO, "ont": 2_100_000})
    assert divergente.status_code == 422
    assert "diverge da linha de base v1" in divergente.text and "Frente 2" in divergente.text
    ok = api.post(f"/projetos/{tela.SLUG}/medicoes", json=MEDICAO)  # sem ONT: vem da base
    assert ok.status_code == 201, ok.text
    assert ok.json()["ont"] == 2_000_000
    assert ok.json()["base"] == {"versao": 1, "ont": 2_000_000, "confere": True}
    igual = api.post(f"/projetos/{tela.SLUG}/medicoes", json={**MEDICAO, "ont": 2_000_000})
    assert igual.status_code == 201


def test_painel_mostra_a_base_e_se_a_medicao_confere(api):
    # medição registrada antes da base, com outro ONT: fica como está, e o painel aponta
    api.post(f"/projetos/{tela.SLUG}/medicoes", json={**MEDICAO, "ont": 2_100_000})
    assert _base(api).status_code == 201
    p = next(x for x in api.get("/painel").json()["projetos"] if x["slug"] == tela.SLUG)
    assert p["linha_de_base"]["versao"] == 1 and p["linha_de_base"]["fonte"] == "CUS-001 v1"
    assert [x["versao"] for x in p["linhas_de_base"]] == [1]
    assert p["medicoes"][0]["base"] == {"versao": 1, "ont": 2_000_000, "confere": False}


def test_registrar_pede_operar(api):
    caminho = f"/projetos/{tela.SLUG}/linha-de-base"
    assert api.post(caminho, api.auditor, json=_v1()).status_code == 403
    assert api.get(caminho, api.auditor).status_code == 403
    assert api.get("/projetos/nao-existe/linha-de-base").status_code == 404


def test_versao_repetida_nao_entra():
    reg = RegistroMemoria()
    x = LinhaDeBaseRegistrada(
        projeto="p",
        versao=1,
        ont=10,
        vigente_desde=date(2026, 1, 1),
        fonte="CUS-001 v1",
        motivo="linha de base aprovada",
        registrado_por="Ana",
        registrado_em=None,  # type: ignore[arg-type]
    )
    reg.gravar_linha_de_base(x)
    with pytest.raises(VersaoJaRegistrada):
        reg.gravar_linha_de_base(x)


def test_semente_registra_a_versao_1_uma_vez(api):
    linhas = semear_indicadores(api.c.bib, api.c.registro)
    assert sum("linha de base v1 registrada" in x for x in linhas) == len(INDICADORES)
    semear_indicadores(api.c.bib, api.c.registro)
    for p in INDICADORES:
        assert [x.versao for x in api.c.registro.linhas_de_base(p.slug)] == [1]
    painel = api.get("/painel").json()["projetos"]
    assert all(m["base"]["confere"] for x in painel for m in x["medicoes"])


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE linha_de_base SET ont = 1",
        "DELETE FROM linha_de_base",
    ],
)
def test_linha_de_base_nao_se_reescreve_nem_pelo_banco(
    montar_api, url_postgres, postgres_limpo, sql
):
    api = montar_api(config=Config(url_banco=url_postgres))
    x = LinhaDeBaseRegistrada(
        projeto=tela.SLUG,
        versao=1,
        ont=2_000_000,
        vigente_desde=date(2026, 8, 1),
        fonte="CUS-001 v1",
        motivo="linha de base aprovada",
        registrado_por="Ana",
        registrado_em=api.c.agora(),
    )
    api.c.registro.gravar_linha_de_base(x)
    with pytest.raises(VersaoJaRegistrada):
        api.c.registro.gravar_linha_de_base(x)
    with pytest.raises(DBAPIError, match="prumo:"), api.c.registro._engine.begin() as c:
        c.execute(text(sql))
