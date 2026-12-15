"""Fixtures dos ritos: os exemplos nos dois armazéns (memória e Postgres), com a IA gravada."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import date
from typing import Any

import pytest

from prumo_motor.biblioteca.armazem import ArmazemMemoria
from prumo_motor.biblioteca.postgres import ArmazemPostgres
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.exemplos import ritos_de_entrada as entrada
from prumo_motor.exemplos import tela_exportacao as ex
from prumo_motor.grafos.entrada import RitoDeEntrada
from prumo_motor.grafos.pedido_fora_da_base import PedidoForaDaBase
from prumo_motor.ia.adaptador import IA
from prumo_motor.ia.gravado import MotorGravado

HOJE = date(2026, 11, 20)


@pytest.fixture(params=["memoria", "postgres"])
def bib(request: pytest.FixtureRequest) -> Biblioteca:
    if request.param == "memoria":
        armazem: ArmazemMemoria | ArmazemPostgres = ArmazemMemoria()
    else:
        armazem = ArmazemPostgres(request.getfixturevalue("postgres_limpo"))
    return Biblioteca(armazem, lambda: HOJE)


@pytest.fixture
def bib_memoria() -> Biblioteca:
    return Biblioteca(ArmazemMemoria(), lambda: HOJE)


@pytest.fixture
def refs(bib: Biblioteca) -> dict[str, str]:
    return ex.montar_projeto(bib)


Montador = Callable[..., tuple[PedidoForaDaBase, MotorGravado]]


@pytest.fixture
def montar_rito() -> Montador:
    """Rito com IA gravada; `troca` substitui a gravação de um nó."""

    def montar(bib: Biblioteca, **troca: Any) -> tuple[PedidoForaDaBase, MotorGravado]:
        gravacoes: Mapping[str, Any] = {**ex.GRAVACOES, **troca}
        motor = MotorGravado(gravacoes)
        contador = iter(range(1, 1000))
        return PedidoForaDaBase(bib, IA(motor), novo_id=lambda: f"rito-{next(contador)}"), motor

    return montar


MontadorEntrada = Callable[..., tuple[RitoDeEntrada, MotorGravado]]


@pytest.fixture
def montar_entrada() -> MontadorEntrada:
    """Rito de entrada com IA gravada. `base` escolhe o cenário; `troca` substitui um nó."""

    def montar(
        bib: Biblioteca, base: str = "abertura", **troca: Any
    ) -> tuple[RitoDeEntrada, MotorGravado]:
        gravacoes = entrada.GRAVACOES_ABERTURA if base == "abertura" else entrada.GRAVACOES_ASSUNCAO
        motor = MotorGravado({**gravacoes, **troca})
        contador = iter(range(1, 1000))
        return RitoDeEntrada(bib, IA(motor), novo_id=lambda: f"rito-{next(contador)}"), motor

    return montar
