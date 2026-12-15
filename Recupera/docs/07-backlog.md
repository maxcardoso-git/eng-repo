# 07 | Backlog, na ordem do cronograma

Cada item é uma sessão de trabalho razoável no Claude Code. Marcar `[x]` ao concluir, com a data. Antes de começar um
indicador, ler a especificação em `04-indicadores.md`; antes de uma tela, a referência em `docs/telas/`.

> **14/12/2026.** Desde o kit v3.0 a ordem de construção é a do doc 12, seção 10. Ondas 0 e 1 feitas na branch
> `onda-0`: as quatro cargas (base por ordem, eventos, Aura, cerca) pela tela Dados, com conferência de cabeçalho,
> relatório de qualidade, data de corte e limpeza; login; cobertura por ponto; T0, T1, T2, T16 e o Painel e a Lista da
> Frente 1 no sistema visual novo. Correções da onda 0: F1-01 passa a contar a Aura (V8), idade da lista contada até a
> data de corte, exportação com "base_ficticia" no nome, lote gravado com o usuário da sessão.
>
> **14/12/2026, onda 2.** Perfis e potencial (V9, recalculados a cada carga contra a data de corte); análise (T13) e lista
> (T5) dos pontos 9, 10, 11 e 15; tela da ordem (T6) com linha do tempo das quatro fontes, histórico para o encerramento
> e anterior e próxima dentro da lista; Painel F2 (T8), Perfil (T9), Parceiros (T10) e Painel F3 (T11). Teste de
> integração `OndaDoisIT` (10 casos) confere cada número contra a origem. Decisões em `docs/06`, "Onda 2". Ficam para a
> onda 3: preparar lote e perguntar ao agente (marcados "em construção" na lista), régua reversa, curva e realocação
> (ponto 8).
>
> **14/12/2026, onda 3.** Preparar e registrar o lote (T12) com seleção, piloto por sorteio com semente gravada, texto
> editável e "Disparar (simulado)"; cinco sistemas simulados (Torre, Aura, Motor de alocação, SAP, Gestão de parceiros)
> com resposta determinística, motivos de recusa e protocolo; caixa de saída (T14) com filtro por sistema e ponto; CSV
> do lote com o grupo de cada ordem; Parâmetros e de-para (T17) com confirmação, histórico, fila "a classificar" e
> recálculo (V10). No topo, as telas de apoio ficam em "Base" (Dados, Cobertura, Parâmetros) e "Lotes" (Integrações,
> Medida). Teste `OndaTresIT` (5 casos). Decisões em `docs/06`, "Onda 3". Próximo: Rupturas (T4, pontos 1 e 4) e o
> agente (T7), pedidos na revisão de 14/12; depois os outros pontos da onda 5 e a Medida (T15).
>
> **14/12/2026, Rupturas e agente.** Rupturas (T4): a jornada antes da 1ª visita em cinco grupos que somam o recorte,
> contato antes da visita por modalidade, corte por cluster e parceiro; pontos 1 e 4 com análise e lista. Pontos 5 (loja
> sem devolução) e 6 (ausência recorrente) prontos. Agente (T7) nas três frentes, com o modo sem modelo obrigatório: as
> cinco perguntas de aceite do doc 12 batem com as telas, atalhos por frente com ordens tiradas das listas, recusa de
> ação, bloco "Aguardando definição" para pergunta sem campo, "em toda a base". "Perguntar ao agente" na lista e
> "Preparar com o agente" no lote ligados. Teste `OndaQuatroIT` (12 casos). Decisões em `docs/06`, "Rupturas e agente".
> Próximo: pontos 2, 3, 7, 8, 12, 13 e 14, régua e curva da frente 3 (onda 5), depois a Medida (T15).
>
> **14/12/2026, régua, curva e medida.** Régua reversa (T11, ponto 12): uma régua por perfil com as ordens abertas de
> `REGUA_X_MESES` ao fim da janela regular contra a mediana de tentativas das ordens parecidas, e a coleta por número da
> tentativa; lista com o motivo e os grupos "último mês da janela" e "sem nenhuma tentativa". Curva (T11, ponto 14): coleta
> por visita no regular e coleta depois da transição ao especializado pelas tentativas anteriores, com bloco cinza sem o
> tipo do parceiro no de-para. Medida (T15): lotes com piloto, "Aguardando a próxima carga", comparação dos grupos depois
> da carga e "Simular a próxima carga" só com a base fictícia. V11 (campos e parâmetros dos pontos 12 e 14, marca da
> simulação). Teste `OndaCincoIT` (9 casos). Decisões em `docs/06`, "Régua, curva e medida". Próximo: pontos 2, 3, 7, 8 e 13
> (resto da onda 5) e os cartões de ponto do painel F1 (T3).
>
> **14/12/2026, resto da onda 5.** Pontos 2 (e-mail disponível quando a Aura não efetiva o contato), 3 (dias até o
> primeiro contato, inadimplentes e todas lado a lado), 7 (apartamento e modalidade de devolução), 8 (visita em que o
> parceiro mudou, por cluster, também na aba "Realocação" de Parceiros) e 13 (erro de despacho sem redespacho, com o bloco
> cinza sem log). Painel F1 (T3) com os quatro números e os cartões dos pontos 1 a 5. Com isso os quinze pontos têm
> análise e lista. V12 (campos e parâmetros dos cinco pontos). Teste `OndaCincoPontosIT` (7 casos). Decisões em `docs/06`,
> "Resto da onda 5". Próximo: indicadores F1-02 a F1-07 e F2-01 a F2-07 do doc 04, ações em lote que faltam.
>
> **14/12/2026, indicadores F1-02 a F1-07.** Os seis indicadores principais que faltavam na Frente 1, cada um no seu
> endpoint (`/api/f1/indicadores/02` a `07`) com campos, regra e fonte, e um bloco no painel F1 com a tabela do indicador e
> cortes que filtram a tela. A resposta padrão ganhou `linhas` e `regra` (doc 04: valor, series ou linhas). Teste
> `IndicadoresF1IT` (7 casos). Decisões em `docs/06`, "Indicadores F1-02 a F1-07". Próximo: indicadores F2-01 a F2-07 e
> F3-01 a F3-07, ações em lote que faltam.

## Fundação (S1 e S2)

- [x] Esqueleto: Postgres e Ollama no compose, Spring Boot com Flyway, Vite com React. (kit)
- [x] Migrações V1 (raw), V2 (modelo), V3 (agregação de exemplo), V4 (parâmetros e ações em lote). (kit)
- [x] Importador CSV da visão BI (`raw_bi` → `ordem`, `tentativa` 1..3+M3, `parceiro`), com `carga`. (kit)
- [x] Importador CSV do log de eventos (`raw_evento` → `evento`, `evento_despacho`), com dedup e correção de data. (kit)
- [ ] Importador CSV da aba de coletas (`raw_coleta` → `tentativa` fonte LOG, com lat/long).
- [ ] Importador da aba RESULTADO_QUERY (`raw_ordem_opl` → `ordem_opl`), só as colunas de data por OPL.
- [ ] `ordem_mapeamento` entre `ordem_id_bi` e `ordem_id_evento`: tabela e carga por CSV, vazia até a pergunta 15.
- [ ] Relatório de qualidade da carga (`GET /api/cargas/{id}`): linhas, rejeitadas, duplicados, datas corrigidas, por arquivo.
- [ ] `AgregacaoService.refresh()` com todas as views `agg_*` e a ordem de dependência.
- [ ] Testes de ingestão com as fixtures de `scripts/amostra/` (cada defeito do dicionário, seção D, com um teste).
- [ ] Frontend: layout base, `useFiltros`, `BarraFiltros`, `Chips`, `Kpi`, `BarraClicavel`, `Aguardando`, `TabelaLista`. (kit, parcial)
- [x] Tela de ordem compartilhada (`/ordem/:id`): linha do tempo dos eventos, dados de contato sem DP, anterior e próxima. (14/12/2026, T6)

## Frente 1 (S3 a S6)

- [x] F1-01 Ordens sem contato registrado, do CSV à tela, com clique filtrando. (kit, fatia vertical)
- [x] F1-02 Contatos antes da primeira visita. (14/12/2026)
- [x] F1-03 Taxa de agendamento por jornada (funil). (14/12/2026, preliminar: status lido pelo texto)
- [x] F1-04 Tempo até o primeiro contato (depende da correção de data). (14/12/2026)
- [x] F1-05 Visita agendada contra surpresa. (14/12/2026)
- [x] F1-06 Ordens agendáveis sem agendamento + lista de abertura (`/f1/lista/agendaveis-sem-agendamento`). (14/12/2026)
- [x] F1-07 Retenção por canal alternativo. (14/12/2026)
- [x] F1-08 Primeira ruptura da jornada (classificação por ordem) + tela Rupturas. (14/12/2026, pontos 1 e 4, T4)
- [ ] F1-A1 Latência de integração. F1-A3 Comunicação ignorada pelo despacho. F1-A4 Qualidade do dado (painel transversal).
- [x] F1-A2 retirado em 16/11: não implementar. F1-A5 opcional (geocodificação).
- [x] Agente F1: Spring AI, ferramenta por indicador, resposta cita campos, respeita filtros, "em toda a base". (14/12/2026, T7, modo sem modelo e Ollama opcional)
- [ ] Ação em lote "Marcar para nova jornada" (gera CSV, grava `acao_lote`).

## Frente 2 (S4 a S8)

- [ ] F2-01 Efetividade por corte (inclui tipo de domicílio, B1).
- [ ] F2-02 Esforço por coleta. F2-03 Sucesso por tentativa e parceiro. F2-04 Motivos de insucesso.
- [ ] F2-05 Tempo até a primeira visita. F2-06 SLA, prazo e cobertura. F2-07 Troca de parceiro. (14/12/2026: a troca de parceiro está no ponto 8 e na aba Realocação; o indicador do doc 04 segue em aberto)
- [x] F2-08 Perfis de ordem, versão por regras (ver 05-telas). Gravar `ordem.perfil` na carga. (14/12/2026, ponto 10, V9)
- [ ] Tela Painel F2, tela Perfil, lista de abertura do perfil com ação "Direcionar para visita agendada". (14/12/2026: telas e lista feitas; falta a ação em lote)
- [ ] F2-B2 Agenda cumprida. F2-B3 Coleta parcial. F2-B4 Portabilidade (proxy, marcado).
- [x] F2-B5 Scorecard do parceiro + tela Parceiro (clique filtra o painel). (14/12/2026, ponto 9 e T10)
- [x] Agente F2. (14/12/2026, T7)
- [ ] Divisão da lista em grupo de ação e grupo de controle (piloto controlado): exportação com a marcação.
- [ ] (depois da base completa) F2-08 com k-means sobre as mesmas variáveis, comparado com a versão por regras.

## Frente 3 (S6 a S10)

- [ ] F3-01 Ordens sem coleta por faixa de idade (fase derivada). F3-02 Funeral sem tentativa. F3-03 Esforço acumulado.
- [x] Tela Painel F3 com as quatro faixas clicáveis. (14/12/2026, T11)
- [x] F3-04 Curva de retorno marginal + tela Curva. (14/12/2026, ponto 14 e T11; colunas em CSS, sem clique que filtra: as colunas são tentativas, não chave de filtro)
- [ ] Tabela `parametro` (X, N global e por parceiro) + edição na UI com registro.
- [x] F3-05 Régua reversa (lista nominal, motivo do risco) + tela Régua + exportação. (14/12/2026, ponto 12 e T11; exportação pela lista do ponto)
- [ ] F3-06 Tempo parado. F3-07 Entrada e permanência no backlog. F3-C1 Erro de sistema. F3-C4 Fora de cobertura. (14/12/2026: erro de sistema coberto pelo ponto 13)
- [x] F3-08 Checklist preliminar por ordem + visão na tela de ordem. (14/12/2026, ponto 15; a visão é `?visao=historico`)
- [ ] Lista para o comitê (abas apta e reentrada), ações "Gerar lista para o comitê" e "Mover para reentrada".
- [ ] F3-C2 Coleta até o CD. F3-C3 Lead time antes da logística. F3-C5 Sequência de parceiros (precisa de `ordem_opl`).

## Validação (S11 e S12)

- [ ] Teste cego: script que oculta `coletado`, `data_coleta` e desfechos de um subconjunto antes da carga, e compara depois.
- [ ] Base de estresse: `scripts/gerar_amostra.py --estresse` com faltantes e incoerências; verificar que telas e agente não quebram.
- [ ] Troca de base pelo mesmo layout: duas cargas, mesma pergunta ao agente, comparar.
- [ ] Tela de upload para a Vivo repetir o teste (CSV, com relatório de qualidade da carga).
- [ ] Revisão de DP: grep automatizado em logs, testes e prompts por padrões de telefone, e-mail e CEP.

## Entrega (S13)

- [ ] Ambiente demonstrável, roteiro das três frentes, documento final com os critérios de aceite medidos.

## Acrescentado no kit v2.0 (ver docs 09, 10 e 11)

- [ ] Bases Aura e Toolbox: sessões 0 a 8 do doc 09 (migrações V5 e V6, importadores, F2-B6, F2-B7).
- [ ] Coluna derivada `ordem.tipo_cancelamento` (voluntário = adimplente, involuntário = inadimplente).
- [ ] Tipo de material no corte macro (HGU contra IPTV) nos filtros.
- [ ] Lista de 25 meses ou mais, exportável (Frente 3).
- [ ] Portal: página inicial com as três frentes e o estado da última carga.
- [ ] Upload pela interface com relatório de qualidade da carga.
- [ ] Login com usuário e senha (sem perfis).
- [ ] Gatilhos: migração, quinze consultas, API, bloco "Gatilhos" nos três painéis, lista com "Por que acendeu".
- [x] Disparo simulado com marcação ACAO e CONTROLE; histórico de lotes; tela de medida. (14/12/2026, T12, T14 e T15)
- [ ] IA1 score por regras, com pesos em `parametro`; ordenação das listas de G2.5, G3.1 e G3.4.
- [ ] IA2 agente por frente com ferramenta por gatilho (explica, relato, lote, rascunho).
- [ ] IA5 curva por safra e painel de previsibilidade (precisa de mais de uma safra).
- [ ] IA6 dossiê por ordem (depende do log de eventos de todas as ordens).

