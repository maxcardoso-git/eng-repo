"""Fixtures compartilhadas: o Postgres descartável dos testes.

O Postgres é um cluster criado com `initdb` para a sessão de testes, só em `localhost`, numa porta
livre, apagado no fim. Para usar um banco já existente (CI, por exemplo), defina
`PRUMO_TESTE_POSTGRES=postgresql+psycopg://...` — o banco precisa estar vazio.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, create_engine, text

import prumo_motor.api.tabelas  # noqa: F401  (as tabelas da API entram no metadata)
from prumo_motor.biblioteca.postgres import metadata, migrar


def _porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def url_postgres(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    if url := os.environ.get("PRUMO_TESTE_POSTGRES"):
        yield url
        return
    initdb, pg_ctl = shutil.which("initdb"), shutil.which("pg_ctl")
    if not (initdb and pg_ctl):
        pytest.skip("Postgres indisponível: instale-o ou defina PRUMO_TESTE_POSTGRES")
    raiz = tmp_path_factory.mktemp("pg")
    dados = raiz / "dados"
    subprocess.run(
        [initdb, "-D", str(dados), "-U", "prumo", "--auth=trust", "-E", "UTF8", "--locale=C"],
        check=True,
        capture_output=True,
    )
    porta = _porta_livre()
    opcoes = f"-p {porta} -c listen_addresses=localhost -c unix_socket_directories=''"
    subprocess.run(
        [pg_ctl, "-D", str(dados), "-l", str(raiz / "postgres.log"), "-o", opcoes, "-w", "start"],
        check=True,
        capture_output=True,
    )
    try:
        admin = create_engine(
            f"postgresql+psycopg://prumo@localhost:{porta}/postgres", isolation_level="AUTOCOMMIT"
        )
        with admin.connect() as c:
            c.execute(text("CREATE DATABASE prumo_teste"))
        admin.dispose()
        yield f"postgresql+psycopg://prumo@localhost:{porta}/prumo_teste"
    finally:
        subprocess.run(
            [pg_ctl, "-D", str(dados), "-m", "fast", "-w", "stop"], capture_output=True, check=False
        )


@pytest.fixture(scope="session")
def engine_postgres(url_postgres: str) -> Iterator[Engine]:
    engine = create_engine(url_postgres)
    migrar(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def postgres_limpo(engine_postgres: Engine) -> Engine:
    tabelas = ", ".join(t.name for t in metadata.sorted_tables)
    with engine_postgres.begin() as c:
        c.execute(text(f"TRUNCATE {tabelas} RESTART IDENTITY CASCADE"))
    return engine_postgres
