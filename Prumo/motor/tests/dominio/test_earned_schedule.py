"""Earned Schedule (prumo-custos, controle-custos-e-desenvolvimento.md §5): IDP(t) = ES / AT."""

from __future__ import annotations

from datetime import date

import pytest

from prumo_motor.dominio.evm import earned_schedule

INICIO = date(2026, 8, 1)
CURVA = [
    (date(2026, 8, 31), 200_000.0),
    (date(2026, 9, 30), 400_000.0),
    (date(2026, 10, 31), 600_000.0),
]


def test_es_interpola_na_curva_de_vp_planejado():
    # VA 500 mil em 31/10: o VP valia 500 mil no meio de outubro (30/09 + 15,5 dias)
    p = earned_schedule(INICIO, CURVA, date(2026, 10, 31), 500_000)
    assert p is not None
    assert p.at_dias == 91
    assert p.es_dias == pytest.approx(60 + 15.5)
    assert p.idp_t.valor == pytest.approx(75.5 / 91)
    assert p.vpr_t_dias == pytest.approx(-15.5)
    assert p.idp_t.formula == "ES / AT (Earned Schedule)" and not p.limitado


def test_no_prazo_idp_t_e_um():
    p = earned_schedule(INICIO, CURVA, date(2026, 10, 31), 600_000)
    assert p is not None and p.idp_t.valor == pytest.approx(1.0) and p.vpr_t_dias == 0


def test_va_alem_do_vp_conhecido_nao_se_extrapola():
    p = earned_schedule(INICIO, CURVA, date(2026, 10, 31), 650_000)
    assert p is not None and p.limitado and p.idp_t.valor == pytest.approx(1.0)


def test_sem_tempo_decorrido_ou_sem_curva_nao_ha_indice():
    assert earned_schedule(INICIO, CURVA, INICIO, 0) is None
    assert earned_schedule(INICIO, [], date(2026, 9, 1), 10) is None
    # ponto fora da janela (antes do início ou depois do corte) não entra
    assert earned_schedule(date(2026, 9, 15), CURVA[:1], date(2026, 9, 20), 1) is None
