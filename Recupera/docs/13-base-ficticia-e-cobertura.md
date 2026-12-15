# 13 | Base fictícia e mapa de cobertura dos dados (11/12/2026)

Este documento descreve a base fictícia que acompanha o kit e, ponto a ponto, quais campos da base recebida da Vivo
sustentam cada análise e o que não está na base. Leia junto com o doc 12 (especificação tela a tela).

## 1. Para que serve

- Desenvolver e demonstrar a ferramenta inteira sem dado real da Vivo no repositório.
- Mostrar à Vivo a ferramenta funcionando. Em tempo de POC, a Vivo apaga a base fictícia pela própria ferramenta e
  sobe a base dela (doc 12, tela T2).
- Deixar claro o que a aplicação consegue responder com os campos que a Vivo já entrega. Se, com a base real, uma
  análise vier vazia ou diferente, a investigação começa pelos campos de origem listados na seção 5.

## 2. Regra de ouro: nenhum campo novo

A base fictícia tem exatamente as colunas, os nomes e a ordem dos arquivos recebidos da Vivo. Só os valores são
gerados. Tudo o que a aplicação calcula (perfil, potencial, tipo de domicílio, primeiro contato, comparações) fica nas
tabelas da aplicação, com a regra à vista. Nunca vira coluna nos arquivos da Vivo.

| Arquivo | Layout de origem | Colunas | Linhas (semente 11) |
|---|---|---|---|
| `scripts/base_ficticia/base_por_ordem.csv` | Visão por ordem recebida em 03/11 (doc 02, seção A) | 97 | 12.000 |
| `scripts/base_ficticia/eventos.csv` | Log `RETORNOS_IOP` (doc 02, seção B) | 16 | cerca de 54 mil |
| `scripts/base_ficticia/aura.csv` | Mailing Aura recebido em 17/11 (doc 08, seção 2) | 45 | cerca de 16 mil |
| `scripts/base_ficticia/cerca.csv` | Relatório Cerca Eletrônica recebido em 17/11 (doc 08, seção 1) | 21 | cerca de 22 mil |

CSV com ponto e vírgula, UTF-8, "NULL" como texto onde a Vivo manda "NULL". Para gerar de novo:
`python scripts/gerar_base_ficticia.py --ordens 12000 --seed 11 --ref 2026-11-30`. A mesma semente gera os mesmos
arquivos. Desconexões de 01/07/2024 até a data de corte (`--ref`), para existirem ordens de 25 meses ou mais.

## 3. Onde a base fictícia difere da base real (de propósito ou por falta de informação)

Quem desenvolve precisa saber disso para não tomar a base fictícia como verdade sobre a Vivo.

| Tema | Na base fictícia | Na base real recebida |
|---|---|---|
| Log de eventos | Vem para todas as ordens | Veio para uma ordem só. A análise dos pontos 13 e 15 depende do log completo |
| Identificador da ordem | O mesmo formato (`7220000000-NX`) nos quatro arquivos | O log de eventos veio com outro formato (`8-A8B331D1F7A-1`), sem chave comum conhecida (pergunta 15 do doc 06) |
| `DATA_RETENCAO_AGENDAMENTO` | Preenchida com a data em que o cliente escolheu loja ou Correios | Veio NULL na amostra e o significado está "a confirmar". É uma hipótese de leitura, usada no ponto 5 |
| `CANAL_RETENCAO` | PAP, LOJA ou CORREIOS, mesmo quando a ordem não foi devolvida | O dicionário lista "loja, Correios, coleta, PAP"; a grafia exata dos valores precisa ser conferida na base completa |
| Tipo do parceiro (regular ou especializado) | RL e TOTAL EXPRESS atuam como especializados, do 7º ao 12º mês | A base não informa o tipo do parceiro. A classificação é fictícia e vira de-para editável na aplicação |
| Id do parceiro na Toolbox | 72 (CSS Solutions), 80 (Reintegra) e 98 (Eu Entrego) são os vistos nos arquivos da Vivo; 901 a 904 são fictícios | O de-para completo entre o nome na base por ordem e a transportadora na Toolbox está pendente |
| Texto de coleta com sucesso | "Material coletado pelo técnico" | O dicionário traz o valor truncado ("Material coletado pelo téc..."). Conferir o texto na base real e ajustar o de-para |
| Última ocorrência da cerca | Usa os mesmos textos de resultado da visita | O catálogo completo da Toolbox está pendente (pergunta T3). Tratar por de-para, nunca por `if` |
| `TMA`, `TIPO_VISITA`, `ZONA`, `DATA_AGENDADA_DEMANDA` | NULL | Sem definição no dicionário. Não usar em análise |
| `SAFRA` | Texto "Safra", como veio | A aplicação deriva a safra de `DATA_DESCONEXAO` |
| `ORIGEM_DESCONEXAO` | Sempre NEXT | É o sistema de origem, não o canal. A base não diz se a desconexão veio de URA, App, call center ou loja |
| `STATUS_ATEMPORAL`, `COBERTURA_PAP_DESPACHADO` | Valores plausíveis derivados dos demais campos | Só um valor de exemplo conhecido de cada. Não usar em análise até o dicionário oficial |
| Pessoas, telefones, e-mails, endereços | Inventados, em claro e com formato reconhecível: "CLIENTE FICTICIO 00001", celular com DDD do cluster, e-mail no domínio `exemplo.invalid` | Dado pessoal. Nunca em repositório, teste, log ou prompt |

## 4. Padrões plantados (são fictícios)

Os resultados abaixo foram colocados no gerador para as análises terem o que mostrar. Não são achados sobre a
operação da Vivo e não podem ser apresentados como tal. Toda tela que mostrar a base fictícia leva a etiqueta
"Base fictícia".

| Ponto | Padrão plantado |
|---|---|
| 1 e 4 | Ordem agendada e ordem com contato antes da primeira visita coletam mais na primeira visita |
| 2 | 15% dos telefones são inválidos na Aura; 40% das ordens têm e-mail |
| 3 | Primeira abordagem com 10 dias ou mais reduz a resposta do cliente e a coleta na primeira visita |
| 5 | Cerca de 55% das escolhas de loja devolvem em até 10 dias; depois disso, 70% recebem novo disparo da Aura e 30% ficam sem disparo registrado |
| 6 | Depois de duas ausências seguidas, a chance de coleta por visita cai quase pela metade; quem troca para loja ou Correios depois do insucesso devolve mais, sobretudo em apartamento |
| 7 | Apartamento coleta menos no porta a porta e escolhe loja com mais frequência |
| 8 | Realocar o parceiro na segunda tentativa rende mais do que realocar depois |
| 9 | MOTTU no cluster (RJ) RIO DE JANEIRO tem mais insucesso seguido de coleta, mais visitas fora do raio e mais registros sem coordenadas |
| 10 | Adimplência, agendamento, tipo de domicílio e número da tentativa mudam a chance de coleta |
| 11 | Cerca de 37% das ordens fecham dentro do mês da desconexão, mais entre adimplentes |
| 12 | Parte das ordens para de ser tentada cedo, com menos visitas que ordens parecidas |
| 13 | Cerca de 4% das ordens têm erro de despacho; mais de um quarto delas fica sem redespacho |
| 14 | O parceiro especializado coleta mais quando a ordem chegou a ele com poucas tentativas no regular |
| 15 | 8% das ordens sem coleta com 20 meses ou mais têm "Cliente já devolveu" na Aura |

## 5. Mapa de cobertura: o que a base recebida sustenta em cada ponto

"Campos usados" traz os nomes das colunas como vêm da Vivo. "Não está na base recebida" não quer dizer que a Vivo não
tenha o dado: quer dizer que não veio nos arquivos de 03/11 e 17/11. Só depois de perguntar dá para afirmar que não
existe na origem.

| Ponto | Campos usados | O que a aplicação entrega com eles | Não está na base recebida |
|---|---|---|---|
| 1 Despachado fora do caminho esperado | `SITUACAO_AGENDAMENTO`, `DATA_VIS1`, `COLETADO`; Aura `Data de envio`; eventos `JORNADA AURA` | Coleta por tipo de jornada percorrida; lista das ordens visitadas sem jornada antes | A jornada prevista para cada perfil (definição da Vivo) |
| 2 E-mail nunca usado | Aura `telefone válido`, `email`, `status`; `QTDE_CONTATO_CLIENTE` | Qualidade do contato e conversão das jornadas por perfil; lista de ordens com telefone inválido e e-mail disponível | Envios de e-mail; custo por canal; regra de contingência |
| 3 Nasceu sem agendamento | `DATA_DESCONEXAO`, `SITUACAO_CLIENTE`, `SITUACAO_AGENDAMENTO`; Aura `Data de envio` | Dias até a primeira abordagem e coleta por faixa de dias | O canal da desconexão (URA, App, call center, loja); prazo e tentativas da régua |
| 4 Visita antes do contato | `DATA_VIS1`, `STATUS_COLETA_VIS1`, `QTDE_TOT_VISITA`, `SITUACAO_AGENDAMENTO`; Aura `Data de envio` | Coleta na primeira visita e visitas por coleta, com e sem contato antes | A hora da visita só existe na cerca, para os parceiros que registram |
| 5 Prometeu loja e não devolveu | `CANAL_RETENCAO`, `DATA_RETENCAO_AGENDAMENTO`, `DATA_COLETA`, `STATUS_RETENCAO`; Aura `Data de envio` | Devolução em loja por dia, com o marco de 10 dias; ordens sem novo disparo depois do prazo | A data da escolha da loja (hipótese: `DATA_RETENCAO_AGENDAMENTO`, a confirmar) |
| 6 Ausência recorrente | `STATUS_COLETA_VIS1` a `VIS3`, `STATUS_COLETA_VIS_M3`, `CANAL_RETENCAO`, `COLETADO` | Coleta por tentativa depois de cada ausência; coleta de quem trocou de modalidade | O resultado de cada visita acima da terceira (a base traz só a última). Com o log completo, a sequência inteira |
| 7 Loja em prédio com portaria | `COMPLEMENTO`, `BLOCO`, `CANAL_RETENCAO`, `PARCEIRO_COLETA`, `RETIDO_CORREIOS_LOJA` | Coleta por modalidade e tipo de domicílio (derivado do complemento) | Lista de lojas e distância até o cliente; se o prédio tem portaria |
| 8 Troca de parceiro mais cedo | `EMPRESA_VIS1` a `VIS3`, `EMPRESA_VIS_M3`, `STATUS_REALOCACAO`, `CLUSTER`, `COLETADO` | Coleta e visitas até a coleta pela tentativa em que o parceiro mudou, por cluster | Custo da visita; regra vigente de realocação; tipo do parceiro |
| 9 Parceiro fora do padrão | Cerca `Status`, `Foi Insucesso`, `Transportadora`, `Data Ocorrência`, `Distância (metros)`; `DATA_COLETA` | Scorecard por parceiro e mês: insucesso seguido de coleta, fora do raio, sem coordenadas | De-para completo entre parceiro e transportadora; foto da visita |
| 10 Esforço proporcional | `SITUACAO_CLIENTE`, `SITUACAO_AGENDAMENTO`, `COMPLEMENTO`, `CLUSTER`, resultados das visitas, `QTDE_CONTATO_CLIENTE`, `QTDE_TOT_VISITA`; Aura `status` | Perfis de ordem, potencial por perfil e por tentativa, abordagem com mais coleta por contato e por visita | Custo em reais; CPF, plano e tempo de contrato do cliente |
| 11 Vai virar backlog no fechamento | `DATA_DESCONEXAO`, `DATA_COLETA`, mais as variáveis do ponto 10 | O que distingue as ordens que fecham no mês; lista das abertas do mês pelo potencial | Mais de uma safra completa na amostra recebida |
| 12 Régua reversa | `QTDE_TOT_VISITA`, `DATA_DESCONEXAO`, `COLETADO`, perfil do ponto 10 | Tentativas por ordem contra ordens parecidas; coleta por tentativa | Regras de tentativas por fluxo |
| 13 Travada por erro de sistema | Eventos `EVENTO`, `STATUS`, `DATA_INPUT`, `RETORNO_IOP_COMPLETO` (`results`, `error`) | Ordens com erro de despacho sem redespacho; tempo até a retomada | O log de eventos de todas as ordens; responsáveis pela tratativa |
| 14 Backlog caro sem esgotar o regular | Datas e parceiros das visitas, `DATA_DESCONEXAO`, `COLETADO` | Tentativas no regular antes da transição e coleta depois dela | O tipo do parceiro; critério de elegibilidade; custo do especializado |
| 15 Checklist de esgotamento | `DATA_DESCONEXAO`, `COLETADO`, visitas, contatos; Aura `status`; eventos | Histórico por ordem de 25 meses ou mais e divergências ("Cliente já devolveu" sem coleta) | Critérios de baixa com a Contabilidade; status do ativo no SAP; log de eventos de todas as ordens |

## 6. Como usar com a base real

1. A Vivo, ou quem opera a POC, entra em "Dados" (tela T2), apaga toda a base e sobe os quatro arquivos dela.
2. A ferramenta mostra o relatório de qualidade de cada carga.
3. A tela "Cobertura dos dados" (T16) mostra, para cada ponto, se os campos necessários vieram preenchidos.
4. Onde a análise não fechar, o primeiro passo é comparar o campo de origem com a linha correspondente da seção 5.
