# 02 | Dicionário de campos (layout recebido em 03/11/2026)

Fonte: duas planilhas de amostra enviadas pela Vivo. Descrições marcadas "a confirmar" aguardam o dicionário oficial. Nomes de coluna são mantidos como vieram, inclusive na importação (tabelas `raw_*`).

Legenda: **DP** = dado pessoal, nunca em log, teste, commit ou prompt. **CP** = chave de pesquisa (filtro) nas telas.

## A. Visão BI, uma linha por ordem (`DEV_LOGISTICA_REVERSA_BI`, 97 colunas)

Importar em `raw_bi`. Datas vêm como serial do Excel quando extraídas do xlsb; o conversor entrega ISO.

| # | Coluna | Tipo | Exemplo | Descrição |
|---|---|---|---|---|
| 1 | `ORDEM DESCONEXÃO` | text | 7220980041-NX | Identificador da ordem de reversa (formato NEXT, sufixo -NX). Chave primária na visão BI  |
| 2 | `DATA_DESCONEXAO` | date | 2026-01-30 | Data da desconexão do serviço. Início da contagem de idade da ordem  |
| 3 | `DATA_ENVIO_MOTOR` | date | 2026-01-30 | Data em que a ordem chegou ao motor de alocação. Mede o legado antes da logística  |
| 4 | `DATA_ENVIO` | date | 2026-01-30 | Data de envio (a confirmar: para o parceiro ou para a Toolbox)  |
| 5 | `DATA_COLETA` | date | 2026-02-27 | Data da coleta do equipamento, quando houve  |
| 6 | `DATA_DESPACHO` | date | 2026-01-30 | Data do primeiro despacho a um parceiro  |
| 7 | `DATA_DEVOLUCAO_CD` | date | 2026-03-09 | Data de entrada do equipamento no centro de distribuição  |
| 8 | `ANOMES_DEVOLUCAO` | text | 202603.0 | Ano e mês da devolução ao CD (AAAAMM)  |
| 9 | `ANOMES_COLETA` | text | 202602.0 | Ano e mês da coleta (AAAAMM)  |
| 10 | `CLUSTER` | text | (CE) FORTALEZA | Cluster geográfico, ex.: (BA) SALVADOR. Chave de pesquisa principal **CP** |
| 11 | `SITUACAO_CLIENTE` | text | ADIMPLENTE | ADIMPLENTE ou INADIMPLENTE. Proxy de desconexão involuntária **CP** |
| 12 | `ORIGEM_DESCONEXAO` | text | NEXT | Sistema de origem (NEXT na amostra). Outras origens têm legado maior  |
| 13 | `TIPO_VISITA` | text | NULL | A confirmar no dicionário da Vivo  |
| 14 | `STATUS_RETENCAO` | text | NÃO RETIDO | RETIDO ou NÃO RETIDO: equipamento devolvido por canal alternativo  |
| 15 | `DATA_RETENCAO_AGENDAMENTO` | date | NULL | A confirmar  |
| 16 | `TIPO_RETENCAO` | text | NI | RETIDO - LOJA, RETIDO - CORREIOS E LOJAS, RETIDO - COLETA, NI  |
| 17 | `CANAL_RETENCAO` | text | PAP | Canal da retenção: loja, Correios, coleta, PAP  |
| 18 | `STATUS_COLETA` | text | NÃO COLETADO | COLETADO ou NÃO COLETADO  |
| 19 | `STATUS_VISITA` | text | Dados do endereço insufici… | Status bruto da visita  |
| 20 | `STATUS_ULTIMA_VISITA` | text | Dados do endereço insufici… | Status da última visita (motivo de insucesso ou coletado)  |
| 21 | `PARCEIRO_INICIAL` | text | CSS | Primeiro parceiro despachado **CP** |
| 22 | `PARCEIRO_FINAL` | text | CORREIOS PAP | Último parceiro despachado. Diferente do inicial indica troca **CP** |
| 23 | `PARCEIRO_COLETA` | text | LOJAS | Parceiro que coletou  |
| 24 | `TMA` | int | 118.0 | Sem definição. Perguntar à Vivo  |
| 25 | `RETIDO_CORREIOS_LOJA` | text | LOJA | Flag de retenção em Correios ou loja  |
| 26 | `TIPO_MATERIAL` | text | PREMIUM | PREMIUM, WIFI 6 etc. Tipo do equipamento principal **CP** |
| 27 | `STATUS_ATEMPORAL` | text | RETIDO | Status consolidado sem janela de tempo. Terceira versão do mesmo status  |
| 28 | `STATUS_COLETA_PADRAO` | text | Dados do endereço insufici… | Status de coleta normalizado  |
| 29 | `DT_ULT_OCORRENCIA` | date | 2026-05-18 | Data da última ocorrência de qualquer tipo. Base do indicador "tempo parado"  |
| 30 | `SITUACAO_AGENDAMENTO` | text | SURPRESA | AGENDADO ou SURPRESA (visita sem agendamento)  |
| 31 | `STATUS_VISITA_PADRAO` | text | Dados do endereço insufici… | Status de visita normalizado  |
| 32 | `DT_ULT_OCORRENCIA_VIS` | date | 2026-05-18 | Data da última ocorrência de visita  |
| 33 | `COLETADO` | text | NÃO | SIM ou NÃO. Base da efetividade  |
| 34 | `EMPRESA_AGENDADORA` | text | NI | AURA, NI ou outra: quem fez o agendamento **CP** |
| 35 | `QTD_MATERIAL` | int | 1.0 | Quantidade de material na ordem  |
| 36 | `TELEFONE_CELULAR` | text | 85996455XXX | Telefone mascarado na amostra. Dado pessoal **DP** |
| 37 | `RUA` | text | RUA SENADOR ALENCAR | Endereço. Dado pessoal **DP** |
| 38 | `NUMERO` | text | XXXX | Número, mascarado na amostra. Dado pessoal **DP** |
| 39 | `COMPLEMENTO` | text | AP 206 AND 2 | Complemento. Traz AP, BL, CS: proxy de tipo de domicílio **DP** |
| 40 | `BAIRRO` | text | CENTRO | Bairro **DP** |
| 41 | `BLOCO` | text | BLOCO 2 | Bloco do condomínio quando houver  |
| 42 | `CIDADE` | text | FORTALEZA | Cidade **CP** |
| 43 | `UF` | text | CE | UF **CP** |
| 44 | `CEP` | text | 60030051.0 | CEP **DP** |
| 45 | `REGIONAL` | text | NORDESTE | Regional comercial (NORDESTE, SÃO PAULO, MINAS GERAIS...) **CP** |
| 46 | `ZONA` | text | NULL | Zona (periférica, central...). Vazia na amostra  |
| 47 | `VISITADO` | text | SIM | SIM ou NÃO  |
| 48 | `DATA_VISITA` | date | 2026-05-18 | Data da última visita  |
| 49 | `AGENDA_CUMPRIDA` | text | NÃO | SIM ou NÃO: o parceiro compareceu na data agendada  |
| 50 | `DATA_ULT_DESP` | date | 2026-05-05 | Data do último despacho  |
| 51 | `SITUACAO_AGENDAMENTO_ULT_DESP` | text | SURPRESA | Situação do agendamento no último despacho  |
| 52 | `DATA_VIS1` | date | 2026-01-31 | Data da 1ª visita  |
| 53 | `EMPRESA_VIS1` | text | CSS | Parceiro da 1ª visita  |
| 54 | `STATUS_COLETA_VIS1` | text | Material coletado pelo téc… | Resultado da 1ª visita  |
| 55 | `DATA_VIS2` | date | 2026-02-25 | Data da 2ª visita  |
| 56 | `EMPRESA_VIS2` | text | CORREIOS PAP | Parceiro da 2ª visita  |
| 57 | `STATUS_COLETA_VIS2` | text | Cliente Ausente | Resultado da 2ª visita  |
| 58 | `DATA_VIS3` | date | 2026-03-13 | Data da 3ª visita  |
| 59 | `EMPRESA_VIS3` | text | EU ENTREGO | Parceiro da 3ª visita  |
| 60 | `STATUS_COLETA_VIS3` | text | Dados do endereço insufici… | Resultado da 3ª visita  |
| 61 | `DATA_VIS_M3` | date | 2026-05-18 | Data da última visita acima da 3ª  |
| 62 | `EMPRESA_VIS_M3` | text | CORREIOS PAP | Parceiro da última visita acima da 3ª  |
| 63 | `STATUS_COLETA_VIS_M3` | text | Dados do endereço insufici… | Resultado da última visita acima da 3ª  |
| 64 | `AGING_DESCONEXAO_ENVIO_MOTOR` | int | 0.0 | Dias entre desconexão e envio ao motor  |
| 65 | `AGING_ENVIO_MOTOR_DESPACHO` | int | 0.0 | Dias entre motor e despacho  |
| 66 | `AGING_DESPACHO_VIS1` | int | 1.0 | Dias entre despacho e 1ª visita  |
| 67 | `AGING_VIS1_VIS2` | int | 25.0 | Dias entre 1ª e 2ª visita  |
| 68 | `AGING_VIS2_VIS3` | int | 16.0 | Dias entre 2ª e 3ª visita  |
| 69 | `AGING_VIS3_ULT_VIS` | int | 66.0 | Dias entre 3ª e última visita  |
| 70 | `AGING_DESPACHO_COLETA` | int | 28.0 | Dias entre despacho e coleta  |
| 71 | `AGING_DATA_VIS1_COLETA` | int | 23.0 | Dias entre 1ª visita e coleta  |
| 72 | `AGING_COLETA_DEVOLUCAO_CD` | int | 10.0 | Dias entre coleta e entrada no CD  |
| 73 | `AGING_DESCONEXAO_DESPACHO` | int | 0.0 | Dias entre desconexão e despacho  |
| 74 | `AGING_DESPACHO_VIS2` | int | 26.0 | Dias entre despacho e 2ª visita  |
| 75 | `AGING_DESPACHO_VIS3` | int | 42.0 | Dias entre despacho e 3ª visita  |
| 76 | `DETALHE_RETIDO` | text | NI | Detalhe da retenção  |
| 77 | `QTDE_CONTATO_CLIENTE` | int | 1.0 | Quantidade de contatos feitos com o cliente  |
| 78 | `STATUS_ALOCACAO` | text | ALOCADO | ALOCADO, ALOCAÇÃO CANCELADA, RETIDO  |
| 79 | `STATUS_REALOCACAO` | text | REALOCADA | REALOCADA ou NÃO REALOCADA: houve troca de parceiro  |
| 80 | `DATA_AGENDADA_DEMANDA` | date | NULL | Data agendada sob demanda (a confirmar: pedido do cliente)  |
| 81 | `TIPO_LOGIN` | text | Outros | A confirmar  |
| 82 | `COBERTURA_PAP_DESPACHADO` | text | COM VISITA FORA DO PRAZO | Se o despacho PAP tinha cobertura na região  |
| 83 | `QTDE_VISITA` | int | MAIS DE 5 | Quantidade de visitas. Texto "MAIS DE 5" acima de 5  |
| 84 | `QTDE_TOT_VISITA` | int | 10.0 | Quantidade total de visitas, numérica  |
| 85 | `ORDEM_AGENDAVEL` | text | NI | Se a ordem é elegível a agendamento  |
| 86 | `QTDE_WIFI6` | int | 0.0 | Equipamentos WiFi 6 na ordem  |
| 87 | `QTDE_IPTV` | int | 0.0 | Decodificadores IPTV  |
| 88 | `QTDE_IPTV4` | int | 0.0 | Decodificadores IPTV 4  |
| 89 | `QTDE_HGU` | int | 1.0 | HGU na ordem  |
| 90 | `QTDE_NI` | int | 0.0 | Não identificados  |
| 91 | `QTDE_EQUIP` | int | 1.0 | Total de equipamentos  |
| 92 | `PRAZO_CUMPRIDO` | text | SIM | SIM, NÃO ou NÃO VISITADA  |
| 93 | `SLA_VISITA` | text | VISITA DENTRO DO PRAZO | VISITA DENTRO DO PRAZO, FORA DO PRAZO, NÃO VISITADA  |
| 94 | `SAFRA` | text | Safra | Safra. Veio com o texto "Safra" na amostra: valor a confirmar **CP** |
| 95 | `PARCEIRO_ULT_AGENDAMENTO` | text | NULL | Parceiro do último agendamento  |
| 96 | `DATA_ULT_AGENDAMENTO` | date | 2026-02-24 | Data do último agendamento  |
| 97 | `FLAG_AGENDADO_DEMANDA` | text | NÃO | Se houve agendamento sob demanda (a confirmar: pedido do cliente)  |

## B. Base complementar, histórico de uma ordem (3 abas)

### `RESULTADO_QUERY` → `raw_ordem_opl`
Cabeçalho da ordem. 42 colunas: as 21 primeiras repetem a BI (com NOME_CLIENTE, DP); as demais são uma coluna de data por parceiro (OPL): data em que a ordem foi despachada para ele, ou NULL. Útil para reconstruir a sequência de parceiros.

| Coluna | Exemplo | Descrição |
|---|---|---|
| `ORDEM` | 8-A8B331D1F7A-1 | Id da ordem (formato 8-XXXXXXXXXXX-1, diferente da BI). Chave a reconciliar |
| `DATA_DESCONEXAO` | 2026-06-23 00:00:00 | Data da desconexão do serviço. Início da contagem de idade da ordem |
| `CLUSTER` | (BA) SALVADOR | Cluster geográfico, ex.: (BA) SALVADOR. Chave de pesquisa principal |
| `STATUS_ULTIMA_VISITA` | Cliente Ausente | Status da última visita (motivo de insucesso ou coletado) |
| `ULTIMO_OPL` | CORREIOS PAP | A confirmar no dicionário da Vivo |
| `TIPO_MATERIAL` | WIFI 6 | PREMIUM, WIFI 6 etc. Tipo do equipamento principal |
| `VISITADO` | SIM | SIM ou NÃO |
| `QTDE_VISITA` | 1 | Quantidade de visitas. Texto "MAIS DE 5" acima de 5 |
| `QTDE_TOT_VISITA` | 1 | Quantidade total de visitas, numérica |
| `NOME_CLIENTE` | EVELYN MEDRADO NUNES MARQU… | A confirmar no dicionário da Vivo **DP** |
| `RUA` | LINGUA DE VACA | Endereço. Dado pessoal **DP** |
| `NUMERO` | XX | Número, mascarado na amostra. Dado pessoal **DP** |
| `COMPLEMENTO` | CS  CASA A  | Complemento. Traz AP, BL, CS: proxy de tipo de domicílio **DP** |
| `BAIRRO` | GARCIA | Bairro **DP** |
| `CIDADE` | SALVADOR | Cidade |
| `CEP` | 40100300 | CEP **DP** |
| `UF` | BA | UF |
| `TELEFONE_CELULAR` | 557198737XXXX | Telefone mascarado na amostra. Dado pessoal **DP** |
| `MOTIVO_INSUCESSO` | INSUCESSO NÃO FINALIZADOR | A confirmar no dicionário da Vivo |
| `COLETADO` | NÃO | SIM ou NÃO. Base da efetividade |
| `STATUS_RETENCAO` | NÃO RETIDO | RETIDO ou NÃO RETIDO: equipamento devolvido por canal alternativo |
| `STATUS_DEVOLUCAO` | NÃO | A confirmar no dicionário da Vivo |
| `LOJA` | NULL | A confirmar no dicionário da Vivo |
| `LOCALTEC` | NULL | A confirmar no dicionário da Vivo |
| `REINTEGRA` | NULL | A confirmar no dicionário da Vivo |
| `CSS` | NULL | A confirmar no dicionário da Vivo |
| `TOTAL EXPRESS` | NULL | A confirmar no dicionário da Vivo |
| `VIVO` | NULL | A confirmar no dicionário da Vivo |
| `EU ENTREGO` | 2026-06-24 00:00:00 | A confirmar no dicionário da Vivo |
| `VIVO_LOJAS` | NULL | A confirmar no dicionário da Vivo |
| `ANTEC` | NULL | A confirmar no dicionário da Vivo |
| `CORREIOS` | NULL | A confirmar no dicionário da Vivo |
| `MOTTU` | NULL | A confirmar no dicionário da Vivo |
| `T&C` | NULL | A confirmar no dicionário da Vivo |
| `CORREIOS ETICKET` | NULL | A confirmar no dicionário da Vivo |
| `RL` | 2026-10-10 00:00:00 | A confirmar no dicionário da Vivo |
| `EALE` | NULL | A confirmar no dicionário da Vivo |
| `SAP` | NULL | A confirmar no dicionário da Vivo |
| `TECNICOS` | NULL | A confirmar no dicionário da Vivo |
| `CORREIOS PAP` | 2026-08-19 00:00:00 | A confirmar no dicionário da Vivo |
| `TIME TRANSPORTES` | NULL | A confirmar no dicionário da Vivo |
| `MOTOR ALOCACAO` | NULL | A confirmar no dicionário da Vivo |

### `TABELA "RETORNOS_IOP` → `raw_evento`
Log de eventos da ordem, uma linha por evento. É o grão certo para a POC e deve vir para todas as ordens do recorte.

| Coluna | Exemplo | Descrição |
|---|---|---|
| `ID` | 79303233 | Identificador do evento |
| `MACROETAPA` | AGENDAMENTO | AGENDAMENTO, Coleta, Alocacao/Despacho, REAGENDAMENTO. Grafia inconsistente, normalizar |
| `TIPO_ORDEM` | ENTRANTE | ENTRANTE, ENTRANTES, BACKLOG, Coleta. Normalizar; BACKLOG marca a fase de backlog |
| `ORDEM` | 8-A8B331D1F7A-1 | Id da ordem (formato 8-XXXXXXXXXXX-1, diferente da BI). Chave a reconciliar |
| `DATA_EVENTO` | 2026-02-07 00:00:00 | Data do evento. Na amostra, dia e mês invertidos nas jornadas Aura e Atento |
| `EVENTO` | JORNADA AURA | JORNADA AURA, Jornada Atento, Visita Realizada, Despacho para NN - PARCEIRO, ATUALIZAÇÃO DE AGENDA |
| `STATUS` | NÃO AGENDADO - CONTATO NÃO… | Status do evento: UPLOAD NO AURA CONCLUÍDO, NÃO AGENDADO - CONTATO NÃO RESPONSIVO, cliente ausente, DESPACHO ACEITO..., erros de despacho |
| `AGENTE` | IOP | IOP |
| `ORIGEM` | LogOrdens | LogOrdens ou Toutbox |
| `ANOMES` | 2026-07-01 00:00:00 | Ano e mês de referência |
| `DATA_INPUT` | 2026-07-01 17:15:22.000 | Data e hora de registro na Vivo. Mais confiável que DATA_EVENTO |
| `DATA_CADASTRO` | 2026-07-02 00:00:00 | Data de cadastro do registro |
| `RETORNO_IOP_COMPLETO` | {'results': 'OK', 'error':… | JSON completo do despacho. Contém modelo, número de série, tipoProduto, portabilidade, adimplente, motivoDevolucao, prazoDiasUteis, telefones e e-mail (DP). Extrair campos para colunas |
| `TIPO_DESPACHO` | Automático | Automático ou manual |
| `DATA_CADASTRO_COMPUTED_DATE` | 2026-07-02 00:00:00 | Derivada |
| `DATA_CADASTRO_DATE` | 2026-02-07 00:00:00 | Derivada |

### `TESTE_IOP_Coletas_Toutbox` → `raw_coleta`
Eventos de coleta vindos da Toolbox e dos parceiros, com geolocalização.

| Coluna | Exemplo | Descrição |
|---|---|---|
| `DATA_IMPUT` | 2026-06-30 00:00:00 | Data de carga |
| `ORDEM` | 8-A8B331D1F7A-1 | Id da ordem (formato 8-XXXXXXXXXXX-1, diferente da BI). Chave a reconciliar |
| `CODIGO_RASTREIO` | 8-A8B331D1F7A-1152722 | Rastreio no parceiro |
| `EMPRESA` | Eu Entrego - Coletas | Parceiro (ex.: Eu Entrego - Coletas, Rapido Parana - Reversa, Correios) |
| `TRANSPORTADORA_ID` | 98 | Id do parceiro (98, 81, 3) |
| `STATUS_ID` | 1 | Id do status |
| `STATUS` | Inserido no banco de dados | Status do evento: UPLOAD NO AURA CONCLUÍDO, NÃO AGENDADO - CONTATO NÃO RESPONSIVO, cliente ausente, DESPACHO ACEITO..., erros de despacho |
| `SUB_STATUS` | Destinatário Ausente | Sub-status (Destinatário Ausente) |
| `DATA_AGENDADA` | 2026-10-31T00:00:00 | Data agendada da visita |
| `TIPO_AGENDAMENTO` | Visita | Visita etc. |
| `EVENTO` | Em rota de coleta | JORNADA AURA, Jornada Atento, Visita Realizada, Despacho para NN - PARCEIRO, ATUALIZAÇÃO DE AGENDA |
| `DATA` | 2026-06-30 09:50:20.0000000 | Data e hora do evento no parceiro |
| `LAT` | -129933302 | Latitude como inteiro sem ponto decimal (dividir por 1e7). Zero para alguns parceiros |
| `LONG` | -385117106 | Longitude, idem |
| `MOTIVO` | NULL | Motivo |
| `QTD_EQUIPAMENTO` | 0 | Quantidade coletada no evento |
| `DT_CARGA` | 2026-06-30 10:50:12.453 | Data e hora em que a Vivo carregou o evento. Base da latência de integração |
| `DT_MANUAL_INSERT` | NULL | Inserção manual |

## C. Campos extraídos do JSON de despacho (`RETORNO_IOP_COMPLETO`)

Na importação, extrair para a tabela `evento_despacho`: `numeroDeSerie`, `tipoProduto`, `descricao` (modelo),
`transportadora.id`, `transportadora.nome`, `prazoDiasUteis`, `motivoDevolucao`, `portabilidade`, `adimplente`,
`segmentoCliente`, `codigoCentroDistribuicao`, `results` (OK ou ERR) e `error`. Nunca extrair telefone, e-mail, nome ou endereço.

## D. Problemas de qualidade vistos na amostra (tratar na ingestão, com teste)

1. Dia e mês invertidos em `DATA_EVENTO` das jornadas Aura e Atento (`DATA_EVENTO` 07/01 com `DATA_INPUT` 01/07). Regra: quando `DATA_EVENTO` for anterior a `DATA_DESCONEXAO` e a inversão de dia e mês resolver, inverter e marcar `data_corrigida = true`.
2. Eventos duplicados: mesmo `ORDEM`, `EVENTO`, `STATUS` e `DATA_INPUT` ao segundo. Deduplicar mantendo o menor `ID` e registrar a contagem.
3. Dois formatos de id de ordem (`7220980041-NX` e `8-A8B331D1F7A-1`) sem chave comum conhecida. Até a Vivo responder (pergunta 15), manter `ordem_id_bi` e `ordem_id_evento` e uma tabela de mapeamento vazia.
4. `QTDE_VISITA` mistura número e texto "MAIS DE 5". Usar `QTDE_TOT_VISITA` como numérico; guardar o original.
5. `SAFRA` veio com o texto "Safra". Derivar `safra_mes` de `DATA_DESCONEXAO` até a definição.
6. "NULL" como texto em todas as abas. Converter para nulo na carga.
7. `LAT` e `LONG` inteiros sem ponto decimal; zero quando o parceiro não informa. Dividir por 1e7; zero vira nulo e `evidencia_geo = false`.
8. `MACROETAPA` e `TIPO_ORDEM` com grafia inconsistente (AGENDAMENTO/Agendamento, ENTRANTE/ENTRANTES). Normalizar para maiúsculas sem acento.
9. `AGING_DESCONEXAO_ENVIO_MOTOR` igual a zero em todas as ordens NEXT da amostra. Não assumir que vale para outras origens.
