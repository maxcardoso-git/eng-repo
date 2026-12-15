"""Quem decide, quem estima, o GP e o dono de pendência são pessoas com nome (Art. 2).

"eu" ou "o time" registrados na ata não dizem quem decidiu: o rito devolve a pergunta pedindo o
nome.
"""

from __future__ import annotations

import pydantic
import pytest

from prumo_motor.grafos.entrada_esquemas import DecisaoPortao
from prumo_motor.grafos.esquemas import Decisao, _nome_de_pessoa

NAO_NOMEIAM = [
    "eu",
    "Eu",
    " nós ",
    "A gente",
    "o time",
    "Equipe",
    "n/a",
    "-",
    "x",
    "?",
    "Fulano de Tal",
    "TESTE",
    "você",
]
NOMEIAM = [
    "Jorge Prado",
    "Ana",
    "Squad Atendimento (equipe que executa)",
    "Paula Reis (coordenação de operações)",
    "área de operações",
    "CCB do projeto",
]


@pytest.mark.parametrize("valor", NAO_NOMEIAM)
def test_pronome_coletivo_vago_e_marca_de_teste_nao_nomeiam(valor):
    with pytest.raises(ValueError, match="não nomeia uma pessoa"):
        _nome_de_pessoa(valor, "quem")


@pytest.mark.parametrize("valor", NOMEIAM)
def test_nome_de_pessoa_area_ou_instancia_passam(valor):
    assert _nome_de_pessoa(valor, "quem") == valor.strip()


def test_decisao_do_pedido_fora_da_base_recusa_eu():
    with pytest.raises(pydantic.ValidationError, match="não nomeia uma pessoa"):
        Decisao.model_validate({"escolha": "A", "quem": "eu", "papel": "Decidir"})
    d = Decisao.model_validate(
        {"escolha": "A", "quem": "Jorge Prado", "papel": "presidente do CCB"}
    )
    assert d.quem == "Jorge Prado"


def test_decisao_do_portao_de_entrada_recusa_eu():
    with pytest.raises(pydantic.ValidationError, match="não nomeia uma pessoa"):
        DecisaoPortao.model_validate({"escolha": "segurar", "quem": "Eu", "papel": "patrocinador"})
