"""A API sobre o Postgres: o rito sobrevive ao reinício do processo, e o que é registro não se
reescreve — auditoria, ritos e arquivos são somente acréscimo; token só muda para ser revogado."""

from __future__ import annotations

import pytest
from apoio_api import OPERADORA
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from prumo_motor.api.config import ESQUEMA_LANGGRAPH, Config
from prumo_motor.exemplos import ritos_de_entrada as ex

SLUG = "portal-fornecedores"


@pytest.fixture
def config_postgres(url_postgres, postgres_limpo) -> Config:
    return Config(url_banco=url_postgres)


def test_rito_aguardando_decisao_sobrevive_ao_reinicio_da_api(montar_api, config_postgres):
    antes = montar_api(config=config_postgres)
    s = antes.post("/ritos/entrada", json=ex.ASSUNCAO.model_dump(mode="json")).json()
    rito_id = s["id"]
    assert s["estado"] == "aguardando"
    arquivo = antes.post("/fontes", files={"arquivo": ("nota.txt", "Nota de reunião".encode())})
    antes.cliente.__exit__(None, None, None)  # o processo para: pool e engine fechados

    depois = montar_api(config=config_postgres)
    s = depois.get(f"/ritos/{rito_id}").json()
    assert s["estado"] == "aguardando" and s["criado_por"] == OPERADORA
    assert s["eventos"] == []  # o andamento era do processo que parou; o estado, não
    s = depois.post(f"/ritos/{rito_id}/respostas", json=ex.DECISAO_GA).json()
    assert s["estado"] == "concluido"
    ata = depois.get(f"/projetos/{SLUG}/artefatos/{s['ata'].split()[0]}").json()["conteudo"]
    assert f"| Registrada por | {OPERADORA} |" in ata
    assert depois.get(f"/fontes/{arquivo.json()['id']}").json()["conteudo"] == "Nota de reunião"

    itens = depois.get("/auditoria", depois.auditor, params={"rito_id": rito_id}).json()
    assert [i["caminho"] for i in itens] == ["/ritos/entrada", f"/ritos/{rito_id}/respostas"]


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE auditoria SET status = 200",
        "DELETE FROM auditoria",
        "UPDATE rito SET criado_por = 'outra pessoa'",
        "DELETE FROM arquivo",
        "DELETE FROM token_api",
        'UPDATE token_api SET escopos = \'["ler", "operar", "auditar"]\'',
    ],
)
def test_registro_da_api_nao_se_reescreve_nem_pelo_banco(montar_api, config_postgres, sql):
    api = montar_api(config=config_postgres)
    api.post("/ritos/entrada", json=ex.ASSUNCAO.model_dump(mode="json"))
    api.post("/fontes", files={"arquivo": ("nota.txt", b"Nota")})
    engine = api.c.registro._engine
    with pytest.raises(DBAPIError, match="prumo:"), engine.begin() as c:
        c.execute(text(sql))


def test_token_revoga_uma_vez_e_o_checkpointer_mora_no_proprio_esquema(montar_api, config_postgres):
    api = montar_api(config=config_postgres)
    prefixo = api.token[:14]
    assert api.c.registro.revogar_token(prefixo, api.c.agora())
    assert not api.c.registro.revogar_token(prefixo, api.c.agora())
    assert api.get("/eu").status_code == 401
    with api.c.registro._engine.connect() as c:
        tabelas = c.execute(
            text("SELECT table_name FROM information_schema.tables WHERE table_schema = :e"),
            {"e": ESQUEMA_LANGGRAPH},
        ).scalars()
        assert "checkpoints" in set(tabelas)
