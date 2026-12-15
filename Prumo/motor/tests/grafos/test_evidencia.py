"""Datas e valores lidos do trecho citado: a IA não é fonte de número (Art. 6)."""

from datetime import date

import pytest

from prumo_motor.grafos.evidencia import (
    data_confere,
    datas_no_texto,
    numeros_sem_fonte,
    valor_confere,
    valores_no_texto,
    valores_que_exigem_fonte,
)


def test_datas_nos_formatos_de_contrato_ata_e_email():
    texto = (
        "Início: 01/02/2027; assinado em 15 de março de 2026, registrado em 2026-03-15; "
        "1º de abril de 2027; 15.07.2026; dia inexistente 31/02/2026"
    )
    assert datas_no_texto(texto) == [
        date(2027, 2, 1),
        date(2026, 3, 15),
        date(2027, 4, 1),
        date(2026, 7, 15),
    ]
    assert data_confere(date(2027, 2, 1), "Início dos serviços: 01/02/2027")
    assert not data_confere(date(2027, 1, 2), "Início dos serviços: 01/02/2027")  # dd/mm, não mm/dd


@pytest.mark.parametrize(
    ("texto", "valor"),
    [
        ("Valor global: R$ 1.200.000,00", 1_200_000),
        ("passa a R$ 2,7 milhões", 2_700_000),
        ("cerca de R$ 900 mil", 900_000),
        ("teto de 1,5 mi", 1_500_000),
        ("acima de R$ 60.000", 60_000),
        ("R$ 3 bi", 3_000_000_000),
    ],
)
def test_valores_em_reais_do_jeito_brasileiro(texto, valor):
    assert valor_confere(valor, texto)


def test_numero_de_data_nao_vira_valor_e_valor_errado_nao_confere():
    assert valores_no_texto("Início em 01/02/2027, prazo de 10 meses") == [10]
    assert not valor_confere(1_500_000, "Valor global: R$ 1.200.000,00")
    assert valor_confere(1_199_000, "R$ 1,2 milhão")  # arredondamento de 0,5%


# --- texto livre da IA: valor e data só se vierem do que ela leu --------------------------------


def test_valor_que_exige_fonte_e_dinheiro_percentual_ou_milhar():
    texto = (
        "Cláusula 7, 6 pessoas, Art. 3, contrato 112/2025, R-01, FON-003 v1 — "
        "R$ 2,7 milhões, 15%, 1.200 horas, 900 mil"
    )
    assert valores_que_exigem_fonte(texto) == [
        ("R$ 2,7 milhões", 2_700_000.0),
        ("15%", 15.0),
        ("1.200", 1_200.0),
        ("900 mil", 900_000.0),
    ]


def test_numero_sem_fonte_aponta_o_que_a_ia_produziu():
    recebido = "Data: 2026-12-11. Valor global: R$ 2.700.000,00. Em produção desde 10/09/2026."
    assert numeros_sem_fonte("R$ 2,7 milhões; desde 10 de setembro de 2026; hoje", recebido) == []
    assert numeros_sem_fonte("hoje (11/12/2026)", recebido) == []  # a data do rito vai no pedido
    assert numeros_sem_fonte("Restam R$ 1,5 milhão (44%) até 15/12/2026.", recebido) == [
        "valor 'R$ 1,5 milhão' não está nas fontes nem no pedido",
        "valor '44%' não está nas fontes nem no pedido",
        "data 15/12/2026 não está nas fontes nem no pedido",
    ]
