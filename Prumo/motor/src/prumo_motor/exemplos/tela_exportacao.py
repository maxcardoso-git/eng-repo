"""Exemplo de referência "só mais essa tela" (`comum/exemplos-preenchidos.md` §4) como cenário.

Monta a biblioteca do projeto do exemplo (ONT R$ 2.000.000, mês 4, IDC 0,861 sustentado) e traz o
pedido, a estimativa da equipe e as respostas gravadas de IA que reproduzem o exemplo. Serve aos
testes (com a IA gravada) e à demonstração (`python -m prumo_motor.demo`, com a IA real ou gravada).

Pessoas e áreas são fictícias.
"""

from __future__ import annotations

from typing import Any

from prumo_motor.biblioteca.modelo import (
    CategoriaMotivador,
    Classificacao,
    Estado,
    Motivador,
    Precedencia,
    Tema,
)
from prumo_motor.biblioteca.operacoes import PedidoPublicacao
from prumo_motor.biblioteca.servico import Biblioteca
from prumo_motor.grafos.esquemas import (
    Alternativa,
    Alternativas,
    Calibracao,
    ConsultaBase,
    ContextoPedido,
    Enquadramento,
    Estimativa,
    Leitura,
    MedicaoEntrada,
    Releitura,
    RiscoProposto,
    RiscosDoPedido,
)

SLUG = "portal-cliente"
GP = "Ana Souza"
PATROCINADOR = "Carlos Lima"
SOLICITANTE = "Paula Reis (coordenação de operações)"

PEDIDO = (
    "No refinamento de hoje a área de operações pediu uma tela de exportação em CSV dos "
    "atendimentos do mês, para a conferência que eles fazem no fechamento. Dá para encaixar "
    "nesta sprint? É só mais essa tela."
)

EAP = """\
# EAP — Portal do Cliente

| Código | Pacote de trabalho | Critério de aceite |
|---|---|---|
| 1.1 | Gestão do projeto | relatórios mensais entregues |
| 1.2 | Cadastro de clientes | RF-01 a RF-06 homologados |
| 1.3 | Atendimento | RF-07 a RF-12 homologados |
| 1.3.1 | Abertura e acompanhamento de chamados | RF-07, RF-08 |
| 1.3.2 | Relatório de atendimentos (tela de consulta com filtros) | RF-11 |
| 1.4 | Faturamento | RF-13 a RF-18 homologados |
| 1.5 | Integração com o ERP | contrato de interface assinado |
| 1.6 | Implantação e operação assistida | aceite do G4 |
"""

REGISTRO_RISCOS = """\
# Registro de riscos — Portal do Cliente

Limite de custo T = R$ 200.000 (10% do ONT, calibrado na ata do G1).

| ID | Causa → evento → efeito | P | I (R$) | EMV (R$) | Dono | Resposta |
|---|---|---|---|---|---|---|
| R-07 | Política de rate limit do gateway não definida → reprovação no teste de carga → reciclo \
da arquitetura de integração | 0,65 | 150.000 | 97.500 | Gerente da plataforma | mitigar |
| R-12 | Massa de dados de homologação incompleta → defeitos achados só em produção → retrabalho \
de faturamento | 0,40 | 76.000 | 30.400 | Arquitetura | mitigar |
| R-18 | Fornecedor do ERP muda o contrato de interface → integração refeita → atraso da onda 2 \
| 0,20 | 200.000 | 40.000 | Fornecedor Z | transferir |
"""

LINHA_DE_BASE = """\
# Linha de base de custos — Portal do Cliente

ONT = R$ 2.000.000, distribuído pela EAP 1.1 a 1.6. Contingência = Σ EMV do registro de riscos.
"""

STATUS_MES_4 = """\
# Status do período — mês 4

| Medida | Valor |
|---|---|
| VP acumulado | R$ 800.000 |
| VA acumulado | R$ 680.000 |
| CR acumulado | R$ 790.000 |
| ONT | R$ 2.000.000 |
| IDC por período (meses 2 a 4) | 0,88 · 0,87 · 0,861 |
| VP restante do período | R$ 90.000 |
| Já comprometido no período | R$ 85.000 |

Sem plano de recuperação aprovado.
"""


def _pedido(
    documento: str, tema: Tema, tipo: str, bases: tuple = (), **kw: Any
) -> PedidoPublicacao:
    campos: dict[str, Any] = dict(
        documento=documento,
        motivador=Motivador(CategoriaMotivador.GATE, "G1 aprovado em 2026-09-10"),
        autor=GP,
        conteudo=f"# {documento}\n",
        classificacao=Classificacao.CONFIDENCIAL_CLIENTE,
        bases=bases,
        tema=tema,
        tipo=tipo,
    )
    campos.update(kw)
    return PedidoPublicacao(**campos)


def montar_projeto(bib: Biblioteca, aprovar: bool = True) -> dict[str, str]:
    """Biblioteca do projeto do exemplo. Devolve as referências que o contexto do rito cita.

    `aprovar=False` deixa EAP, riscos e linha de base em Rascunho (o rito aponta como achado).
    """
    bib.criar_projeto(SLUG, "Portal do Cliente", GP)
    fon = bib.publicar(
        SLUG,
        _pedido(
            "Contrato de prestação de serviços",
            Tema.FONTES,
            "contrato",
            motivador=Motivador(CategoriaMotivador.EXIGENCIA_CONTRATUAL, "contrato assinado"),
            precedencia=Precedencia.CONTRATO,
            conteudo="# Contrato\n\nPreço fixo. Mudança de escopo só por aditivo formal.\n",
        ),
    ).ref
    ini = bib.publicar(
        SLUG,
        _pedido(
            "Termo de abertura",
            Tema.INICIACAO,
            "termo-abertura",
            (fon,),
            estado=Estado.APROVADO,
            aprovador=PATROCINADOR,
            conteudo="# Termo de abertura\n\nMudança de linha de base: decide o CCB.\n",
        ),
    ).ref
    pla = bib.publicar(SLUG, _pedido("EAP", Tema.PLANEJAMENTO, "eap", (ini,), conteudo=EAP)).ref
    ris = bib.publicar(
        SLUG,
        _pedido(
            "Registro de riscos",
            Tema.RISCOS,
            "registro-riscos",
            (pla,),
            conteudo=REGISTRO_RISCOS,
        ),
    ).ref
    cus = bib.publicar(
        SLUG,
        _pedido(
            "Linha de base de custos",
            Tema.CUSTOS,
            "linha-base-custos",
            (pla, ris),
            conteudo=LINHA_DE_BASE,
        ),
    ).ref
    ctl = bib.publicar(
        SLUG,
        _pedido(
            "Status do período — mês 4",
            Tema.CONTROLE,
            "status-mes-4",
            (cus,),
            motivador=Motivador(CategoriaMotivador.CADENCIA, "status mensal do mês 4"),
            conteudo=STATUS_MES_4,
        ),
    ).ref
    for ref in (pla, ris, cus) if aprovar else ():
        bib.aprovar(SLUG, ref.id, PATROCINADOR, GP)
    return {
        "eap": str(pla),
        "registro_riscos": str(ris),
        "linha_de_base": str(cus),
        "status": str(ctl),
    }


def contexto(refs: dict[str, str], calibrado: bool = True) -> ContextoPedido:
    return ContextoPedido(
        gp=GP,
        alcada="CCB do projeto (termo de abertura INI-001)",
        eap=refs["eap"],
        registro_riscos=refs["registro_riscos"],
        linha_de_base_custos=refs["linha_de_base"],
        fonte_medicao=refs["status"],
        medicao=MedicaoEntrada(vp=800_000, va=680_000, cr=790_000, ont=2_000_000),
        serie_idc=[0.88, 0.87, 680_000 / 790_000],
        vp_restante_periodo=90_000,
        comprometido_periodo=85_000,
        limiares=(
            Calibracao(fonte="ata de calibração do G1", valores={"tolerancia_custo": 0.10})
            if calibrado
            else None
        ),
    )


ESTIMATIVA = Estimativa(
    valor=42_000,
    base="análoga a duas telas do mesmo módulo, 120 h, ±25%",
    quem="Squad Atendimento (equipe que executa)",
)

# ---------------------------------------------------------------------------------------------
# Respostas gravadas — o que o exemplo do método diz que cada agente conclui

LEITURA = Leitura(
    titulo_curto="Tela de exportação em CSV",
    pedido="Tela de exportação em CSV dos atendimentos do mês, nesta sprint.",
    necessidade="Operações conferir os atendimentos do mês no fechamento sem montar a base à mão.",
    dor="A conferência do fechamento é manual e lenta para a área de operações.",
    para_quem="Coordenação de operações",
    solucao_embutida=False,
    solucao_proposta=None,
    bloqueantes=[],
    premissas=["A conferência usa os mesmos dados do relatório de atendimentos já previsto."],
)

LEITURA_COM_SOLUCAO = LEITURA.model_copy(
    update={"solucao_embutida": True, "solucao_proposta": "tela de exportação em CSV"}
)

ENQUADRAMENTO = Enquadramento(
    questao_central="A conferência de fechamento de operações depende de montar a base à mão.",
    para_quem="Coordenação de operações",
    evidencia="Relato do refinamento; não há medição do tempo gasto na conferência.",
    releituras=[
        Releitura(
            leitura="Operações precisa dos dados do mês num formato que a planilha leia, não de "
            "uma tela nova.",
            o_que_muda="Abre a extração pelo relatório de atendimentos existente, a custo ~zero.",
        )
    ],
    adotada="Operações precisa dos dados do mês num formato que a planilha leia.",
    porque="Resolve a conferência sem criar tela fora da linha de base.",
    descartada="Operações precisa de uma tela nova de exportação.",
)

CONSULTA_FORA_DA_BASE = ConsultaBase(
    consta_na_linha_de_base=False,
    justificativa="A EAP 1.x não tem pacote de exportação de dados e nenhum RF de origem; o "
    "registro não tem risco cujo evento seja esta demanda.",
)

RISCOS = RiscosDoPedido(
    riscos=[
        RiscoProposto(
            causa="regra de LGPD para exportação de dados de clientes ainda não definida",
            evento="retrabalho na exportação quando a regra for definida",
            efeito="custo adicional e atraso na entrega da tela",
            nota_p=3,
            justificativa_p="a regra está em discussão com o encarregado de dados, sem data",
            nota_i=2,
            justificativa_i="retrabalho limitado à camada de exportação",
            resposta_sugerida="definir a regra com o encarregado de dados antes de desenvolver",
        )
    ],
    observacao="",
)

ALTERNATIVAS = Alternativas(
    alternativas=[
        Alternativa(
            letra="A",
            titulo="Trocar por escopo equivalente (remover o item Could C-11, R$ 45 mil)",
            efeito_custo="Neutro",
            efeito_prazo="Neutro",
            observacao="Precisa de aceite do dono do C-11",
        ),
        Alternativa(
            letra="B",
            titulo="Adiar para a onda 2",
            efeito_custo="Zero agora",
            efeito_prazo="Nenhum",
            observacao="Registrar no log de mudanças como adiado, não como recusado",
        ),
        Alternativa(
            letra="C",
            titulo="Aprovar como aditivo de R$ 56.400 (custo + reserva do risco)",
            efeito_custo="ENT + R$ 56.400",
            efeito_prazo="+1 sprint",
            observacao="Contrato é preço fixo: exige aditivo formal, não encaixe",
        ),
        Alternativa(
            letra="D",
            titulo="Workaround operacional (extração via relatório existente)",
            efeito_custo="Zero",
            efeito_prazo="Zero",
            observacao="Resolve a maior parte da dor a custo ~zero; validar com operações",
        ),
    ],
    recomendada="D",
    continuidade="B",
    justificativa="resolve a necessidade real sem consumir orçamento em déficit",
)

GRAVACOES: dict[str, Any] = {
    "ler_pedido": LEITURA,
    "enquadrar": ENQUADRAMENTO,
    "consultar_base": CONSULTA_FORA_DA_BASE,
    "mapear_riscos": RISCOS,
    "alternativas": ALTERNATIVAS,
}
