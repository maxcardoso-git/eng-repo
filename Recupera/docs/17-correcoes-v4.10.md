# Recupera+ | Correções do agente e do controle de cargas | v4.10 | Dez 2026

Resumo do pacote recebido em 18/12/2026 e do que foi feito. Vale sobre os docs 15 e 16 nos pontos abaixo.

## 1. Agente

As sete perguntas da Visão geral são respondidas com os números da tela, com tabela e origem: regiões e parceiros com mais
ordens em aberto e a coleta; involuntária e voluntária; surpresa e agendada; ordens em aberto por fase do fluxo de baixa;
o comportamento com mais ordens em aberto e o passo seguinte que mais coletou; o resultado das ações enviadas, piloto e
controle.

- 1.1 Consulta por grupo com as mesmas dimensões dos quadros da Visão geral (tipo, agendamento, fase, resultado, ano,
  equipamento, região e parceiro, mais comportamento e UF): ordens na base, coletadas, percentual e em aberto. Usa as
  expressões e os nomes de linha da própria Visão geral (`VisaoGeralController.expressao` e `rotuloLinha`).
- 1.2 Consulta de comportamentos: ordens, coletadas e em aberto por comportamento; para um comportamento, "o que foi feito
  depois" (as quatro linhas, com coleta, visitas e contatos por coleta) e o potencial, da tela de Clusterização.
- 1.3 Consulta de ações registradas: por ação, piloto e controle, coletadas em cada grupo a cada carga e a diferença.
- 1.4 O aviso de que o agente não executa ações só aparece com pedido de ação (imperativo ou "pode enviar", "dê baixa"),
  não com a palavra no nome de uma fase ("fluxo de baixa") ou em "ações enviadas".
- 1.5 Com modelo, ele escolhe a consulta num catálogo fechado (as consultas acima, situação, situações, contato antes da
  visita, parceiros fora do padrão, sem contato, total); as palavras-chave ficam de reserva sem modelo ou quando ele falha.

## 2. Controle das cargas

- 2.1 Carga concluída só com os quatro arquivos; sem eles, "incompleta" com o que falta, em Carregar base, Cargas da base,
  Ações registradas e no topo.
- 2.2 A base por ordem de uma carga nova não abre com a anterior incompleta, salvo confirmação explícita
  (`abrirComIncompleta=true` em `POST /api/base/carga/ordem`; a tela pergunta antes).
- 2.3 A data informada é conferida com a maior data encontrada no arquivo; se não bate, o aviso fica na carga
  (`carga_base.aviso_data`, V19) e aparece nas telas de carga.
- 2.4 Carga incompleta fica fora da medição das ações e do resumo da carga.
- 2.5 O que acontece quando um arquivo não vem na semana: pergunta aberta (doc 06, dúvidas do desenvolvimento).

## 3. Pendências

- Checklist do Funeral: sem os nomes técnicos dos parâmetros; a nota diz "parâmetro em Regras e parâmetros, preliminar".
- Gatilho "Com 5 a 6 meses e menos tentativas que ordens parecidas": 80 em 31/10 e 73 em 30/11, pela comparação com o
  mesmo comportamento (conferido na fotografia das cargas).
- Aura: 15.760 linhas lidas, 30 linhas idênticas descartadas, 15.730 contatos gravados. Os eventos também descartaram 30.
