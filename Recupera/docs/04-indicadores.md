# 04 | Especificação dos indicadores

Fonte da verdade para nome, campos, fórmula e chaves de pesquisa. Códigos: `F{frente}-{nn}` para os principais e `F{frente}-{A|B|C}{n}` para os adicionais (segunda camada). Endpoint: `GET /api/f{frente}/indicadores/{codigo-sem-prefixo}` (ex.: `F1-01` → `/api/f1/indicadores/01`, `F3-C2` → `/api/f3/indicadores/c2`).

Estados: **pronto** (calculável com o layout), **preliminar** (calculável com parâmetro até a regra ou o campo chegar), **a confirmar** (leitura das colunas a validar com a Vivo). Os que dependem de campo pendente não estão aqui; estão em `06-aguardando-definicao.md`.

**Atualização (kit v2.0):** F1-A2 foi retirado; F2-B6 e F2-B7 foram acrescentados e estão especificados em
`09-comandos-claude-code-aura-toolbox.md`, sessão 5. Total: 40 indicadores. Ver `10-decisoes-posteriores-ao-kit.md`.

Resposta padrão da API: `{codigo, nome, estado, valor | series | linhas, campos, fonte, filtros, cargaEm}`.


## Frente 1 | Auditoria das comunicações

### Principais

#### F1-01 | Ordens sem contato registrado

- **Estado**: pronto
- **Forma**: percentual + contagem
- **Cálculo**: QTDE_CONTATO_CLIENTE igual a zero, ou nenhum evento de macroetapa Agendamento em RETORNOS_IOP. Percentual sobre o recorte, e sobre as não coletadas.
- **Campos de origem**: `QTDE_CONTATO_CLIENTE`, `RETORNOS_IOP`
- **Chaves de pesquisa**: cluster, regional, UF, cidade, safra, tipo de material, parceiro inicial, situação do cliente
- **Endpoint**: `GET /api/f1/indicadores/01`

#### F1-02 | Contatos antes da primeira visita

- **Estado**: pronto
- **Forma**: distribuição (0,1,2,3+) × coletado
- **Cálculo**: Eventos de Agendamento com data anterior a DATA_VIS1. Distribuição em 0, 1, 2 e 3 ou mais contatos, cruzada com COLETADO.
- **Campos de origem**: `COLETADO`, `DATA_VIS1`
- **Chaves de pesquisa**: cluster, regional, UF, cidade, safra, empresa agendadora (Aura, NI)
- **Endpoint**: `GET /api/f1/indicadores/02`

#### F1-03 | Taxa de agendamento por jornada

- **Estado**: pronto
- **Forma**: funil por jornada
- **Cálculo**: Eventos JORNADA AURA e Jornada Atento por STATUS: upload concluído, não agendado por contato não responsivo, não agendada. Conversão de upload em agendamento.
- **Campos de origem**: `AURA`, `JORNADA`, `STATUS`
- **Chaves de pesquisa**: jornada, cluster, regional, UF, cidade, safra, situação do cliente
- **Endpoint**: `GET /api/f1/indicadores/03`

#### F1-04 | Tempo até o primeiro contato

- **Estado**: pronto
- **Forma**: mediana e faixas de dias
- **Cálculo**: DATA_DESCONEXAO até a primeira DATA_INPUT de evento de Agendamento, após a correção do formato de data. Mediana e faixas.
- **Campos de origem**: `DATA_DESCONEXAO`, `DATA_INPUT`
- **Chaves de pesquisa**: cluster, regional, UF, cidade, origem da desconexão, safra
- **Endpoint**: `GET /api/f1/indicadores/04`

#### F1-05 | Visita agendada contra visita surpresa

- **Estado**: pronto
- **Forma**: tabela modalidade × coletado × agenda cumprida
- **Cálculo**: SITUACAO_AGENDAMENTO (AGENDADO, SURPRESA) e AGENDA_CUMPRIDA cruzados com COLETADO e STATUS_COLETA_VISn. Efetividade de cada modalidade.
- **Campos de origem**: `AGENDADO`, `AGENDA_CUMPRIDA`, `COLETADO`, `SITUACAO_AGENDAMENTO`, `SURPRESA`
- **Chaves de pesquisa**: parceiro da visita, cluster, regional, UF, cidade, tipo de material
- **Endpoint**: `GET /api/f1/indicadores/05`

#### F1-06 | Ordens agendáveis sem agendamento

- **Estado**: pronto
- **Forma**: contagem + lista de ordens
- **Cálculo**: ORDEM_AGENDAVEL igual a SIM e FLAG_AGENDADO_DEMANDA igual a NÃO, com DATA_AGENDADA_DEMANDA vazia. Volume e idade dessas ordens.
- **Campos de origem**: `DATA_AGENDADA_DEMANDA`, `FLAG_AGENDADO_DEMANDA`, `ORDEM_AGENDAVEL`
- **Chaves de pesquisa**: cluster, regional, UF, cidade, parceiro do último agendamento, safra
- **Endpoint**: `GET /api/f1/indicadores/06`

#### F1-07 | Retenção por canal alternativo

- **Estado**: pronto
- **Forma**: participação por canal
- **Cálculo**: STATUS_RETENCAO, TIPO_RETENCAO e CANAL_RETENCAO (loja, Correios, coleta) e RETIDO_CORREIOS_LOJA. Participação de cada canal na devolução.
- **Campos de origem**: `CANAL_RETENCAO`, `RETIDO_CORREIOS_LOJA`, `STATUS_RETENCAO`, `TIPO_RETENCAO`
- **Chaves de pesquisa**: cluster, regional, UF, cidade, tipo de material, situação do cliente
- **Endpoint**: `GET /api/f1/indicadores/07`

#### F1-08 | Primeira ruptura da jornada

- **Estado**: pronto
- **Forma**: classificação por ordem + distribuição
- **Cálculo**: Sequência dos eventos por ordem: sem contato, contato sem agendamento, agendado e não cumprido, visita sem sucesso. Classificação da primeira quebra.
- **Campos de origem**: ver cálculo
- **Chaves de pesquisa**: cluster, regional, UF, cidade, safra, parceiro, jornada
- **Endpoint**: `GET /api/f1/indicadores/08`

### Adicionais (segunda camada)

#### F1-A1 | Latência de integração

- **Estado**: pronto
- **Campos**: DT_CARGA, DATA_INPUT e DATA_EVENTO em RETORNOS_IOP e na aba de coletas
- **O que agrega**: Mede quanto tempo a Vivo leva para saber o que o parceiro ou a jornada registrou. A auditoria passa a separar o atraso da comunicação do atraso do registro.
- **Endpoint**: `GET /api/f1/indicadores/a1`

#### F1-A2 | Agendamento pelo cliente

- **Estado**: RETIRADO em 16/11 (a Vivo confirmou que o cliente não agenda por iniciativa própria). Não implementar.
- **Campos**: FLAG_AGENDADO_DEMANDA, DATA_AGENDADA_DEMANDA, PARCEIRO_ULT_AGENDAMENTO, DATA_ULT_AGENDAMENTO
- **O que agrega**: Inverte a auditoria: quando o cliente pede horário, o parceiro comparece? Hoje a frente só olha a Vivo falando com o cliente, não o cliente falando com a Vivo.
- **Endpoint**: `GET /api/f1/indicadores/a2`

#### F1-A3 | Comunicação ignorada pelo despacho

- **Estado**: pronto
- **Campos**: STATUS da jornada (Aura, Atento) cruzado com o evento de despacho seguinte
- **O que agrega**: Mostra se o motor usa o resultado da comunicação antes de despachar. Na ordem de exemplo, três despachos após contato não responsivo.
- **Endpoint**: `GET /api/f1/indicadores/a3`

#### F1-A4 | Qualidade do dado de comunicação

- **Estado**: pronto
- **Campos**: Eventos duplicados, datas invertidas, NULL como texto, status bruto contra STATUS_PADRAO
- **O que agrega**: Um painel que a área e a auditoria podem usar fora da POC. Mostra onde as três versões do mesmo status divergem e quanto do histórico é confiável.
- **Endpoint**: `GET /api/f1/indicadores/a4`

#### F1-A5 | Geolocalização da visita contra o endereço

- **Estado**: pronto
- **Campos**: LAT e LONG da aba de coletas, endereço da ordem, geocodificação externa
- **O que agrega**: Confirma se a visita registrada foi ao endereço certo. Depende de uma fonte externa de geocodificação, por isso fica como opcional.
- **Endpoint**: `GET /api/f1/indicadores/a5`


## Frente 2 | Clusterização do churn

### Principais

#### F2-01 | Efetividade de coleta por corte

- **Estado**: pronto
- **Forma**: percentual por corte vs média e meta
- **Cálculo**: COLETADO igual a SIM sobre o total de ordens do corte, contra a média da base e contra a meta de 90%.
- **Campos de origem**: `COLETADO`
- **Chaves de pesquisa**: cluster, regional, UF, cidade, safra, tipo de material, quantidade por tipo de equipamento, situação do cliente, parceiro inicial e final
- **Endpoint**: `GET /api/f2/indicadores/01`

#### F2-02 | Esforço por coleta

- **Estado**: pronto
- **Forma**: distribuição de visitas até a coleta
- **Cálculo**: QTDE_VISITA e QTDE_TOT_VISITA nas ordens coletadas. Distribuição de visitas até a coleta, por corte.
- **Campos de origem**: `QTDE_TOT_VISITA`, `QTDE_VISITA`
- **Chaves de pesquisa**: cluster, regional, UF, cidade, parceiro de coleta, tipo de material, situação do cliente
- **Endpoint**: `GET /api/f2/indicadores/02`

#### F2-03 | Sucesso por tentativa e por parceiro

- **Estado**: pronto
- **Forma**: taxa por tentativa × parceiro
- **Cálculo**: STATUS_COLETA_VIS1, VIS2, VIS3 e VIS_M3 cruzados com EMPRESA_VISn. Taxa de sucesso na primeira, segunda e terceira visita, por parceiro.
- **Campos de origem**: `STATUS_COLETA_VIS1`, `VIS2`, `VIS3`, `VIS_M3`
- **Chaves de pesquisa**: parceiro, cluster, regional, UF, cidade, situação do cliente, tipo de material
- **Endpoint**: `GET /api/f2/indicadores/03`

#### F2-04 | Motivos de insucesso

- **Estado**: pronto
- **Forma**: ranking de motivos
- **Cálculo**: STATUS_COLETA_VISn, MOTIVO_INSUCESSO e STATUS_ULTIMA_VISITA. Ranking dos motivos e concentração por corte.
- **Campos de origem**: `MOTIVO_INSUCESSO`, `STATUS_ULTIMA_VISITA`
- **Chaves de pesquisa**: cluster, regional, UF, cidade, parceiro, tipo de material, safra
- **Endpoint**: `GET /api/f2/indicadores/04`

#### F2-05 | Tempo até a primeira visita e efeito na coleta

- **Estado**: pronto
- **Forma**: efetividade por faixa de dias
- **Cálculo**: AGING_DESCONEXAO_DESPACHO, AGING_DESPACHO_VIS1 e AGING_DESPACHO_COLETA. Efetividade por faixa de tempo até a primeira visita.
- **Campos de origem**: `AGING_DESCONEXAO_DESPACHO`, `AGING_DESPACHO_COLETA`, `AGING_DESPACHO_VIS1`
- **Chaves de pesquisa**: cluster, regional, UF, cidade, parceiro, safra, origem da desconexão
- **Endpoint**: `GET /api/f2/indicadores/05`

#### F2-06 | SLA, prazo e cobertura

- **Estado**: pronto
- **Forma**: efetividade com/sem SLA e cobertura
- **Cálculo**: SLA_VISITA, PRAZO_CUMPRIDO e COBERTURA_PAP_DESPACHADO. Efetividade com e sem prazo cumprido, com e sem cobertura PAP.
- **Campos de origem**: `COBERTURA_PAP_DESPACHADO`, `PRAZO_CUMPRIDO`, `SLA_VISITA`
- **Chaves de pesquisa**: parceiro, cluster, regional, UF, cidade, tipo de material
- **Endpoint**: `GET /api/f2/indicadores/06`

#### F2-07 | Troca de parceiro e efeito

- **Estado**: pronto
- **Forma**: efetividade antes/depois da troca, por par
- **Cálculo**: PARCEIRO_INICIAL diferente de PARCEIRO_FINAL, STATUS_REALOCACAO e STATUS_ALOCACAO. Efetividade antes e depois da troca, por par de parceiros.
- **Campos de origem**: `PARCEIRO_FINAL`, `PARCEIRO_INICIAL`, `STATUS_ALOCACAO`, `STATUS_REALOCACAO`
- **Chaves de pesquisa**: parceiro de origem e de destino, cluster, regional, UF, cidade, safra
- **Endpoint**: `GET /api/f2/indicadores/07`

#### F2-08 | Perfis de ordem

- **Estado**: pronto
- **Forma**: agrupamento (k-means ou regras) + perfil como chave
- **Cálculo**: Agrupamento sobre os cortes acima: ausência recorrente, endereço incorreto, coleta rápida, retenção em loja. Tamanho, efetividade e distância da meta por perfil.
- **Campos de origem**: ver cálculo
- **Chaves de pesquisa**: todas as anteriores, com o perfil como nova chave
- **Endpoint**: `GET /api/f2/indicadores/08`

### Adicionais (segunda camada)

#### F2-B1 | Tipo de domicílio

- **Estado**: pronto
- **Campos**: COMPLEMENTO, BLOCO, ZONA
- **O que agrega**: Apartamento com portaria, casa e condomínio se comportam diferente na coleta. É um corte que já está na base e não entra em nenhum relatório hoje.
- **Endpoint**: `GET /api/f2/indicadores/b1`

#### F2-B2 | Agenda cumprida pelo parceiro

- **Estado**: pronto
- **Campos**: AGENDA_CUMPRIDA, SITUACAO_AGENDAMENTO, DATA_AGENDADA e DATA da visita na aba de coletas
- **O que agrega**: Separa o no-show do cliente do no-show do parceiro. Hoje os dois viram "cliente ausente" e o cluster culpa o cliente por uma falha que pode ser do parceiro.
- **Endpoint**: `GET /api/f2/indicadores/b2`

#### F2-B3 | Coleta parcial

- **Estado**: pronto
- **Campos**: QTDE_EQUIP, QTDE_HGU, QTDE_IPTV, QTDE_IPTV4, QTDE_WIFI6 contra COLETADO e QTD_EQUIPAMENTO
- **O que agrega**: Ordem com dois equipamentos e um devolvido hoje conta como sucesso ou como falha? O indicador mede o equipamento, não a ordem, e muda a efetividade por tipo.
- **Endpoint**: `GET /api/f2/indicadores/b3`

#### F2-B4 | Portabilidade como proxy de churn voluntário

- **Estado**: preliminar (proxy)
- **Campos**: portabilidade e motivoDevolucao no JSON de despacho
- **O que agrega**: Enquanto o tipo da desconexão não vem como campo, a portabilidade é o sinal mais direto de saída voluntária na base. Permite um primeiro corte voluntário contra involuntário.
- **Endpoint**: `GET /api/f2/indicadores/b4`

#### F2-B5 | Scorecard do parceiro em seis dimensões

- **Estado**: pronto
- **Campos**: SLA_VISITA, AGENDA_CUMPRIDA, STATUS_COLETA_VISn, AGING_COLETA_DEVOLUCAO_CD, erros de despacho no log, LAT e LONG zerados
- **O que agrega**: Troca o ranking por efetividade por um ranking com prazo, comparecimento, sucesso, tempo até o CD, erro e evidência. O cluster por fornecedor passa a dizer em que ele falha.
- **Endpoint**: `GET /api/f2/indicadores/b5`


## Frente 3 | Funeral das ordens e baixa

### Principais

#### F3-01 | Ordens sem coleta por idade

- **Estado**: pronto
- **Forma**: contagem por faixa de idade
- **Cálculo**: DATA_DESCONEXAO até a data de corte, ou até DT_ULT_OCORRENCIA. Faixas 0 a 6, 7 a 12, 13 a 24 e 25 ou mais meses, como fase derivada por data, até o status do SAP chegar.
- **Campos de origem**: `DATA_DESCONEXAO`, `DT_ULT_OCORRENCIA`
- **Chaves de pesquisa**: cluster, regional, UF, cidade, safra, tipo de material, parceiro final
- **Endpoint**: `GET /api/f3/indicadores/01`

#### F3-02 | Funeral sem tentativa

- **Estado**: pronto
- **Forma**: percentual sobre não coletadas
- **Cálculo**: QTDE_TOT_VISITA igual a zero e nenhum evento de Agendamento. Percentual sobre as ordens não coletadas, por faixa de idade.
- **Campos de origem**: `QTDE_TOT_VISITA`
- **Chaves de pesquisa**: cluster, regional, UF, cidade, safra, origem da desconexão
- **Endpoint**: `GET /api/f3/indicadores/02`

#### F3-03 | Esforço acumulado por ordem não coletada

- **Estado**: pronto
- **Forma**: distribuição de visitas, parceiros e contatos
- **Cálculo**: Visitas (QTDE_TOT_VISITA e eventos Coleta), parceiros distintos (EMPRESA_VISn e despachos), contatos (QTDE_CONTATO_CLIENTE). Distribuição por faixa de idade.
- **Campos de origem**: `QTDE_CONTATO_CLIENTE`, `QTDE_TOT_VISITA`
- **Chaves de pesquisa**: faixa de idade, cluster, regional, UF, cidade, parceiro
- **Endpoint**: `GET /api/f3/indicadores/03`

#### F3-04 | Curva de retorno marginal

- **Estado**: pronto
- **Forma**: curva: sucesso na visita n sobre quem chegou a n
- **Cálculo**: Sucesso na visita n sobre as ordens que chegaram à visita n: STATUS_COLETA_VIS1, VIS2, VIS3, VIS_M3 e eventos Coleta do log.
- **Campos de origem**: `STATUS_COLETA_VIS1`, `VIS2`, `VIS3`, `VIS_M3`
- **Chaves de pesquisa**: parceiro, tipo de material, cluster, regional, UF, cidade
- **Endpoint**: `GET /api/f3/indicadores/04`

#### F3-05 | Régua reversa preliminar

- **Estado**: preliminar
- **Forma**: lista nominal com parâmetros X e N
- **Cálculo**: Ordens em curso com idade acima de X meses e tentativas abaixo de N, com X e N parametrizados até a regra oficial chegar. Lista nominal por ordem.
- **Campos de origem**: ver cálculo
- **Chaves de pesquisa**: faixa de idade, cluster, regional, UF, cidade, parceiro
- **Endpoint**: `GET /api/f3/indicadores/05`

#### F3-06 | Tempo parado

- **Estado**: pronto
- **Forma**: contagem por dias sem ocorrência
- **Cálculo**: DT_ULT_OCORRENCIA, DATA_ULT_DESP e AGING_VIS3_ULT_VIS. Ordens sem ocorrência há mais de X dias, por parceiro responsável.
- **Campos de origem**: `AGING_VIS3_ULT_VIS`, `DATA_ULT_DESP`, `DT_ULT_OCORRENCIA`
- **Chaves de pesquisa**: parceiro, cluster, regional, UF, cidade, faixa de idade
- **Endpoint**: `GET /api/f3/indicadores/06`

#### F3-07 | Entrada e permanência no backlog

- **Estado**: pronto
- **Forma**: contagem e tempo no backlog
- **Cálculo**: Eventos com TIPO_ORDEM igual a BACKLOG e macroetapa REAGENDAMENTO. Tempo entre o último despacho regular e o primeiro evento de backlog, e tempo dentro dele.
- **Campos de origem**: `BACKLOG`, `REAGENDAMENTO`, `TIPO_ORDEM`
- **Chaves de pesquisa**: cluster, regional, UF, cidade, parceiro, safra
- **Endpoint**: `GET /api/f3/indicadores/07`

#### F3-08 | Checklist de esgotamento preliminar e duas listas

- **Estado**: preliminar
- **Forma**: checklist por ordem + duas listas
- **Cálculo**: Critérios computáveis por ordem: visitas, parceiros distintos, contato registrado, última ocorrência, evidência de LAT e LONG presente. Lista apto à baixa (preliminar) e lista de reentrada.
- **Campos de origem**: `LONG`
- **Chaves de pesquisa**: faixa de idade, cluster, regional, UF, cidade, parceiro, resultado do checklist
- **Endpoint**: `GET /api/f3/indicadores/08`

### Adicionais (segunda camada)

#### F3-C1 | Ordens travadas por erro de sistema

- **Estado**: pronto
- **Campos**: STATUS de despacho no log: "ordem já despachada", "erro interno no processamento", RETORNO_IOP_COMPLETO com results ERR
- **O que agrega**: Separa a ordem parada por falha de integração da ordem parada por cliente. É um funeral que não aparece em nenhuma régua, porque ninguém está olhando.
- **Endpoint**: `GET /api/f3/indicadores/c1`

#### F3-C2 | Tempo entre coleta e entrada no CD

- **Estado**: pronto
- **Campos**: DATA_COLETA, DATA_DEVOLUCAO_CD, AGING_COLETA_DEVOLUCAO_CD, coluna SAP da aba RESULTADO_QUERY
- **O que agrega**: Equipamento coletado que não deu entrada é ativo em risco fora de qualquer régua. Mede o vazamento entre o parceiro e o estoque, por parceiro.
- **Endpoint**: `GET /api/f3/indicadores/c2`

#### F3-C3 | Lead time antes da logística

- **Estado**: pronto
- **Campos**: DATA_DESCONEXAO, DATA_ENVIO_MOTOR, AGING_DESCONEXAO_ENVIO_MOTOR, ORIGEM_DESCONEXAO
- **O que agrega**: Mede o atraso do legado por origem de desconexão, antes de a ordem chegar ao motor. É o tempo que a logística perde sem ter começado.
- **Endpoint**: `GET /api/f3/indicadores/c3`

#### F3-C4 | Despacho fora de cobertura

- **Estado**: pronto
- **Campos**: COBERTURA_PAP_DESPACHADO, STATUS_ALOCACAO, STATUS_REALOCACAO, coluna MOTOR ALOCACAO
- **O que agrega**: Mostra quando o motor envia para um parceiro que não atende a região. É tentativa que conta como esforço sem chance de sucesso, e distorce o esgotamento.
- **Endpoint**: `GET /api/f3/indicadores/c4`

#### F3-C5 | Sequência de parceiros por ordem

- **Estado**: pronto
- **Campos**: Colunas de data por OPL em RESULTADO_QUERY (CSS, Eu Entrego, Correios, RL, Mottu e outros)
- **O que agrega**: Reconstrói em que ordem cada parceiro recebeu a ordem e quanto tempo segurou. Alimenta o checklist de esgotamento com a troca de parceiro já comprovada.
- **Endpoint**: `GET /api/f3/indicadores/c5`


## Regras transversais de cálculo

- **Ordens no recorte**: todas as ordens com `data_desconexao` dentro da safra filtrada. "Não coletadas" = `coletado = false`.
- **Idade**: meses entre `data_desconexao` e a data de corte da carga (`carga.concluida_em`), ou `dt_ult_ocorrencia` quando o indicador disser.
- **Faixa de idade**: 0 a 6, 7 a 12, 13 a 24, 25+ meses, fechada no limite superior (6 meses e 29 dias ainda é 0 a 6).
- **Contato**: evento de categoria JORNADA, ou `qtde_contato_cliente > 0`. Um ou outro conta.
- **Visita**: linha em `tentativa`. Sucesso = `resultado` normalizado em (COLETADO, MATERIAL COLETADO PELO TECNICO, EQUIPAMENTO ENTREGUE NA LOJA).
- **Curva de retorno marginal**: taxa na visita n = sucessos na visita n / ordens que chegaram à visita n (tiveram n visitas ou mais). Nunca sobre o total.
- **Parâmetros X e N** (F3-05, F3-08): tabela `parametro` com `chave`, `valor`, `escopo` (global ou por parceiro). Defaults: X = 5 meses, N = 3 visitas e 2 parceiros. Ajustáveis pela UI, registrados por usuário.
- **Perfil de ordem** (F2-08): primeira versão por regras (ver `docs/05-telas-e-navegacao.md`, seção perfis); k-means só depois de a base completa chegar. O perfil é gravado em `ordem.perfil` a cada carga e vira chave de pesquisa.
- **Nota do parceiro** (F2-B5): sucesso na 1ª visita e agenda cumprida pesam 25% cada; SLA, coleta até o CD, erro de despacho e evidência pesam 12,5% cada. Normalizar cada dimensão em 0 a 10 pelo min e max entre parceiros com 1.000 visitas ou mais.
