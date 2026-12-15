"""Configuração pelo ambiente e montagem dos componentes da API.

- `PRUMO_BANCO_URL` — Postgres (`postgresql+psycopg://…`). Sem ela, tudo em memória, e some ao
  parar.
- `PRUMO_ENTRA_TENANT` e `PRUMO_ENTRA_CLIENTE` — Entra ID: id do tenant e do aplicativo da API.
  Vão juntas; sem elas, só tokens `prumo_`.
- `PRUMO_IA_PROVEDOR` — `anthropic` (padrão) ou `gemini`; e a chave do provedor,
  `ANTHROPIC_API_KEY` ou `GEMINI_API_KEY`, lida só pelo SDK, na primeira chamada. A API sobe sem
  ela; o rito para por falha e diz por quê (`ia/provedor.py`).
- `PRUMO_ENTRA_ESCOPO` — o escopo que o web app pede ao Entra (padrão `api://{cliente}/acesso`).
- `PRUMO_WEB` — pasta do build do web app (`web/dist`); sem ela, procura `web/dist` ao lado do
  pacote e, sem build, sobe só a API.
- `PRUMO_MODELO` — modelo da IA (padrão do provedor, em `ia/claude.py` ou `ia/gemini.py`).

O checkpointer do LangGraph usa o mesmo banco, no esquema `langgraph`: as tabelas dele ficam fora
da história de migrações do motor.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from concurrent.futures import Executor, ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import BaseModel
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from prumo_motor.api.app import Componentes
from prumo_motor.api.autenticacao import Autenticador, VerificadorEntra
from prumo_motor.api.execucao import Execucao
from prumo_motor.api.publicacao import DestinoGit
from prumo_motor.api.registro import Registro, RegistroMemoria, RegistroPostgres
from prumo_motor.biblioteca.armazem import ArmazemMemoria
from prumo_motor.biblioteca.postgres import ArmazemPostgres, migrar
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.ia.adaptador import Motor, Resposta
from prumo_motor.ia.provedor import criar_motor, modelo_configurado

ESQUEMA_LANGGRAPH = "langgraph"


@dataclass(frozen=True)
class Config:
    url_banco: str | None = None
    entra_tenant: str | None = None
    entra_cliente: str | None = None
    entra_escopo: str | None = None
    web: str | None = None
    git: DestinoGit | None = None

    @classmethod
    def do_ambiente(cls, env: Mapping[str, str] = os.environ) -> Config:
        tenant = env.get("PRUMO_ENTRA_TENANT") or None
        cliente = env.get("PRUMO_ENTRA_CLIENTE") or None
        if bool(tenant) != bool(cliente):
            raise ValueError("PRUMO_ENTRA_TENANT e PRUMO_ENTRA_CLIENTE vão juntas")
        return cls(
            env.get("PRUMO_BANCO_URL") or None,
            tenant,
            cliente,
            env.get("PRUMO_ENTRA_ESCOPO") or (f"api://{cliente}/acesso" if cliente else None),
            env.get("PRUMO_WEB") or None,
            DestinoGit.do_ambiente(env),
        )


class MotorPreguicoso:
    """Cria o motor do provedor configurado (`ia/provedor.py`) na primeira chamada: a API sobe e
    lê sem a chave da IA."""

    def __init__(self) -> None:
        self._motor: Motor | None = None
        self.modelo = modelo_configurado()

    def chamar[T: BaseModel](
        self, no: str, contexto: str, pedido: str, esquema: type[T]
    ) -> Resposta[T]:
        if self._motor is None:
            self._motor = criar_motor()
            self.modelo = self._motor.modelo
        return self._motor.chamar(no, contexto, pedido, esquema)


def checkpointer_postgres(url: str) -> tuple[BaseCheckpointSaver, Callable[[], None]]:
    """PostgresSaver num pool próprio, no esquema `langgraph`. Devolve o saver e quem fecha."""
    import psycopg
    from langgraph.checkpoint.postgres import PostgresSaver
    from psycopg.rows import dict_row
    from psycopg_pool import ConnectionPool

    conninfo = make_url(url).set(drivername="postgresql").render_as_string(hide_password=False)
    with psycopg.connect(conninfo, autocommit=True) as c:
        c.execute(f"CREATE SCHEMA IF NOT EXISTS {ESQUEMA_LANGGRAPH}")
    pool = ConnectionPool(
        conninfo,
        min_size=1,
        max_size=8,
        open=True,
        kwargs={
            "autocommit": True,
            "prepare_threshold": 0,
            "row_factory": dict_row,
            "options": f"-c search_path={ESQUEMA_LANGGRAPH}",
        },
    )
    saver = PostgresSaver(pool)  # type: ignore[arg-type]
    saver.setup()
    return saver, pool.close


def montar(
    config: Config,
    motor: Motor | None = None,
    executor: Executor | None = None,
    hoje: Callable[[], date] = date.today,
    chave_entra: Any = None,
) -> Componentes:
    fechar: list[Callable[[], None]] = []
    registro: Registro
    checkpointer: BaseCheckpointSaver
    if config.url_banco:
        engine = create_engine(config.url_banco, pool_pre_ping=True)
        migrar(engine)
        armazem: ArmazemMemoria | ArmazemPostgres = ArmazemPostgres(engine)
        registro = RegistroPostgres(engine)
        checkpointer, fechar_pool = checkpointer_postgres(config.url_banco)
        fechar += [fechar_pool, engine.dispose]
    else:
        armazem, registro, checkpointer = ArmazemMemoria(), RegistroMemoria(), InMemorySaver()
    if executor is None:
        executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="rito")
        fechar.insert(0, lambda: executor.shutdown(wait=True, cancel_futures=False))
    bib = Biblioteca(armazem, hoje)
    entra = (
        VerificadorEntra(config.entra_tenant, config.entra_cliente, chave_entra)
        if config.entra_tenant and config.entra_cliente
        else None
    )

    def fechar_tudo() -> None:
        for f in fechar:
            f()

    return Componentes(
        bib=bib,
        registro=registro,
        execucao=Execucao(bib, motor or MotorPreguicoso(), checkpointer, registro, executor),
        autenticador=Autenticador(registro, entra),
        fechar=fechar_tudo,
        git=config.git,
        entra=(
            {
                "tenant": config.entra_tenant,
                "cliente": config.entra_cliente,
                "escopo": config.entra_escopo or f"api://{config.entra_cliente}/acesso",
            }
            if entra
            else None
        ),
    )
