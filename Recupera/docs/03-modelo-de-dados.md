# 03 | Modelo de dados

Duas camadas no Postgres: `raw_*` (como veio da Vivo, uma tabela por arquivo ou aba, texto puro) e o modelo
(`ordem`, `evento`, `tentativa`, `parceiro`, `evento_despacho`, mais as tabelas que hoje ficam vazias). As agregações dos
indicadores são views materializadas (`agg_*`), atualizadas ao fim de cada importação.

## Por que não usar a visão BI como está

A BI tem uma linha por ordem com o histórico achatado em colunas (visita 1, 2, 3 e a última das demais). Tudo o que
acontece mais de três vezes se perde, e cada novo status vira coluna nova. O log de eventos (`RETORNOS_IOP`) tem o grão
certo, uma linha por evento, e é dele que os indicadores de sequência saem. A BI continua sendo importada e vira
conferência: a POC deve conseguir reconstruir os campos dela a partir dos eventos.

## Entidades

```
ordem (1) ──< evento (n)
ordem (1) ──< tentativa (n)          -- visitas, derivadas de evento e da BI
ordem (1) ──< evento_despacho (n)    -- campos extraídos do JSON de despacho
parceiro (1) ──< tentativa (n)
ordem (1) ──< ordem_opl (n)          -- data por OPL, da aba RESULTADO_QUERY
cliente (1) ──< ordem (n)            -- VAZIA: aguardando identificador (pergunta 5)
equipamento (1) ──< ordem (n)        -- parcial: serial e modelo só do JSON (pergunta 8)
ativo_contabil (serial, fase)        -- VAZIA: aguardando SAP (pergunta 10)
regra_status (status, fase)          -- VAZIA: aguardando regras do motor
comunicacao (mensagem)               -- VAZIA: aguardando registro por mensagem (perguntas 1 a 3)
custo_parceiro (parceiro, modalidade)-- VAZIA: aguardando custo (pergunta 7)
```

### `ordem`
| Coluna | Tipo | Origem |
|---|---|---|
| id | bigserial | |
| ordem_id_bi | text, único | `ORDEM DESCONEXÃO` |
| ordem_id_evento | text, índice | `RETORNOS_IOP.ORDEM`, via `ordem_mapeamento` quando a chave vier |
| data_desconexao | date | `DATA_DESCONEXAO` |
| data_envio_motor, data_despacho, data_coleta, data_devolucao_cd | date | BI |
| safra_mes | date (dia 1) | derivada de `DATA_DESCONEXAO` até `SAFRA` ser definida |
| cluster, regional, uf, cidade | text | BI. **CP** |
| situacao_cliente | text | `SITUACAO_CLIENTE`. **CP** |
| origem_desconexao | text | `ORIGEM_DESCONEXAO` |
| tipo_material | text | `TIPO_MATERIAL`. **CP** |
| qtde_hgu, qtde_iptv, qtde_iptv4, qtde_wifi6, qtde_ni, qtde_equip | int | BI |
| tipo_domicilio | text | derivado de `COMPLEMENTO` e `BLOCO`: APARTAMENTO, CASA, INDEFINIDO |
| coletado | boolean | `COLETADO` |
| status_retencao, tipo_retencao, canal_retencao | text | BI |
| parceiro_inicial_id, parceiro_final_id, parceiro_coleta_id | fk parceiro | BI |
| situacao_agendamento, agenda_cumprida, ordem_agendavel, flag_agendado_demanda, data_agendada_demanda | text/bool/date | BI (agendamento por demanda: leitura a confirmar) |
| qtde_contato_cliente | int | `QTDE_CONTATO_CLIENTE` |
| qtde_tot_visita | int | `QTDE_TOT_VISITA` |
| qtde_visita_original | text | `QTDE_VISITA` como veio |
| status_ultima_visita, motivo_insucesso | text | BI |
| sla_visita, prazo_cumprido, cobertura_pap_despachado | text | BI |
| status_alocacao, status_realocacao | text | BI |
| dt_ult_ocorrencia, dt_ult_ocorrencia_vis, data_ult_desp | date | BI |
| aging_* (12 colunas) | int | BI, nomes iguais em minúsculas |
| fase_derivada | text | calculada: REGULAR (0 a 6 meses), BACKLOG (7 a 12), BLOQUEIO (13 a 24), BAIXA (25+), pela data de corte. Substituída por `ativo_contabil.fase` quando vier |
| fase_sap, data_baixa_sap, motivo_baixa_sap | text/date | **VAZIAS**, pergunta 10 |
| tipo_desconexao | text | **VAZIA**, pergunta 6. Proxy: `evento_despacho.portabilidade` |
| cliente_id | fk cliente | **VAZIA**, pergunta 5 |
| carga_id | fk carga | |

Endereço, telefone, nome e e-mail ficam em `ordem_contato` (DP), tabela separada, sem acesso pela API de indicadores.

### `evento`
| Coluna | Tipo | Origem |
|---|---|---|
| id | bigint (ID da Vivo) | `ID` |
| ordem_id | fk ordem (por `ordem_id_evento`) | `ORDEM` |
| macroetapa | text normalizado | `MACROETAPA` |
| tipo_ordem | text normalizado | `TIPO_ORDEM` (BACKLOG marca a fase) |
| data_evento | timestamp | `DATA_EVENTO` |
| data_evento_corrigida | boolean | regra de inversão dia/mês |
| data_input | timestamp | `DATA_INPUT` |
| evento, status | text | `EVENTO`, `STATUS` |
| origem | text | `ORIGEM` |
| categoria | text | derivada: JORNADA, DESPACHO, VISITA, REAGENDAMENTO, OUTRO |
| erro_sistema | boolean | derivada: status contém "NAO PODE SER REALIZADO", "ERRO INTERNO", ou JSON `results = ERR` |
| duplicado_de | fk evento, nulo | deduplicação |

### `tentativa` (uma por visita)
Derivada da BI (`DATA_VISn`, `EMPRESA_VISn`, `STATUS_COLETA_VISn`) e, quando o log vier completo, dos eventos de
categoria VISITA e da aba de coletas. Colunas: `ordem_id`, `numero` (1..n), `data`, `parceiro_id`, `resultado`
(texto normalizado), `sucesso` (bool), `agendada` (bool, de `SITUACAO_AGENDAMENTO`), `lat`, `long`, `evidencia_geo`
(bool), `data_agendada`, `fonte` (BI ou LOG).

### `evento_despacho`
Campos extraídos do JSON (ver dicionário, seção C). `evento_id`, `parceiro_id`, `numero_serie`, `modelo`, `tipo_produto`,
`prazo_dias_uteis`, `motivo_devolucao`, `portabilidade`, `adimplente`, `resultado` (OK/ERR), `erro`.

### `parceiro`
`id` (id do OPL quando houver), `nome`, `nome_normalizado` (CSS, CORREIOS PAP, EU ENTREGO, RL, TOTAL EXPRESS, MOTTU,
LOJAS, VIVO, TECNICOS...), `tipo` (REGULAR, ESPECIALIZADO, LOJA, CORREIOS), `custo_visita` (**VAZIA**, pergunta 7).

### `carga`
Uma linha por importação: `id`, `arquivo`, `tipo` (BI, EVENTO, COLETA, OPL), `linhas_lidas`, `linhas_rejeitadas`,
`duplicados`, `datas_corrigidas`, `iniciada_em`, `concluida_em`. É a "última carga" que as telas mostram.

## Views materializadas (`agg_*`)

Uma por indicador ou por família. Granularidade mínima: todas as chaves de pesquisa (safra_mes, cluster, regional, uf,
cidade, tipo_material, parceiro, situacao_cliente, mais a chave própria da frente). As telas somam a partir daí. Exemplo:

```sql
create materialized view agg_f1_01_sem_contato as
select safra_mes, cluster, regional, uf, cidade, tipo_material, situacao_cliente, parceiro_inicial_id,
       count(*)                                                          as ordens,
       count(*) filter (where qtde_contato_cliente = 0 and not exists
            (select 1 from evento e where e.ordem_id = o.id and e.categoria = 'JORNADA')) as sem_contato,
       count(*) filter (where not coletado)                              as nao_coletadas
from ordem o
group by 1,2,3,4,5,6,7,8;
```

`AgregacaoService.refresh()` roda `refresh materialized view concurrently` em todas, na ordem de dependência, ao fim de
cada carga. Índice único em cada view (exigido pelo `concurrently`).

## Filtros (contrato entre API e UI)

Todos os endpoints de indicador aceitam os mesmos query params, todos opcionais e repetíveis:
`safra` (AAAA ou AAAA-MM, ou `2025` para o ano), `cluster`, `regional`, `uf`, `cidade`, `tipoMaterial`, `parceiro`,
`situacaoCliente`, mais os próprios da frente: `jornada` (F1), `perfil` (F2), `faixaIdade` (F3: `0-6`, `7-12`, `13-24`,
`25+`). A classe `FiltroParams` converte e valida; a UI mantém os mesmos nomes na URL.
