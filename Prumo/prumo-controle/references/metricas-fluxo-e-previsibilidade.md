# Métricas de Fluxo e Previsibilidade

Guia para o modo **Previsibilidade** do `SKILL.md`. Substitui data-palpite por resposta com dado quando perguntarem "quando fica pronto".

## Por que "quando fica pronto?" é a pergunta errada de se responder direto

Uma data única comunica uma certeza que a maior parte dos processos de entrega não tem. Quando o
Gerente de Projeto responde com uma data pontual sem dado histórico por trás, duas coisas ruins podem
acontecer: a data erra e a credibilidade da consultoria cai, ou a data acerta por sorte e o cliente
aprende a esperar esse nível de certeza também nas próximas vezes, o que não é sustentável. A
alternativa é responder com uma **faixa de confiança** apoiada em histórico de entregas
comparáveis — isso é mais honesto e, na prática, mais útil para o cliente planejar em torno dela.

## Dois pontos de referência que toda métrica abaixo usa

- **Ponto de Comprometimento** — o momento em que o time formalmente assume o item (ex. entrou no
  backlog priorizado, passou a fazer parte de uma sprint). Antes disso, o item está em descoberta e
  ainda pode mudar de forma sem custo de retrabalho.
- **Ponto de Entrega** — o momento em que o item chega ao cliente/usuário final.

A maior parte das métricas de fluxo mede o que acontece entre (ou antes/depois) desses dois pontos.

## Métricas de antes do comprometimento (upstream)

Medem a saúde da descoberta/priorização — antes de o time assumir formalmente o item.

| Métrica | O que mede | Por que importa para o cliente |
|---|---|---|
| **Aging (envelhecimento)** | Quanto tempo um item específico já está parado numa etapa, sem ainda ter sido comprometido | Item envelhecendo demais na descoberta é sinal de requisito ambíguo ou de baixa prioridade real — vale confirmar com o cliente antes que vire urgência |
| **Upstream Lead Time** | Tempo entre o pedido chegar (ex. data de recebimento da demanda) e o comprometimento | Se esse tempo é longo e instável, o "relógio" que o cliente enxerga (do pedido até a entrega) começa muito antes do que o time costuma reportar |
| **Arrival Rate (taxa de chegada)** | Quantos itens novos chegam por período | Comparada ao throughput, mostra se o backlog está crescendo mais rápido do que a capacidade de entrega — sinal de que prazos vão piorar mesmo sem nenhuma falha de execução |
| **Discard Rate (taxa de descarte)** | Quantos itens são descartados antes mesmo de serem comprometidos | Taxa alta aqui é sintoma de entrada malformada (requisito pouco claro, pedido duplicado) — não é um problema de execução do time |

## Métricas de depois do comprometimento (midstream/downstream)

Medem a execução propriamente dita, depois que o item foi assumido.

| Métrica | O que mede | Por que importa para o cliente |
|---|---|---|
| **Remaining Days** | Quantos dias faltam, com base no ritmo atual, até um item comprometido ser entregue | Base para o "termômetro" de risco de um item específico já em andamento |
| **Abortion Rate (taxa de itens abortados)** | Quantos itens comprometidos são interrompidos antes de concluir | Taxa alta é sinal de instabilidade de escopo ou de dependência mal resolvida durante a execução — vale investigar antes de reportar como "atraso" |

## Métricas comuns a todas as fases

| Métrica | O que mede | Por que importa para o cliente |
|---|---|---|
| **Throughput (vazão)** | Quantidade de itens concluídos por período (ex. itens/semana) | É a base de qualquer projeção — sem throughput histórico, não há como estimar prazo com dado |
| **Customer Lead Time** | Tempo do pedido do cliente até a entrega final — a métrica que o cliente sente na prática | Deve ser reportada em percentil (ver histograma abaixo), não em média |
| **Waiting / Action / Dependency / Blocked Time** | Quanto do tempo total de um item foi gasto esperando, sendo trabalhado ativamente, esperando outra equipe, ou bloqueado | Separa "o time está lento" de "o item está esperando algo fora do controle do time" — essencial para reportar causa sem atribuir culpa indevida |
| **DRD (Data de Recebimento da Demanda)** | Marco de quando o pedido chegou, usado como início de contagem do Lead Time | Sem esse marco registrado, não é possível calcular Lead Time de forma confiável |

## As duas ferramentas para responder "quando fica pronto"

### Histograma do Customer Lead Time

Um histograma agrupa os itens já entregues por faixa de duração (ex. "1–2 semanas", "2–4 semanas"
etc.) e permite ler percentis diretamente:

- **P50** — metade dos itens comparáveis saiu em até esse tempo.
- **P85** — a maioria (85%) saiu em até esse tempo; é a faixa mais útil para compromissos com o
  cliente, porque já absorve boa parte da variabilidade normal do processo.
- **P95** — praticamente todos os itens saíram em até esse tempo; útil para o "pior caso razoável".

**Como usar na comunicação com o cliente:** "Itens desse tipo, historicamente, saem em até X
semanas em 85% dos casos" é uma frase defensável porque tem dado atrás. "Vai ficar pronto em X
semanas", sem qualificação, não é.

### Gráfico de dispersão (cycle time × data de entrega)

Cada ponto no gráfico é um item entregue: no eixo horizontal, a data em que saiu; no eixo vertical,
quanto tempo ele levou (cycle time). Serve para checar se o processo está estável o suficiente para
confiar na projeção do histograma:

- **Nuvem de pontos estável, sem tendência de subida** — o processo está previsível; os percentis do
  histograma são confiáveis para prometer prazo.
- **Tendência de subida ao longo do tempo** — o processo está piorando; usar percentis antigos para
  prometer prazo novo vai gerar expectativa que a operação atual não sustenta.
- **Outliers recorrentes e dispersos** — investigar se há uma categoria de item (ex. um tipo de
  requisição mais complexa) que deveria ser tratada e reportada separadamente, em vez de misturada
  na mesma projeção.

## Antes de adotar uma métrica nova

Nem toda métrica disponível vale a pena reportar. Antes de acrescentar uma métrica ao relatório do
cliente, cheque os critérios SMART:

- **Específica** — fica claro o que exatamente ela mede, sem ambiguidade de interpretação.
- **Significativa** — está ligada ao business case, à linha de base ou a um requisito real, não é
  coletada só porque é fácil de coletar.
- **Alcançável** — realista dado o time, a ferramenta e o processo atuais.
- **Relevante** — gera informação que muda uma decisão, não só confirma o que já se sabia.
- **Oportuna** — chega a tempo de influenciar uma ação, não como retrato tardio de algo já encerrado.

Se a resposta para "que decisão essa métrica vai influenciar?" não for clara, ela provavelmente está
sendo coletada por hábito, não por utilidade — não a inclua no relatório ao cliente.

**Indicadores de antecipação vs. de espera:** um indicador de antecipação (ex. quantidade de itens
envelhecendo além do P85 — ver Aging acima) prevê um problema a tempo de agir; um indicador de
espera (ex. quantidade de itens entregues no mês) só confirma o que já aconteceu. Prefira reportar
poucos indicadores de antecipação bem escolhidos a muitos indicadores de espera que chegam tarde
demais para qualquer decisão.

## Checklist rápido antes de comunicar prazo ao cliente

- [ ] Existe throughput e/ou lead time histórico comparável para este tipo de item?
- [ ] O gráfico de dispersão mostra um processo estável (sem tendência de subida)?
- [ ] A resposta usa percentil (P50/P85), não uma data única sem qualificação?
- [ ] Se não há dado suficiente ainda, isso foi dito explicitamente ao cliente, em vez de estimado
      "no olho"?
- [ ] Causas de atraso já identificadas foram descritas por categoria operacional (waiting,
      dependency, blocked), não atribuídas a uma pessoa ou squad?
