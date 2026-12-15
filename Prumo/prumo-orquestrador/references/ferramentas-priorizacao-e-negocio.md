# Ferramentas de Priorização e Justificativa de Negócio

Apoio para priorização e para a lente de negócio nas decisões de custo vs. desenvolvimento do `SKILL.md`.

## Priorização de backlog

### MoSCoW — corte binário

Classifica cada item em uma de quatro categorias antes de discutir ordem fina:

- **Must have** — sem isso, a entrega não tem valor ou não pode ir ao ar (requisito contratual,
  legal, ou crítico ao objetivo do cliente).
- **Should have** — importante, mas a entrega sobrevive sem isso por um tempo limitado.
- **Could have** — desejável, valor menor ou mais fácil de adiar sem dor.
- **Won't have (desta vez)** — fora do escopo da rodada atual, registrado para não virar "esquecido"
  nem "scope creep" quando alguém perguntar por ele depois.

**Quando usar:** no início da definição de escopo de uma onda/fase/release, para alinhar com o
cliente o que é inegociável antes de discutir sequência fina dentro do "Must".

### Matriz esforço × valor — ranqueamento fino

Dentro do que já é "Must" ou "Should", posicione cada item num plano de duas dimensões — valor
percebido pelo cliente/negócio no eixo vertical, esforço de implementação no eixo horizontal:

- **Alto valor, baixo esforço** — prioridade máxima, "quick win".
- **Alto valor, alto esforço** — prioridade alta, mas planeje capacidade e comunique prazo maior.
- **Baixo valor, baixo esforço** — fazer se sobrar capacidade, nunca à custa dos quadrantes acima.
- **Baixo valor, alto esforço** — candidato a questionar se deve entrar no backlog.

**Quando usar:** para decidir sequência dentro de um conjunto já validado como relevante — não serve
para decidir se algo deveria existir no backlog (isso é papel do MoSCoW ou da Auditoria de aderência).

## Justificativa de negócio (para decisões de maior porte)

Use um destes métodos quando a decisão envolve trade-off de investimento entre iniciativas, não
apenas priorização de itens já aceitos no backlog:

| Método | Responde | Quando usar |
|---|---|---|
| **Payback (período de retorno)** | Em quanto tempo o investimento se paga | Comparação rápida entre opções, quando o cliente quer um número simples de "tempo até valer a pena" |
| **ROI (retorno sobre investimento)** | Quanto retorno proporcional ao que foi investido | Comparar iniciativas de tamanhos diferentes de forma normalizada |
| **VPL (valor presente líquido)** | Se o retorno futuro, trazido a valor presente, supera o investimento | Decisões de maior porte ou horizonte mais longo, onde o valor do dinheiro no tempo importa |
| **TIR (taxa interna de retorno)** | A taxa de retorno implícita do investimento | Comparar contra o custo de capital ou taxa mínima aceitável do cliente |
| **Análise de custo-benefício** | Se os benefícios (financeiros e não financeiros) superam os custos totais | Quando parte do valor não é puramente financeiro (ex. redução de risco, satisfação do usuário) |

**Como aplicar:** não é necessário rodar todos — escolha o que responde à pergunta que o cliente ou
o comitê de investimento realmente vai fazer. Para a maioria das decisões de produto em consultoria,
payback ou análise de custo-benefício já sustentam a conversa; reserve VPL/TIR para decisões de
investimento maior ou quando o próprio cliente usa esse vocabulário internamente.

## Ambiguidade como causa raiz de divergência

Ao investigar um "drift" na Auditoria de aderência (`prumo-controle/references/matriz-aderencia-cliente.md`), vale
checar se a causa é **ambiguidade conceitual** — o cliente e o squad usam o mesmo termo com
significados diferentes (ex. "concluído" para um lado é "codado", para o outro é "em produção e
validado pelo usuário"). Nesse caso, a correção não é replanejar o trabalho — é alinhar a definição
do termo formalmente (ex. registrar uma Definição de Pronto compartilhada) antes de discutir prazo
ou escopo de novo.
