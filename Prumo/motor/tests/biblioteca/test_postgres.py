"""O que só o Postgres garante: travas no banco, concorrência e migrações fiéis ao esquema."""

from __future__ import annotations

import threading
from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from cenario import GP, SLUG, Relogio, montar, montar_completo, pedido
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError

from prumo_motor.biblioteca.armazem import ArmazemMemoria, ProjetoJaExiste
from prumo_motor.biblioteca.modelo import Tema
from prumo_motor.biblioteca.postgres import ArmazemPostgres, metadata
from prumo_motor.biblioteca.servico import Biblioteca


@pytest.fixture
def bib_pg(postgres_limpo: Engine, relogio: Relogio) -> Biblioteca:
    return Biblioteca(ArmazemPostgres(postgres_limpo), relogio)


def test_migracoes_chegam_exatamente_no_esquema_descrito(postgres_limpo: Engine) -> None:
    with postgres_limpo.connect() as c:
        diferencas = compare_metadata(MigrationContext.configure(c), metadata)
    assert diferencas == []


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE versao SET conteudo = 'reescrito' WHERE id = 'PLA-001'",
        "DELETE FROM versao WHERE id = 'CTL-001'",
        "UPDATE evento SET motivador = 'outro' WHERE seq = 1",
        "DELETE FROM evento",
        "DELETE FROM base",
        "DELETE FROM aprovacao",
        "UPDATE avaliacao SET classificacao = 'continua válido'",
        "DELETE FROM artefato WHERE id = 'CTL-001'",
        "UPDATE pendencia SET dono = 'outra pessoa' WHERE numero = 2",
        "UPDATE pendencia SET resolucao = 'GOV-999' WHERE numero = 1",
        "DELETE FROM pendencia",
        "DELETE FROM varredura",
    ],
)
def test_passado_nao_se_reescreve_nem_pelo_psql(
    bib_pg: Biblioteca, relogio: Relogio, postgres_limpo: Engine, sql: str
) -> None:
    montar_completo(bib_pg, relogio)
    with pytest.raises(DBAPIError, match="prumo:"), postgres_limpo.begin() as c:
        c.execute(text(sql))


def test_publicacoes_simultaneas_nao_repetem_id(bib_pg: Biblioteca, relogio: Relogio) -> None:
    refs = montar(bib_pg, relogio)
    n = 6
    largada = threading.Barrier(n)
    ids: list[str] = []
    erros: list[BaseException] = []

    def publica(i: int) -> None:
        try:
            largada.wait()
            recibo = bib_pg.publicar(
                SLUG, pedido(f"Medição {i}", Tema.CUSTOS, f"medicao-evm-{i}", (refs.cus,))
            )
            ids.append(recibo.ref.id)
        except BaseException as e:  # o teste relata qualquer falha da thread
            erros.append(e)

    threads = [threading.Thread(target=publica, args=(i,)) for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert erros == []
    assert sorted(ids) == [f"CUS-{i:03d}" for i in range(2, 2 + n)]


def test_memoria_e_postgres_chegam_no_mesmo_acervo(bib_pg: Biblioteca) -> None:
    relogio_mem = Relogio()
    mem = Biblioteca(ArmazemMemoria(), relogio_mem)
    montar_completo(mem, relogio_mem)
    bib_pg._hoje = Relogio()  # mesmo calendário do zero
    montar_completo(bib_pg, bib_pg._hoje)  # type: ignore[arg-type]
    assert bib_pg.acervo(SLUG) == mem.acervo(SLUG)


def test_importar_biblioteca_markdown_para_o_postgres(bib_pg: Biblioteca, tmp_path: Path) -> None:
    relogio = Relogio()
    mem = Biblioteca(ArmazemMemoria(), relogio)
    montar_completo(mem, relogio)
    raiz = mem.exportar(SLUG, tmp_path)
    imp = bib_pg.importar(raiz)
    assert imp.achados == ()
    esperado = mem.acervo(SLUG)
    obtido = bib_pg.acervo(SLUG)
    assert dict(obtido.artefatos) == dict(esperado.artefatos)
    assert obtido.historico == esperado.historico
    assert obtido.pendencias == esperado.pendencias
    with pytest.raises(ProjetoJaExiste):
        bib_pg.importar(raiz)


def test_recusa_no_meio_da_transacao_nao_deixa_rastro(
    bib_pg: Biblioteca, relogio: Relogio, postgres_limpo: Engine
) -> None:
    montar(bib_pg, relogio)
    with postgres_limpo.connect() as c:
        antes = c.execute(text("SELECT count(*) FROM evento")).scalar_one()
    with pytest.raises(Exception, match="documentos-base vazio"):
        bib_pg.publicar(SLUG, pedido("Cronograma", Tema.PLANEJAMENTO, "cronograma"))
    with postgres_limpo.connect() as c:
        assert c.execute(text("SELECT count(*) FROM evento")).scalar_one() == antes
    assert GP
