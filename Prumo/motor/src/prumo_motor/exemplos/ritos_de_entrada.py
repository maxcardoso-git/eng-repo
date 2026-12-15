"""Cenários dos ritos de entrada, com as respostas gravadas de IA que os reproduzem.

- **Abertura — Agenda Online:** contrato assinado, início dos serviços no futuro, nenhum fato de
  execução. O rito é Abertura sem pergunta; o G0 sai "iniciar com ressalvas" (um risco alto sem
  resposta, sem revisor independente).
- **Assunção — Portal de Fornecedores:** módulo em produção e aditivo assinado. O rito é Assunção
  sem pergunta; o GA segura porque a planilha do realizado foi declarada e não localizada ("dizer
  que tem não é ter"), e o patrocinador decide assumir com ressalvas, fixando o marco.

Pessoas, empresas e números são fictícios. Serve aos testes e à demonstração
(`python -m prumo_motor.demo --rito abertura|assuncao`).
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from prumo_motor.grafos.entrada_esquemas import (
    Citado,
    Evidencias,
    FatoCitado,
    FonteDeclarada,
    FonteEntrada,
    LacunaProposta,
    LinhaAlcada,
    Mandato,
    MarcoProposto,
    PedidoEntrada,
    RiscoInicial,
    RiscosIniciais,
    ValorCitado,
)
from prumo_motor.grafos.esquemas import Leitura

GP = "Ana Souza"
PRAZO_LACUNAS = date(2026, 12, 4)

# =============================================================================================
# Abertura — Agenda Online

CONTRATO_AGENDA = FonteEntrada(
    nome="Contrato 045/2026",
    precedencia="Contrato",
    origem="Marta Nunes (diretora de atendimento)",
    data_documento=date(2026, 11, 10),
    conteudo="""\
# Contrato de prestação de serviços nº 045/2026

Contratante: Rede de Clínicas Horizonte. Contratada: Fábrica Sul Tecnologia.

Cláusula 1 — Objeto: desenvolvimento e implantação do aplicativo de agendamento online de \
consultas, integrado ao prontuário eletrônico atual.

Cláusula 2 — Início dos serviços: 01/02/2027. Prazo de execução: 10 meses.

Cláusula 3 — Valor global: R$ 1.200.000,00, preço fixo, pago por marco de entrega.

Cláusula 4 — Gestora do contrato pela contratante: Marta Nunes, diretora de atendimento.

Cláusula 5 — Alterações de escopo acima de R$ 60.000,00 dependem de aprovação do comitê \
executivo da contratante; abaixo desse valor, da gestora do contrato.

Cláusula 6 — A integração deve usar a interface atual do prontuário, sem troca de fornecedor do \
prontuário.
""",
)

EMAIL_AGENDA = FonteEntrada(
    nome="E-mail da diretora de atendimento",
    precedencia="E-mail",
    origem="Marta Nunes (diretora de atendimento)",
    data_documento=date(2026, 11, 12),
    conteudo="""\
De: Marta Nunes (diretora de atendimento)
Para: Ana Souza
Assunto: Agenda online — objetivo

Ana, o objetivo é reduzir as faltas em consultas de 22% para 15% até dezembro de 2027, com \
confirmação e remarcação pelo aplicativo. Hoje a recepção perde cerca de 30 horas por semana \
remarcando por telefone. Além de mim, precisam participar o Rui Alves (TI da rede) e a \
coordenação das recepções.
""",
)

ABERTURA = PedidoEntrada(
    projeto="agenda-online",
    nome_projeto="Agenda Online",
    gp=GP,
    pedido="Assinamos o contrato da agenda online com a Fábrica Sul. Os serviços começam em "
    "fevereiro. Precisamos abrir o projeto no escritório.",
    solicitante="Marta Nunes (diretora de atendimento)",
    fontes=[CONTRATO_AGENDA, EMAIL_AGENDA],
    prazo_lacunas=PRAZO_LACUNAS,
)

_C, _E = CONTRATO_AGENDA.nome, EMAIL_AGENDA.nome

LEITURA_ABERTURA = Leitura(
    titulo_curto="Abrir o projeto da agenda online",
    pedido="Abrir no escritório o projeto da agenda online contratado com a Fábrica Sul",
    necessidade="Ter o projeto constituído — mandato, alçada, teto e riscos — antes do início "
    "dos serviços",
    dor="Sem constituição, o contrato começa a correr sem quem decida mudança e sem teto "
    "controlado",
    para_quem="diretoria de atendimento",
    solucao_embutida=False,
    bloqueantes=[],
    premissas=["o Contrato 045/2026 recebido é a versão assinada"],
)

EVIDENCIAS_ABERTURA = Evidencias(
    inicio_data="2027-02-01",
    inicio_fonte=_C,
    inicio_trecho="Início dos serviços: 01/02/2027",
    declaracao_inicio="futuro",
    declaracao_trecho="Os serviços começam em fevereiro",
    fatos=[],
    observacao="Contrato assinado com início futuro; nenhum fato de execução nas fontes.",
)

MANDATO_ABERTURA = Mandato(
    objetivo=Citado(
        texto="Reduzir as faltas em consultas de 22% para 15% até dezembro de 2027",
        fonte=_E,
        trecho="reduzir as faltas em consultas de 22% para 15% até dezembro de 2027",
    ),
    patrocinador=Citado(
        texto="Marta Nunes, diretora de atendimento",
        fonte=_C,
        trecho="Gestora do contrato pela contratante: Marta Nunes, diretora de atendimento",
    ),
    cliente=Citado(
        texto="Rede de Clínicas Horizonte",
        fonte=_C,
        trecho="Contratante: Rede de Clínicas Horizonte",
    ),
    alcada=[
        LinhaAlcada(
            decisao="Alteração de escopo acima de R$ 60.000",
            quem="Comitê executivo da contratante",
            a_partir_de="R$ 60.000",
            fonte=_C,
            trecho="Alterações de escopo acima de R$ 60.000,00 dependem de aprovação do comitê "
            "executivo da contratante",
        ),
        LinhaAlcada(
            decisao="Alteração de escopo até R$ 60.000",
            quem="Marta Nunes (gestora do contrato)",
            a_partir_de="até R$ 60.000",
            fonte=_C,
            trecho="abaixo desse valor, da gestora do contrato",
        ),
    ],
    restricoes=[
        Citado(
            texto="Integrar pela interface atual do prontuário, sem trocar o fornecedor",
            fonte=_C,
            trecho="A integração deve usar a interface atual do prontuário, sem troca de "
            "fornecedor do prontuário",
        ),
        Citado(
            texto="Prazo de execução de 10 meses", fonte=_C, trecho="Prazo de execução: 10 meses"
        ),
    ],
    premissas=[],
    partes_interessadas=[
        Citado(texto="Rui Alves (TI da rede)", fonte=_E, trecho="o Rui Alves (TI da rede)"),
        Citado(texto="Coordenação das recepções", fonte=_E, trecho="a coordenação das recepções"),
    ],
    justificativa=Citado(
        texto="A recepção perde cerca de 30 horas por semana remarcando por telefone",
        fonte=_E,
        trecho="Hoje a recepção perde cerca de 30 horas por semana remarcando por telefone",
    ),
    teto=ValorCitado(
        valor=1_200_000,
        natureza="teto",
        fonte=_C,
        trecho="Valor global: R$ 1.200.000,00, preço fixo",
    ),
    marcos_contratuais=[
        Citado(
            texto="Início dos serviços em 01/02/2027",
            fonte=_C,
            trecho="Início dos serviços: 01/02/2027",
        )
    ],
    mandato_vigente=None,
    em_operacao=[],
    escopo_remanescente=[],
    custo_incorrido=None,
    situacao=None,
    lacunas=[],
)

RISCOS_ABERTURA = RiscosIniciais(
    riscos=[
        RiscoInicial(
            categoria="investir",
            causa="Interface atual do prontuário não foi avaliada",
            evento="a integração exige retrabalho ou adaptação do fornecedor do prontuário",
            efeito="atraso e custo adicional na entrega da agenda",
            nota_p=4,
            justificativa_p="o contrato obriga a usar a interface atual, sem avaliação prévia",
            nota_i=4,
            justificativa_i="retrabalho de integração consome parcela relevante do teto",
            resposta_sugerida="mitigar: prova de conceito da integração no primeiro mês",
            fonte=_C,
            trecho="A integração deve usar a interface atual do prontuário",
        ),
        RiscoInicial(
            categoria="investir",
            causa="Pacientes não adotam o aplicativo",
            evento="confirmação pelo aplicativo abaixo do esperado",
            efeito="a meta de faltas não é atingida",
            nota_p=3,
            justificativa_p="público com faixa etária ampla",
            nota_i=2,
            justificativa_i="custo de campanha de adesão",
            resposta_sugerida="mitigar: confirmação também por mensagem de texto",
        ),
        RiscoInicial(
            categoria="nao_investir",
            causa="A remarcação continua manual",
            evento="as faltas seguem em 22%",
            efeito="a recepção segue perdendo cerca de 30 horas por semana",
            nota_p=5,
            justificativa_p="é a situação de hoje",
            nota_i=2,
            justificativa_i="custo recorrente de horas da recepção",
            resposta_sugerida="aceitar, se o projeto não for iniciado",
            fonte=_E,
            trecho="Hoje a recepção perde cerca de 30 horas por semana remarcando por telefone",
        ),
    ],
    observacao="",
)

GRAVACOES_ABERTURA: dict[str, Any] = {
    "ler_pedido": LEITURA_ABERTURA,
    "levantar_evidencias": EVIDENCIAS_ABERTURA,
    "levantar_mandato": MANDATO_ABERTURA,
    "mapear_riscos": RISCOS_ABERTURA,
}

DECISAO_G0 = {
    "escolha": "prosseguir_com_ressalvas",
    "quem": "Marta Nunes",
    "papel": "patrocinadora, gestora do contrato",
}

# =============================================================================================
# Assunção — Portal de Fornecedores

CONTRATO_PORTAL = FonteEntrada(
    nome="Contrato 112/2025",
    precedencia="Contrato",
    origem="Jorge Prado (diretor de suprimentos)",
    data_documento=date(2025, 2, 20),
    conteudo="""\
# Contrato nº 112/2025

Contratante: Metalúrgica Vale Azul. Contratada: Integra Sistemas.

Cláusula 1 — Objeto: portal de fornecedores com módulos de cadastro, cotações e integração com \
o ERP.

Cláusula 2 — Início dos serviços: 03/03/2025.

Cláusula 3 — Valor global: R$ 2.400.000,00.

Cláusula 4 — Gestor do contrato pela contratante: Jorge Prado, diretor de suprimentos.

Cláusula 7 — Pleitos e eventos que afetem prazo devem ser notificados em até 30 dias do fato.
""",
)

ADITIVO_PORTAL = FonteEntrada(
    nome="Aditivo 1 ao contrato 112/2025",
    precedencia="Contrato",
    origem="Jorge Prado (diretor de suprimentos)",
    data_documento=date(2026, 7, 15),
    conteudo="""\
# Primeiro termo aditivo ao contrato nº 112/2025

Assinado em 15/07/2026.

Acresce R$ 300.000,00 ao contrato para a integração com o novo ERP. O valor global passa a \
R$ 2.700.000,00.

A vigência fica prorrogada até 30/06/2027.

Decisões de escopo acima de R$ 100.000,00 cabem ao comitê de suprimentos; até esse valor, ao \
gestor do contrato.
""",
)

RELATORIO_PORTAL = FonteEntrada(
    nome="Relatório de situação de outubro",
    precedencia="E-mail",
    origem="Lúcia Ramos (gerente do projeto até outubro)",
    data_documento=date(2026, 11, 5),
    conteudo="""\
De: Lúcia Ramos (gerente do projeto até outubro)
Para: Jorge Prado

O módulo de cadastro de fornecedores está em produção desde 10/09/2026, ainda sem termo de \
aceite formal.
Faltam o módulo de cotações e a integração com o novo ERP.
O time da Integra segue alocado, com 6 pessoas.
O realizado financeiro até outubro está na planilha do financeiro, que não segue anexa.
""",
)

PLANILHA_DECLARADA = FonteDeclarada(
    descricao="Planilha do financeiro com o realizado até outubro",
    declarado_por="Jorge Prado",
    caminho_esperado="99-fontes-externas/realizado-ate-outubro.xlsx",
    procurado_em="anexos do relatório de outubro e pasta do projeto",
    sustenta="custo incorrido até o marco e envelope remanescente",
)

ASSUNCAO = PedidoEntrada(
    projeto="portal-fornecedores",
    nome_projeto="Portal de Fornecedores",
    gp=GP,
    pedido="A Lúcia saiu da gestão do Portal de Fornecedores em outubro. Precisamos que o "
    "escritório assuma o projeto, que já está rodando.",
    solicitante="Jorge Prado (diretor de suprimentos)",
    fontes=[CONTRATO_PORTAL, ADITIVO_PORTAL, RELATORIO_PORTAL],
    fontes_declaradas=[PLANILHA_DECLARADA],
    marco_proposto=MarcoProposto(
        data=date(2026, 12, 1),
        evento="entrada do escritório na gestão, após a saída da gerente anterior",
        fonte=RELATORIO_PORTAL.nome,
    ),
    prazo_lacunas=PRAZO_LACUNAS,
)

_K, _A, _R = CONTRATO_PORTAL.nome, ADITIVO_PORTAL.nome, RELATORIO_PORTAL.nome

LEITURA_ASSUNCAO = Leitura(
    titulo_curto="Assumir o portal de fornecedores",
    pedido="O escritório assumir a gestão do Portal de Fornecedores, que já está em curso",
    necessidade="Saber com o quê o escritório assume: mandato vigente, alçada, envelope e o que "
    "não se sabe",
    dor="O projeto ficou sem gerente desde outubro, com entregas em andamento",
    para_quem="diretoria de suprimentos",
    solucao_embutida=False,
    bloqueantes=[],
    premissas=["o aditivo 1 é o último aditivo assinado"],
)

EVIDENCIAS_SO_CONTRATO = Evidencias(
    inicio_data="2025-03-03",
    inicio_fonte=_K,
    inicio_trecho="Início dos serviços: 03/03/2025",
    declaracao_inicio="nao_diz",
    fatos=[],
    observacao="O contrato começou em 2025; nenhuma fonte mostra execução.",
)

EVIDENCIAS_ASSUNCAO = Evidencias(
    inicio_data="2025-03-03",
    inicio_fonte=_K,
    inicio_trecho="Início dos serviços: 03/03/2025",
    declaracao_inicio="passado",
    declaracao_trecho="que já está rodando",
    fatos=[
        FatoCitado(
            tipo="entrega em produção",
            descricao="módulo de cadastro de fornecedores em produção",
            fonte=_R,
            trecho="O módulo de cadastro de fornecedores está em produção desde 10/09/2026",
        ),
        FatoCitado(
            tipo="aditivo assinado",
            descricao="aditivo 1, assinado em 15/07/2026",
            fonte=_A,
            trecho="Assinado em 15/07/2026",
        ),
    ],
    observacao="Entrega em produção e aditivo assinado: projeto em operação.",
)

MANDATO_ASSUNCAO = Mandato(
    objetivo=Citado(
        texto="Portal de fornecedores com cadastro, cotações e integração com o ERP",
        fonte=_K,
        trecho="Objeto: portal de fornecedores com módulos de cadastro, cotações e integração "
        "com o ERP",
    ),
    patrocinador=Citado(
        texto="Jorge Prado, diretor de suprimentos",
        fonte=_K,
        trecho="Gestor do contrato pela contratante: Jorge Prado, diretor de suprimentos",
    ),
    cliente=Citado(
        texto="Metalúrgica Vale Azul", fonte=_K, trecho="Contratante: Metalúrgica Vale Azul"
    ),
    alcada=[
        LinhaAlcada(
            decisao="Escopo acima de R$ 100.000",
            quem="Comitê de suprimentos",
            a_partir_de="R$ 100.000",
            fonte=_A,
            trecho="Decisões de escopo acima de R$ 100.000,00 cabem ao comitê de suprimentos",
        ),
        LinhaAlcada(
            decisao="Escopo até R$ 100.000",
            quem="Jorge Prado (gestor do contrato)",
            a_partir_de="até R$ 100.000",
            fonte=_A,
            trecho="até esse valor, ao gestor do contrato",
        ),
    ],
    restricoes=[
        Citado(
            texto="Vigência até 30/06/2027",
            fonte=_A,
            trecho="A vigência fica prorrogada até 30/06/2027",
        )
    ],
    premissas=[],
    partes_interessadas=[
        Citado(
            texto="Lúcia Ramos, gerente do projeto até outubro",
            fonte=_R,
            trecho="Lúcia Ramos (gerente do projeto até outubro)",
        )
    ],
    justificativa=None,
    teto=ValorCitado(
        valor=2_700_000,
        natureza="teto",
        fonte=_A,
        trecho="O valor global passa a R$ 2.700.000,00",
    ),
    marcos_contratuais=[
        Citado(
            texto="Notificação de pleitos e eventos de prazo em até 30 dias do fato",
            fonte=_K,
            trecho="Pleitos e eventos que afetem prazo devem ser notificados em até 30 dias do "
            "fato",
        ),
        Citado(
            texto="Vigência até 30/06/2027",
            fonte=_A,
            trecho="A vigência fica prorrogada até 30/06/2027",
        ),
    ],
    mandato_vigente=Citado(
        texto="Contrato 112/2025 com o aditivo 1 (valor global de R$ 2,7 milhões, vigência até "
        "30/06/2027)",
        fonte=_A,
        trecho="Primeiro termo aditivo ao contrato nº 112/2025",
    ),
    em_operacao=[
        Citado(
            texto="Módulo de cadastro de fornecedores em produção desde 10/09/2026, sem aceite "
            "formal",
            fonte=_R,
            trecho="O módulo de cadastro de fornecedores está em produção desde 10/09/2026, "
            "ainda sem termo de aceite formal",
        )
    ],
    escopo_remanescente=[
        Citado(
            texto="Módulo de cotações e integração com o novo ERP",
            fonte=_R,
            trecho="Faltam o módulo de cotações e a integração com o novo ERP",
        )
    ],
    custo_incorrido=None,
    situacao="execucao",
    lacunas=[
        LacunaProposta(
            descricao="Termo de aceite do módulo de cadastro de fornecedores",
            por_que_importa="Entrega em produção sem aceite formal não está aceita",
            consequencia="O escopo entregue pode ser contestado e o pagamento do marco fica "
            "travado",
            quem_tem="Jorge Prado",
        )
    ],
)

RISCOS_ASSUNCAO = RiscosIniciais(
    riscos=[
        RiscoInicial(
            categoria="heranca",
            causa="Módulo de cadastro em produção sem termo de aceite formal",
            evento="o aceite é contestado ou o pagamento do marco fica retido",
            efeito="retrabalho e disputa com a Integra",
            nota_p=3,
            justificativa_p="entrega em uso há dois meses sem aceite",
            nota_i=3,
            justificativa_i="o marco de pagamento do módulo",
            resposta_sugerida="mitigar: rodar o aceite formal (G2) do módulo em dezembro",
            fonte=_R,
            trecho="ainda sem termo de aceite formal",
        ),
        RiscoInicial(
            categoria="heranca",
            causa="Prazo contratual de 30 dias para notificar evento de prazo",
            evento="a troca de gerente atrasa a entrega e o evento não é notificado a tempo",
            efeito="perda do direito de pleito",
            nota_p=3,
            justificativa_p="a gerente saiu em outubro; a data do evento não está clara",
            nota_i=4,
            justificativa_i="o pleito de prazo é a principal defesa do contratante",
            resposta_sugerida="mitigar: levantar eventos desde outubro e notificar",
            fonte=_K,
            trecho="devem ser notificados em até 30 dias do fato",
        ),
        RiscoInicial(
            categoria="heranca",
            causa="Realizado financeiro sem fonte localizada",
            evento="consumo acima do previsto descoberto tarde",
            efeito="aditivo emergencial ou corte de escopo",
            nota_p=3,
            justificativa_p="sem a planilha, ninguém sabe o saldo",
            nota_i=3,
            justificativa_i="parte do envelope remanescente",
            resposta_sugerida="mitigar: obter a planilha do financeiro antes do marco",
            fonte=_R,
            trecho="O realizado financeiro até outubro está na planilha do financeiro",
        ),
    ],
    observacao="",
)

GRAVACOES_ASSUNCAO: dict[str, Any] = {
    "ler_pedido": LEITURA_ASSUNCAO,
    "levantar_evidencias": EVIDENCIAS_ASSUNCAO,
    "levantar_mandato": MANDATO_ASSUNCAO,
    "mapear_riscos": RISCOS_ASSUNCAO,
}

DECISAO_GA = {
    "escolha": "prosseguir_com_ressalvas",
    "quem": "Jorge Prado",
    "papel": "patrocinador, diretor de suprimentos",
    "data_marco": "2026-12-01",
    "risco_aceito": "Assumir sem o realizado até outubro: o envelope remanescente fica "
    "desconhecido até a planilha do financeiro chegar (pendência no inventário).",
}


def para_hoje(cenario: PedidoEntrada, hoje: date) -> PedidoEntrada:
    """O cenário com as datas que dependem do dia contadas a partir de `hoje`: o prazo das lacunas
    em duas semanas e o marco proposto em uma. Os cenários foram escritos com data fixa (os testes
    rodam em 2026-11-20); o demo e o teste de fumaça rodam no dia em que forem chamados."""
    marco = cenario.marco_proposto
    return cenario.model_copy(
        update={
            "prazo_lacunas": hoje + timedelta(days=14),
            "marco_proposto": marco and marco.model_copy(update={"data": hoje + timedelta(days=7)}),
        }
    )
