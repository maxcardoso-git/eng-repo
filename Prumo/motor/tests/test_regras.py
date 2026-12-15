"""Regras de roteamento, ritos e as travas da constituição no domínio."""

import pytest

from prumo_motor.dominio import custos, evm, riscos
from prumo_motor.dominio.limiares import Limiares, Origem
from prumo_motor.dominio.numero import Farol, Lacuna, Metrica
from prumo_motor.dominio.ritos import RITOS, Agente, Gate, validar_definicoes
from prumo_motor.dominio.roteamento import (
    Acao,
    FatoExecucao,
    InicioProjeto,
    TipoFatoExecucao,
    escolher_agente,
    escolher_rito_de_entrada,
)

A = Agente


# --- roteamento -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("candidatos", "esperado"),
    [
        ({A.CUSTOS, A.RISCOS}, A.CUSTOS),
        ({A.GATES, A.CUSTOS}, A.GATES),
        ({A.RISCOS, A.CONTROLE}, A.RISCOS),
        ({A.CONTROLE}, A.CONTROLE),
        ({A.PLANEJAMENTO, A.QUALIFICACAO}, A.ORQUESTRADOR),
        (set(), A.ORQUESTRADOR),
    ],
)
def test_precedencia(candidatos, esperado):
    assert escolher_agente(candidatos).agente is esperado


def test_art7_solucao_embutida_vai_para_resolucao_antes_de_custos():
    escolha = escolher_agente({A.CUSTOS}, solucao_embutida=True)
    assert escolha.agente is A.RESOLUCAO
    assert "Art. 7" in escolha.motivo


CONTRATO = "99-fontes-externas/2026-01-10_contrato_v1.pdf"


@pytest.mark.parametrize(
    ("inicio", "fatos", "acao", "rito"),
    [
        (InicioProjeto.FUTURO, [], Acao.RODAR_RITO, "Abertura"),
        (
            InicioProjeto.PASSADO,
            [FatoExecucao(TipoFatoExecucao.ENTREGA_EM_PRODUCAO, CONTRATO)],
            Acao.RODAR_RITO,
            "Assunção",
        ),
        (
            InicioProjeto.DESCONHECIDO,
            [FatoExecucao(TipoFatoExecucao.ADITIVO_ASSINADO, CONTRATO)],
            Acao.RODAR_RITO,
            "Assunção",
        ),
        (InicioProjeto.PASSADO, [], Acao.PERGUNTAR, None),
        (
            InicioProjeto.FUTURO,
            [FatoExecucao(TipoFatoExecucao.ACEITE_EMITIDO, CONTRATO)],
            Acao.EXPOR_CONTRADICAO,
            None,
        ),
    ],
)
def test_abertura_ou_assuncao_por_evidencia(inicio, fatos, acao, rito):
    decisao = escolher_rito_de_entrada(inicio, fatos)
    assert decisao.acao is acao
    assert (decisao.rito.nome if decisao.rito else None) == rito


def test_sem_fato_a_pergunta_leva_hipotese_abertura():
    decisao = escolher_rito_de_entrada(InicioProjeto.PASSADO, [])
    assert decisao.hipotese is RITOS["Abertura"]


def test_contradicao_declarada_x_fonte_nunca_escolhe_em_silencio():
    decisao = escolher_rito_de_entrada(
        InicioProjeto.FUTURO,
        [],
        contradicao="cliente diz 'projeto novo'; aditivo assinado em 03/2026",
    )
    assert decisao.acao is Acao.EXPOR_CONTRADICAO
    assert decisao.rito is None


def test_dizer_que_tem_nao_e_ter():
    with pytest.raises(ValueError):
        FatoExecucao(TipoFatoExecucao.ENTREGA_EM_PRODUCAO, fonte="  ")


# --- ritos ------------------------------------------------------------------------------


def test_invariantes_dos_ritos():
    assert validar_definicoes() == []
    assert len(RITOS) == 7
    assert RITOS["Assunção"].fecha_em is Gate.GA


def test_controle_fica_fora_da_assuncao():
    assert A.CONTROLE not in RITOS["Assunção"].sequencia


# --- travas da constituição -------------------------------------------------------------


def test_art6_metrica_sem_formula_nao_existe():
    with pytest.raises(ValueError):
        Metrica("IDC", 0.9, "  ")


def test_art6_ent_sem_justificativa_nao_existe():
    m = evm.Medicao(vp=100, va=90, cr=100, ont=1_000)
    with pytest.raises(ValueError):
        evm.ent(m, evm.FormulaENT.DESEMPENHO_ATUAL, justificativa="")


def test_art1_probabilidade_historica_sem_fonte():
    with pytest.raises(ValueError):
        riscos.probabilidade(3, historico=0.5)


def test_art9_lacuna_sem_dono_ou_prazo():
    with pytest.raises(ValueError):
        Lacuna("ONT do projeto", dono="", prazo="2026-12-20")


def test_calibracao_exige_fonte_e_fica_registrada():
    lim = Limiares().calibrar("ata DEC-03 do G1", idc_bloqueio=0.88)
    assert lim.idc_bloqueio.origem is Origem.CALIBRADO
    assert lim.idc_bloqueio.fonte == "ata DEC-03 do G1"
    assert Limiares().declaracao() == "Limiares: defaults do framework"
    with pytest.raises(KeyError):
        Limiares().calibrar("ata", limiar_inventado=1)


def test_idc_imaturo_nao_bloqueia():
    # VA de 8% do ONT: IDC baixo é indicativo, não gatilho (§4.1)
    m = evm.Medicao(vp=200_000, va=160_000, cr=220_000, ont=2_000_000)
    assert evm.maturidade_idc(m, Limiares()) is evm.Maturidade.INDICATIVO
    pedido = custos.Pedido(
        "ajuste de relatório", 5_000, "bottom-up da equipe", na_linha_de_base=True
    )
    ctx = custos.ContextoCusto(
        medicao=m,
        serie_idc=[0.70, 0.72, 0.727],
        vp_restante_periodo=50_000,
        comprometido_periodo=10_000,
        limiares=Limiares(),
        riscos_novos=[],
    )
    c = custos.classificar_pedido(pedido, ctx)
    assert c.farol is Farol.VERDE
    assert c.recomendacao is custos.Recomendacao.RECOMENDAR


def test_mudanca_que_cabe_no_vp_ainda_vai_ao_ccb():
    m = evm.Medicao(vp=500_000, va=500_000, cr=480_000, ont=2_000_000)
    pedido = custos.Pedido("nova tela", 20_000, "análoga", na_linha_de_base=False)
    ctx = custos.ContextoCusto(m, [1.0, 1.02, 1.04], 100_000, 10_000, Limiares(), riscos_novos=[])
    c = custos.classificar_pedido(pedido, ctx)
    assert (c.caixa, c.farol, c.recomendacao) == (
        custos.Caixa.MUDANCA,
        Farol.VERDE,
        custos.Recomendacao.ENCAMINHAR_CCB,
    )


def test_contingencia_nao_paga_feature_nova():
    m = evm.Medicao(vp=500_000, va=500_000, cr=480_000, ont=2_000_000)
    pedido = custos.Pedido("nova tela", 50_000, "análoga", na_linha_de_base=False)
    ctx = custos.ContextoCusto(
        m,
        [1.0, 1.0, 1.04],
        30_000,
        0,
        Limiares(),
        contingencia_disponivel_com_dono=500_000,
        riscos_novos=[],
    )
    assert custos.classificar_pedido(pedido, ctx).farol is Farol.VERMELHO


def test_riscos_nao_mapeados_impedem_recomendar():
    m = evm.Medicao(vp=500_000, va=500_000, cr=480_000, ont=2_000_000)
    pedido = custos.Pedido("ajuste", 5_000, "bottom-up", na_linha_de_base=True)
    ctx = custos.ContextoCusto(m, [1.0, 1.0, 1.04], 30_000, 0, Limiares(), riscos_novos=None)
    assert custos.classificar_pedido(pedido, ctx).recomendacao is custos.Recomendacao.MAPEAR_RISCOS


def test_idpt_ont_indefinido_quando_cr_atinge_ont():
    with pytest.raises(ValueError):
        evm.idpt_ont(evm.Medicao(vp=1_000, va=800, cr=1_000, ont=1_000))
