> **Atenção (11/12/2026):** este documento é anterior ao retorno da Vivo. Os gatilhos viraram os pontos 1 a 15 do
> `12-especificacao-tela-a-tela.md`, que prevalece. Use este arquivo só como histórico.

# 11 | Gatilhos, disparo simulado, score e agentes

A Vivo pediu em 30/11 que a POC vá além do indicador: "vi isso aqui, cliquei, gero um gatilho". Este documento
especifica essa camada. Referência visual: `docs/Da analise a acao - gatilhos, agentes e pilotos - v2.21.pdf`
(tabelas das frentes nas páginas 7 a 9 do PDF; anexo "clique a clique" nas páginas 20 a 35).

Os gatilhos são propostas em validação com a Vivo (perguntas enviadas em 04/12, sem resposta em 10/12). Implementar
todos como **preliminares**, com parâmetros editáveis. Nenhum texto de interface deve afirmar que a regra é da Vivo.

## 1. O que é um gatilho

Seis elementos, sempre os mesmos:

1. **Condição**: uma regra sobre a base carregada, com campos de origem citados e parâmetros editáveis.
2. **Lista**: as ordens que acendem a condição, respeitando os filtros da URL, exportável em CSV.
3. **Ação recomendada**: texto fixo por gatilho (coluna "Recomenda" abaixo).
4. **Agente**: explica por que a ordem acendeu e prepara relato, lote ou rascunho.
5. **Disparo simulado**: botão "Disparar (simulado)". Grava lote, responsável, data e ordens. Não envia nada.
6. **Medida**: comparação na carga seguinte, entre grupo de ação e grupo de controle quando houver piloto.

A POC não escreve em sistema da Vivo (CLAUDE.md, regra 2). O disparo real é integração de depois da POC.

## 2. Modelo de dados (próxima migração livre)

- `gatilho`: `codigo text primary key` (G1.1 ...), `frente int`, `nome text`, `recomendacao text`, `destino text`,
  `executor text`, `modo text` (MANUAL ou AUTOMATICA), `estado text` (PRELIMINAR ou AGUARDANDO), `depende_de text`.
  Carregada na migração com as quinze linhas da seção 4.
- Parâmetros novos em `parametro` (seção 5), todos com valor inicial técnico e rotulados "preliminar" na tela.
- Reaproveitar `acao_lote` e `acao_lote_ordem` para o disparo simulado. Acrescentar em `acao_lote`:
  `gatilho_codigo text references gatilho(codigo)`, `simulado boolean not null default true`.
  Acrescentar em `acao_lote_ordem`: `grupo text` (ACAO ou CONTROLE, nulo quando não é piloto).
- Uma consulta por gatilho (view ou SQL no repositório), devolvendo `ordem_id` e `motivo text` (por que acendeu).

## 3. API e telas

- `GET /api/gatilhos?frente=1` → lista com `codigo, nome, estado, qtd` no recorte dos filtros.
- `GET /api/gatilhos/{codigo}` → `{codigo, nome, estado, qtd, linhas, recomendacao, destino, executor, modo, campos,
  fonte, parametros, filtros, cargaEm}`. Mesma convenção dos indicadores: cita campos e fonte.
- `GET /api/gatilhos/{codigo}/csv` → a lista.
- `POST /api/gatilhos/{codigo}/disparo-simulado` → corpo com filtros, ordens selecionadas e, opcionalmente,
  `piloto: true` (divide a seleção em ACAO e CONTROLE, metade cada, por sorteio com semente gravada). Grava `acao_lote`.
- `GET /api/acoes?gatilho=G1.5` → histórico de lotes, para a medida.
- Telas: no painel de cada frente, um bloco "Gatilhos" com os cinco da frente (nome, quantidade, botão "Ver lista").
  A lista usa `TabelaLista`, com a coluna "Por que acendeu", o texto da recomendação no topo e os botões
  "Preparar com o agente" e "Disparar (simulado)". O caminho de telas é o do anexo do PDF: painel, lista, agente,
  revisão e disparo, registro.

## 4. Os quinze gatilhos

"Lê de" usa os nomes do modelo quando existem; "conferir" indica o indicador mais próximo no doc 04, cuja consulta
deve ser reaproveitada.

### Frente 1 | Auditoria das comunicações

| Código | Nome | Condição | Lê de | Recomenda | Destino | Executor (modo) | Medida | Conferir |
|---|---|---|---|---|---|---|---|---|
| G1.1 | Despachado fora do fluxo | Ordem enviada ao parceiro sem agendamento e sem as jornadas previstas | `ordem`, `evento` (despacho, jornadas), `contato_aura` | Conferir com a Torre e reacionar pela Aura | Torre de comando; Aura | Operação da reversa (MANUAL) | Ordens despachadas fora do fluxo, mês a mês | F1-A3 |
| G1.2 | E-mail nunca usado | Telefone inválido na Aura e e-mail presente no despacho, sem uso | `contato_aura.telefone_valido`, `contato_aura.tem_email`; coluna nova `evento_despacho.tem_email boolean` (o JSON traz o e-mail; gravar só a presença) | Tentar o e-mail antes da próxima visita | Aura; e-mail | Operação da reversa (MANUAL) | Resposta por e-mail nas ordens com telefone inválido | F1-A4 |
| G1.3 | Sem agendamento: jornada no prazo | Ordem de URA, App ou involuntário sem jornada de agendamento em N dias | `ordem` (canal, origem, tipo de cancelamento), `evento`, `contato_aura` | Disparar a jornada antes da visita surpresa | Aura (workflow) | Regra da Aura; auditoria pela POC (AUTOMATICA) | Percentual de ordens sem agendamento com jornada no prazo | F1-06 |
| G1.4 | Visita antes do contato | Primeira visita com data anterior à primeira jornada | `tentativa` (data da visita 1), `evento`, `contato_aura` | Levar as exceções à Torre e reacionar | Torre de comando (Center); Aura | Center e operação (MANUAL) | Ordens com visita antes do contato, mês a mês | F1-04, F1-08 |
| G1.5 | Prometeu loja e não devolveu | Canal de retenção loja e sem devolução em X dias | `ordem` (canal de retenção, data de devolução) | Conferir se a Aura de reagendamento rodou; oferecer outro canal | Aura (regra existente) | Regra da Aura; auditoria pela POC (AUTOMATICA) | Devoluções em loja após o reacionamento | F1-07 |

### Frente 2 | Perfis de ordem

| Código | Nome | Condição | Lê de | Recomenda | Destino | Executor (modo) | Medida | Conferir |
|---|---|---|---|---|---|---|---|---|
| G2.1 | Ausência recorrente | Ordem com N ausências seguidas em visita PAP | `tentativa` (resultado), `ordem.motivo_insucesso`, `ocorrencia_toolbox` | Sugerir outra modalidade (loja, Correios) na nova jornada, em vez de repetir o PAP | Aura (nova jornada) | Operação da reversa (MANUAL) | Coleta após a mudança de modalidade, contra repetir o PAP | F2-04, F2-08 |
| G2.2 | Loja em prédio com portaria | Primeira visita sem sucesso, domicílio do tipo prédio, loja próxima | `ordem.tipo_domicilio` (derivado do complemento), lista de lojas | Destacar a loja como primeira opção na nova jornada | Aura (nova jornada); Lojas | Operação da reversa (MANUAL) | Participação da loja na devolução dessas ordens | F2-B1 |
| G2.3 | Troca de parceiro mais cedo | Segunda visita sem sucesso com parceiro abaixo do padrão do cluster, antes de realocação | `tentativa` (parceiro, resultado), `ordem.status_realocacao` | Realocar na segunda visita | Motor de alocação (Center) | Center (AUTOMATICA) | Visitas até a coleta, antes e depois da regra | F2-03, F2-07 |
| G2.4 | Parceiro fora do padrão | Parceiro com insucesso seguido de coleta ou visitas fora do raio acima do limiar, no mês | `ocorrencia_toolbox` (posição, distância), `tentativa`, `ordem` (data de coleta) | Cobrar o parceiro pela dimensão falha do scorecard | Gestão de parceiros | Gestão de parceiros, com a Center (MANUAL) | Dimensão falha no mês seguinte | F2-B5, F2-B6, F2-B7 |
| G2.5 | Esforço proporcional | Involuntário sem resposta em nenhuma jornada e sem agendamento | `ordem` (adimplência, canal), `contato_aura` (status), score da seção 6 | Fila ordenada pela chance de devolução; contato barato antes de qualquer visita | Torre (triagem); Aura | Operação da reversa (MANUAL) | Coleta por visita realizada | F2-08 |

Estado: G2.2 nasce AGUARDANDO (`depende_de` = "lista de lojas"). A Vivo já estuda o tema de G2.4 com a Center
(Rodrigo, 16/11): a tela mostra o indicador, sem afirmar que é novidade.

### Frente 3 | Régua reversa e funeral

| Código | Nome | Condição | Lê de | Recomenda | Destino | Executor (modo) | Medida | Conferir |
|---|---|---|---|---|---|---|---|---|
| G3.1 | Vai virar backlog no fechamento | Ordem desconectada no mês, sem coleta e sem tentativa nova, a D dias do dia 1 | `ordem` (data de desconexão, coleta), `tentativa` | Lista semanal do que ainda fecha no mês; contato ou visita pela chance | Torre; Aura | Operação da reversa (MANUAL) | Ordens que fecham no mês após a lista | F3-07 |
| G3.2 | Régua reversa | Ordem acima de X meses na janela regular com menos de N tentativas | `ordem` (idade, fase derivada), `tentativa`, `parametro` | Agir antes de a janela regular fechar | Torre; Aura | Operação da reversa (MANUAL) | Ordens que saem da lista por coleta ou tentativa nova | F3-05 |
| G3.3 | Travada por erro de sistema | Ordem com evento de erro de despacho ou de reagendamento e sem redespacho depois | `evento_despacho` (`resultado` = ERR, `erro`) | Redespachar | Torre de comando (TI) | TI da Vivo e Center (AUTOMATICA) | Tempo entre a trava e o redespacho | F3-C1 |
| G3.4 | Backlog caro sem esgotar o regular | Ordem a caminho do parceiro especializado (7 a 12 meses) com menos de N tentativas no regular | `ordem` (fase derivada), `tentativa` | Segurar o envio e completar o regular | Torre (triagem) | Operação da reversa (MANUAL) | Ordens retidas no regular e coletadas | F3-03, F3-04 |
| G3.5 | Checklist de esgotamento | Ordem de 25 meses ou mais: checklist completo, incompleto, ou "já devolveu" na Aura sem coleta | `ordem`, `evento`, `contato_aura` (status "Cliente já devolveu") | Destino por ordem: apta à baixa, tratar, conciliar | Comitê de Baixas; SAP (bloqueio) | Comitê e baixa de ativo (MANUAL) | Checklist completo sobre o total da faixa; divergências conciliadas | F3-08 |

Estado: G3.3 e G3.5 dependem do log de eventos de todas as ordens (recebemos o de uma). Implementar sobre a amostra
sintética e marcar `depende_de`.

## 5. Parâmetros

| Chave | Usado em | Valor inicial técnico | Quem define |
|---|---|---|---|
| `G13_N_DIAS` | G1.3 | 7 | Negócio da Vivo |
| `G15_X_DIAS` | G1.5 | 7 | Negócio da Vivo |
| `G21_N_AUSENCIAS` | G2.1 | 2 | Negócio da Vivo |
| `G24_LIMIAR_PCT` | G2.4 | 10 | Negócio da Vivo |
| `G31_D_DIAS` | G3.1 | 7 | Negócio da Vivo |
| `REGUA_X_MESES`, `REGUA_N_VISITAS` | G3.2, G3.4 | já existem (V4) | Negócio da Vivo |

Os valores iniciais não vêm da Vivo: existem só para a tela funcionar. Toda tela que usa um deles mostra o valor, o
rótulo "preliminar" e permite editar, com registro de quem alterou (já previsto em `parametro`).

## 6. Camada de IA (seis itens)

| Código | O que é | Técnica | Observação |
|---|---|---|---|
| IA1 | Score de recuperação por ordem: chance de a ordem voltar | Regras com pesos em `parametro` (canal, adimplência, resposta à Aura, visitas, motivos, tipo de domicílio, parceiro, idade) | Ordena listas (G2.5, G3.1, G3.4). Não substitui a condição do gatilho. Modelo treinado só com a base completa; não implementar agora |
| IA2 | Agente por frente | Spring AI; ferramenta por indicador e por gatilho; responde citando campos | Explica por que a ordem acendeu, monta relato, lote e rascunho. Nunca recebe cadastro (CLAUDE.md, regra 1) |
| IA3 | Vigilância de parceiro | Regras por parceiro e mês | É o cálculo por trás de G2.4 |
| IA4 | Qualidade da carga | Regras; o agente só propõe de-para para texto fora de catálogo | É o relatório de qualidade do upload |
| IA5 | Fechamento do mês | Curva de devolução por safra, a partir das datas de desconexão e coleta | Alimenta G3.1. Precisa de mais de uma safra na base |
| IA6 | Dossiê por ordem para o Comitê de Baixas | Regras da régua; o agente redige | Depende do log de eventos de todas as ordens e das regras de tentativas e prazo |

## 7. Pilotos

| Piloto | Gatilho | Desenho |
|---|---|---|
| P1 | G2.5 | Metade tratada pela fila ordenada por chance, metade na ordem atual |
| P2 | G2.1 | Metade com sugestão de outra modalidade, metade no fluxo atual |
| P3 | G3.1 e G3.2 | Lista semanal; comparação com a safra anterior |

O que o código precisa oferecer: a marcação ACAO ou CONTROLE no disparo simulado, a exportação com essa marcação e
uma tela de medida que, na carga seguinte, compara o desfecho dos dois grupos.
