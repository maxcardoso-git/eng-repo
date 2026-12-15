"""Fixtures da biblioteca: relógio controlado e os dois armazéns (memória e Postgres).

O Postgres vem de `tests/conftest.py`.
"""

from __future__ import annotations

import pytest
from cenario import Relogio

from prumo_motor.biblioteca.armazem import ArmazemMemoria
from prumo_motor.biblioteca.postgres import ArmazemPostgres
from prumo_motor.biblioteca.servico import Biblioteca


@pytest.fixture
def relogio() -> Relogio:
    return Relogio()


@pytest.fixture(params=["memoria", "postgres"])
def armazem(request: pytest.FixtureRequest) -> ArmazemMemoria | ArmazemPostgres:
    if request.param == "memoria":
        return ArmazemMemoria()
    return ArmazemPostgres(request.getfixturevalue("postgres_limpo"))


@pytest.fixture
def biblioteca(armazem: ArmazemMemoria | ArmazemPostgres, relogio: Relogio) -> Biblioteca:
    return Biblioteca(armazem, relogio)
