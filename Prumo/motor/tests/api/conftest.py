"""A API com a IA gravada, executor síncrono e relógio fixo; memória ou Postgres."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from concurrent.futures import Executor
from dataclasses import dataclass
from typing import Any

import pytest
from apoio_api import CHAVE_ENTRA, CLIENTE, HOJE, OPERADORA, TENANT
from fastapi.testclient import TestClient

from prumo_motor.api.app import Componentes, criar_app
from prumo_motor.api.autenticacao import criar_token
from prumo_motor.api.config import Config
from prumo_motor.api.config import montar as montar_componentes
from prumo_motor.api.execucao import Sincrono
from prumo_motor.exemplos import ritos_de_entrada as entrada
from prumo_motor.ia.adaptador import Motor
from prumo_motor.ia.gravado import MotorGravado


@dataclass
class Api:
    cliente: TestClient
    c: Componentes
    token: str
    auditor: str

    def h(self, token: str | None = None) -> dict[str, str]:
        return {"Authorization": f"Bearer {token or self.token}"}

    def get(self, caminho: str, token: str | None = None, **kw: Any) -> Any:
        return self.cliente.get(caminho, headers=self.h(token), **kw)

    def post(self, caminho: str, token: str | None = None, **kw: Any) -> Any:
        return self.cliente.post(caminho, headers=self.h(token) | kw.pop("headers", {}), **kw)


MontadorApi = Callable[..., Api]


@pytest.fixture
def montar_api() -> Iterator[MontadorApi]:
    abertos: list[TestClient] = []

    def montar(
        gravacoes: dict[str, Any] | None = None,
        motor: Motor | None = None,
        executor: Executor | None = None,
        config: Config | None = None,
    ) -> Api:
        motor = motor or MotorGravado(gravacoes or entrada.GRAVACOES_ASSUNCAO)
        c = montar_componentes(
            config or Config(entra_tenant=TENANT, entra_cliente=CLIENTE),
            motor=motor,
            executor=executor or Sincrono(),
            hoje=lambda: HOJE,
            chave_entra=lambda _token: CHAVE_ENTRA.public_key(),
        )
        operadora = criar_token(
            c.registro, OPERADORA, "pessoa", ["ler", "operar"], "teste", c.agora()
        )
        auditor = criar_token(
            c.registro, "Auditoria interna", "pessoa", ["auditar"], "teste", c.agora()
        )
        cliente = TestClient(criar_app(c))
        cliente.__enter__()
        abertos.append(cliente)
        return Api(cliente, c, operadora, auditor)

    yield montar
    for cliente in abertos:
        cliente.__exit__(None, None, None)
