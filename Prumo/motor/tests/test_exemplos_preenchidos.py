"""Testes de ouro: o motor reproduz `comum/exemplos-preenchidos.md`.

Projeto de referência do exemplo: ONT = R$ 2.000.000, T = ±10% = R$ 200.000, controle mensal.
"""

import pytest

from prumo_motor.dominio import custos, evm, gates, riscos
from prumo_motor.dominio.limiares import Limiares
from prumo_motor.dominio.numero import Farol, Lacuna

ONT = 2_000_000
T = 200_000
LIMIARES_DO_EXEMPLO = Limiares().calibrar("ata de calibração do G1", tolerancia_custo=0.10)

R07 = riscos.Risco(
    "R-07", p=0.65, impacto=150_000, nota_p=4, nota_i=4, dono="Gerente da plataforma"
)
R12 = riscos.Risco("R-12", p=0.40, impacto=76_000, nota_p=3, nota_i=3, dono="Arquitetura")
R18 = riscos.Risco("R-18", p=0.20, impacto=200_000, nota_p=2, nota_i=5, dono="Fornecedor Z")

MEDICAO_MES_4 = evm.Medicao(vp=800_000, va=680_000, cr=790_000, ont=ONT)
SERIE_IDC = [0.88, 0.87, 680_000 / 790_000]  # "3º período consecutivo < 0,90"


# --- §1 risco bem escrito ---------------------------------------------------------------


def test_s1_risco_r07():
    assert R07.emv().valor == pytest.approx(97_500)
    assert R07.score() == 16
    assert R07.alto(LIMIARES_DO_EXEMPLO)


def test_s5_2_escala_de_impacto_instanciada_para_t():
    # "I=1 ≈ R$ 10 mil · I=2 ≈ R$ 36 mil · I=3 ≈ R$ 76 mil · I=4 ≈ R$ 150 mil"
    esperado = {1: 10_000, 2: 36_000, 3: 76_000, 4: 150_000}
    for nota, valor in esperado.items():
        assert riscos.impacto_custo(nota, T).valor == pytest.approx(valor)


def test_historico_vence_a_tabela():
    p = riscos.probabilidade(4, historico=2 / 3, fonte_historico="fechamento dos projetos X e Y")
    assert p.valor == pytest.approx(0.667, abs=1e-3)
    assert "histórica" in p.formula


# --- §2 reserva de contingência ---------------------------------------------------------


def test_s2_reserva_p80_e_p90():
    trio = [R07, R12, R18]
    assert sum(r.emv().valor for r in trio) == pytest.approx(167_900)
    p80 = riscos.reserva(trio, 0.80)
    p90 = riscos.reserva(trio, 0.90)
    assert round(p80.valor, -2) == 263_300
    assert round(p90.valor, -2) == 313_300
    assert "independentes" in " ".join(p80.notas)


def test_s2_soma_de_emv_e_o_p50_nao_a_reserva():
    assert riscos.reserva([R07, R12, R18], 0.50).valor == pytest.approx(167_900)


# --- §3 veredito de G3 ------------------------------------------------------------------


def test_s3_metricas_do_periodo():
    m = MEDICAO_MES_4
    assert evm.va_acumulado(m).valor == pytest.approx(0.34)
    assert evm.maturidade_idc(m, LIMIARES_DO_EXEMPLO) is evm.Maturidade.GATILHO
    assert evm.vc(m).valor == -110_000
    assert round(evm.idc(m).valor, 3) == 0.861
    assert evm.idp(m).valor == pytest.approx(0.85)

    ent = evm.ent(m, evm.FormulaENT.DESEMPENHO_ATUAL, "o desvio é sistêmico em 3 períodos")
    assert int(ent.valor / 1000) == 2_323
    assert ent.formula == "ONT / IDC"
    assert int(evm.vnt(m, ent).valor / 1000) == -323
    assert abs(evm.vnt(m, ent).valor) / ONT > LIMIARES_DO_EXEMPLO.tolerancia_custo.valor
    assert int(evm.ept(m, ent).valor / 1000) == 1_533
    assert round(evm.idpt_ont(m).valor, 3) == 1.091
    assert evm.idc_sustentado_abaixo(SERIE_IDC, LIMIARES_DO_EXEMPLO)


def test_s3_farois_e_veredito_segurar():
    lim = LIMIARES_DO_EXEMPLO
    custo = gates.farol_custo_g3(MEDICAO_MES_4, SERIE_IDC, lim)
    risco = gates.farol_risco_g3([R07, R18], lim, consumo_contingencia=0.60, avanco_va=0.34)
    prazo = gates.farol_prazo_g3(0.85, lim, afeta_caminho_critico=False, trecho_final=False)
    assert (custo.farol, risco.farol, prazo.farol) == (
        Farol.VERMELHO,
        Farol.VERMELHO,
        Farol.AMARELO,
    )
    assert "+26%" in risco.evidencia

    G = gates.Dimensao
    avaliacoes = [
        gates.AvaliacaoDimensao(G.ESCOPO, Farol.VERDE, "3 de 3 incrementos aceitos (TA-02..04)"),
        prazo,
        custo,
        risco,
        gates.AvaliacaoDimensao(G.QUALIDADE, Farol.VERDE, "sem defeito crítico aberto"),
        gates.AvaliacaoDimensao(
            G.MUDANCAS, Farol.AMARELO, "M-05 e M-06 aguardando CCB há 3 semanas"
        ),
        gates.AvaliacaoDimensao(
            G.ASSEGURACAO, Farol.AMARELO, "revisão do PMO em 2026-09-08, DEC-21"
        ),
    ]
    resultado = gates.veredito(avaliacoes, lim)
    assert resultado.veredito is gates.Veredito.SEGURAR
    assert resultado.natureza.startswith("recomendação")  # o GP não tem alçada (Art. 2)
    assert "parcialmente calibrados (tolerancia_custo)" in resultado.declaracao_limiares


def test_veredito_sem_custo_ou_risco_vermelho_nao_segura_e_cobra_ressalvas():
    G = gates.Dimensao
    avaliacoes = [
        gates.AvaliacaoDimensao(G.CUSTO, Farol.VERDE, "IDC 1,02"),
        gates.AvaliacaoDimensao(G.ESCOPO, Farol.VERMELHO, "gap de 4 requisitos"),
        gates.AvaliacaoDimensao(G.ASSEGURACAO, Farol.VERDE, "PMO, DEC-30"),
    ]
    sem_plano = gates.veredito(avaliacoes, Limiares())
    assert sem_plano.veredito is gates.Veredito.COM_RESSALVAS
    assert sem_plano.pendencias  # 'com ressalvas' sem plano datado é pendência

    com_plano = gates.veredito(
        avaliacoes,
        Limiares(),
        ressalvas=[Lacuna("fechar os 4 gaps", "PO do produto", "2026-10-15")],
    )
    assert not com_plano.pendencias


# --- §4 "só mais essa tela" -------------------------------------------------------------


def test_s4_tela_de_exportacao_csv():
    pedido = custos.Pedido(
        "tela de exportação em CSV",
        estimativa=42_000,
        base_estimativa="análoga a duas telas do mesmo módulo, ±25% — equipe que executa",
        na_linha_de_base=False,
    )
    r21 = riscos.Risco("R-21", p=0.40, impacto=36_000, nota_p=3, nota_i=2)
    ctx = custos.ContextoCusto(
        medicao=MEDICAO_MES_4,
        serie_idc=SERIE_IDC,
        vp_restante_periodo=90_000,
        comprometido_periodo=85_000,
        limiares=LIMIARES_DO_EXEMPLO,
        riscos_novos=[r21],
    )
    c = custos.classificar_pedido(pedido, ctx)
    assert c.caixa is custos.Caixa.MUDANCA  # "não é contingência: não existe risco correspondente"
    assert c.farol is Farol.VERMELHO
    assert c.recomendacao is custos.Recomendacao.SEGURAR
    assert c.custo_total.valor == pytest.approx(56_400)
