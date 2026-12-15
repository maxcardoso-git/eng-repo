"""Portões de entrada (G0 e GA): checklist, as duas dimensões que bloqueiam e o veredito."""

import pytest

from prumo_motor.dominio.gates import AvaliacaoDimensao, Dimensao, Veredito
from prumo_motor.dominio.limiares import Limiares
from prumo_motor.dominio.numero import Farol
from prumo_motor.dominio.portoes import (
    ITENS,
    Atendimento,
    ItemAvaliado,
    avaliar_portao,
    farol_custo_g0,
    farol_custo_ga,
    farol_riscos_iniciais,
)
from prumo_motor.dominio.riscos import Risco
from prumo_motor.dominio.ritos import Gate

LIM = Limiares()
VERDE_C = AvaliacaoDimensao(Dimensao.CUSTO, Farol.VERDE, "teto com fonte")
VERDE_R = AvaliacaoDimensao(Dimensao.RISCO, Farol.VERDE, "riscos com resposta")
TEXTO_SEGURAR = {Gate.G0: "Recomendo não iniciar sem", Gate.GA: "Recomendo não assumir sem"}


def checklist(gate: Gate, faltam: set[str] = frozenset()) -> list[ItemAvaliado]:
    return [
        ItemAvaliado(
            i,
            Atendimento.FALTA if i.chave in faltam else Atendimento.CUMPRIDO,
            "PEN-001" if i.chave in faltam else "INI-001 v1",
        )
        for i in ITENS[gate]
    ]


def avaliar(gate, faltam=frozenset(), custo=VERDE_C, risco=VERDE_R, revisor="Bia (PMO)", **kw):
    return avaliar_portao(
        gate, checklist(gate, faltam), custo, risco, LIM, revisor, alcada_formalizada=True, **kw
    )


@pytest.mark.parametrize("gate", [Gate.G0, Gate.GA])
def test_tudo_cumprido_com_revisor_recomenda_prosseguir(gate):
    r = avaliar(gate)
    assert r.veredito is Veredito.PROSSEGUIR
    assert r.texto == {Gate.G0: "Recomendo iniciar", Gate.GA: "Recomendo assumir"}[gate]
    assert "decide o patrocinador" in r.natureza


def test_sem_revisor_independente_nunca_e_prosseguir_limpo():
    r = avaliar(Gate.G0, revisor=None)
    assert r.veredito is Veredito.COM_RESSALVAS
    assert "[SEM ASSEGURAÇÃO INDEPENDENTE]" in r.ressalvas


@pytest.mark.parametrize(
    ("gate", "chave"),
    [
        (Gate.G0, "termo"),
        (Gate.G0, "alcada"),
        (Gate.G0, "teto"),
        (Gate.G0, "biblioteca"),
        (Gate.GA, "marco"),
        (Gate.GA, "mapa"),
        (Gate.GA, "linha_de_base"),
        (Gate.GA, "inventario"),
    ],
)
def test_item_que_bloqueia_segura_e_vira_condicao_nomeada(gate, chave):
    r = avaliar(gate, {chave})
    assert r.veredito is Veredito.SEGURAR
    rotulo = next(i.rotulo for i in ITENS[gate] if i.chave == chave)
    assert rotulo in r.condicoes
    assert r.texto.startswith(TEXTO_SEGURAR[gate]) and rotulo in r.texto


def test_sem_mandato_no_ga_limita_a_assumir_com_ressalvas():
    r = avaliar(Gate.GA, {"mandato"})
    assert r.veredito is Veredito.COM_RESSALVAS
    assert r.texto == "Assumir com ressalvas"


def test_custo_ou_risco_vermelho_segura_mesmo_com_checklist_completo():
    r = avaliar(Gate.GA, risco=AvaliacaoDimensao(Dimensao.RISCO, Farol.VERMELHO, "R-01, R-02"))
    assert r.veredito is Veredito.SEGURAR
    c = avaliar(Gate.G0, custo=AvaliacaoDimensao(Dimensao.CUSTO, Farol.VERMELHO, "sem teto"))
    assert c.veredito is Veredito.SEGURAR


def test_fonte_declarada_nao_localizada_bloqueia():
    r = avaliar(Gate.GA, bloqueios=["contrato declarado e não localizado (PEN-002)"])
    assert r.veredito is Veredito.SEGURAR
    assert "PEN-002" in r.texto


def test_checklist_incompleto_ou_fora_de_ordem_e_recusado():
    itens = checklist(Gate.G0)
    with pytest.raises(ValueError, match="incompleto ou fora de ordem"):
        avaliar_portao(Gate.G0, itens[1:], VERDE_C, VERDE_R, LIM, "x", True)
    with pytest.raises(ValueError):
        avaliar_portao(Gate.G0, list(reversed(itens)), VERDE_C, VERDE_R, LIM, "x", True)


def test_item_sem_evidencia_nao_entra():
    with pytest.raises(ValueError, match="ok verbal"):
        ItemAvaliado(ITENS[Gate.G0][0], Atendimento.CUMPRIDO, "  ")


def test_sem_alcada_formalizada_marca_a_natureza():
    r = avaliar_portao(
        Gate.GA, checklist(Gate.GA), VERDE_C, VERDE_R, LIM, "x", alcada_formalizada=False
    )
    assert "[SEM ALÇADA FORMALIZADA]" in r.natureza


def test_farol_de_custo():
    assert farol_custo_g0(None, None, None).farol is Farol.VERMELHO
    assert farol_custo_g0(900_000, "ordem_de_grandeza", "e-mail").farol is Farol.AMARELO
    assert farol_custo_g0(900_000, "teto", "contrato").farol is Farol.VERDE
    assert farol_custo_ga(None, None).evidencia == "[ONT TOTAL NÃO RASTREÁVEL]"
    assert farol_custo_ga("aditivo 2", None).farol is Farol.AMARELO
    assert farol_custo_ga("aditivo 2", "extrato").farol is Farol.VERDE


def _risco(i, nota_p, nota_i, resposta=False, dono="Ana"):
    return Risco(f"R-0{i}", 0.4, 10_000, nota_p, nota_i, dono=dono, com_resposta=resposta)


def test_farol_de_riscos_iniciais():
    dois_altos = [_risco(1, 4, 4), _risco(2, 5, 4)]
    assert farol_riscos_iniciais(dois_altos, LIM, True).farol is Farol.VERMELHO
    um_alto = [_risco(1, 4, 4), _risco(2, 5, 4, resposta=True)]
    assert farol_riscos_iniciais(um_alto, LIM, True).farol is Farol.AMARELO
    sem_dono = [_risco(1, 2, 2, dono=None)]
    f = farol_riscos_iniciais(sem_dono, LIM, True)
    assert f.farol is Farol.AMARELO and "sem dono: R-01" in f.evidencia
    assert farol_riscos_iniciais([_risco(1, 2, 2)], LIM, True).farol is Farol.VERDE
    assert farol_riscos_iniciais([], LIM, True).farol is Farol.AMARELO
    assert farol_riscos_iniciais(dois_altos, LIM, False).farol is Farol.AMARELO
