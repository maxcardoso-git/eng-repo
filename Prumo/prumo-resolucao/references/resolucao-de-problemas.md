# Resolução de problemas — enquadrar, evidenciar, decompor, mudar

> **Base:** DIY Toolkit — *Development Impact & You* (Nesta), ferramentas 07 Experience Tour,
> 08 Problem Definition, 09 Causes Diagram e 10 Theory of Change. Fontes originais citadas em §7.
> Aqui elas são traduzidas para o contexto de projeto e ligadas à governança PMI.
>
> **Por que um GP precisa disto.** O processo PMI trata bem o risco (o que *pode* acontecer) e a
> questão (o que *já* aconteceu), mas não ensina a **descobrir qual é o problema**. Na prática,
> metade do retrabalho de projeto vem de resolver com competência o problema errado.

---

## 1. A regra que governa tudo neste modo

> **Nunca pule do sintoma à solução.**

Quando o pedido já vem com a solução embutida — "precisamos trocar o gateway", "temos que
contratar mais dois devs", "o time precisa de mais uma cerimônia" — **reenquadre para problema
antes de estimar qualquer coisa**. Estimar uma solução que ninguém provou ser a resposta é a forma
mais cara de errar em projeto.

Três distinções que não podem se misturar:

| | O que é | Onde vive |
|---|---|---|
| **Sintoma** | O que se vê como resultado final | Diagnóstico §3 |
| **Causa** | A razão pela qual algo acontece | Diagnóstico §3 |
| **Risco** | Evento **incerto**, ainda não ocorrido | `registro-riscos.md` |
| **Questão** | Problema **atual**, já ocorrido | `registro-questoes.md` |

Este modo opera sobre **questões e situações confusas**. A saída dele alimenta riscos, mudanças e
gates — não os substitui.

---

## 2. Fluxo completo

```
        PEDIDO (às vezes já com solução embutida)
                        │
                        ▼
   1. ENQUADRAR ─── DIY 08 Problem Definition
        │           5 perguntas + REFRAME obrigatório
                        │
                        ▼
   2. EVIDENCIAR ── DIY 07 Experience Tour
        │           ver o processo real, de primeira mão
                        │
                        ▼
   3. DECOMPOR ──── DIY 09 Causes Diagram
        │           sintomas × causas, em 3 profundidades
                        │
                        ▼
   4. MUDAR ─────── DIY 10 Theory of Change
        │           problema → passos → efeito → objetivo, com premissas
                        │
                        ▼
   5. PONTE PARA GOVERNANÇA
        causas → riscos/questões · passos → pacotes com custo
        premissas → registro de premissas · efeito → métrica de benefício
```

**Tailoring — nem todo problema precisa das quatro.** Escolha pela situação:

| Situação observada | Ferramenta que resolve |
|---|---|
| Os times discordam sobre **qual é** o problema | **08** Definição do problema |
| O problema é claro, a **causa** não | **09** Diagrama de causas |
| Relatos conflitantes; ninguém viu o processo real acontecer | **07** Tour de experiência |
| Causa conhecida; falta desenhar a intervenção e provar que ela gera valor | **10** Teoria da mudança |
| Problema grande, caro, político ou recorrente | as quatro, nesta ordem |

---

## 3. Ferramenta 08 — Definição do problema (enquadrar)

Cinco campos. O quinto é o que separa análise de burocracia.

| Campo | Pergunta | O que o GP verifica |
|---|---|---|
| 1 | Qual é a questão central e **por que ela importa**? | Está escrita como problema, não como solução? |
| 2 | **Para quem** é um problema? | Nomeie pessoa/área/papel. "Para o projeto" não é resposta |
| 3 | Que fatores de **contexto** moldam este problema? | Organizacionais, contratuais, culturais, políticos, técnicos |
| 4 | Que **evidência** você tem de que vale o investimento? | Dado, não impressão. Sem evidência, o problema pode não existir |
| 5 | **Dá para reenquadrar?** Ver de outro jeito? | **Obrigatório** — ver abaixo |

### O reframe é obrigatório

Produza **pelo menos uma releitura alternativa** do problema e diga qual você adota e por quê.
Exemplos de reenquadramento em projeto:

| Enquadramento inicial | Reenquadramento |
|---|---|
| "O time entrega devagar" | "O trabalho passa 70% do tempo esperando aprovação fora do time" |
| "O cliente muda de ideia toda hora" | "O requisito é aprovado por quem não tem alçada para aprová-lo" |
| "Falta gente" | "A capacidade existe, mas está fatiada em quatro frentes simultâneas" |
| "A homologação sempre atrasa" | "Testes entram no fim porque a fábrica só é acionada depois do código" |

O reenquadramento muda a solução — e quase sempre muda o custo. Um problema que parecia exigir
contratação vira um problema de alçada, que custa uma reunião.

**Registre o enquadramento descartado.** Ele volta em três meses, e ter escrito por que foi
descartado economiza a discussão inteira de novo.

---

## 4. Ferramenta 07 — Tour de experiência (evidenciar)

Imersão em primeira mão no ambiente real, para não diagnosticar por relato de terceiro.

**Em projeto, um tour é:** acompanhar uma sprint inteira do time; sentar com quem opera o sistema
em produção; abrir o chamado como um usuário abre; assistir à passagem de bastão entre squads;
acompanhar uma homologação do começo ao fim; percorrer o fluxo de aprovação de uma mudança.

| Campo | Pergunta |
|---|---|
| Foco | Qual é o foco deste tour? |
| Práticas | Quais práticas foram **observadas** (não as descritas no processo oficial)? |
| Pessoas | Quem está envolvido? |
| Informação | Que informação é usada — e **o que falta**? |
| Ferramentas | Que ferramentas/sistemas são usados? |
| Ambiente | Como é o ambiente (pressão, interrupções, turnos, distribuição)? |
| Funciona bem | O que funciona bem? |
| Não funciona | O que não funciona e o que pode melhorar? |
| Notas | Observações adicionais |

**Regras do GP:**

- **Prática observada ≠ processo documentado.** A diferença entre os dois costuma *ser* o problema.
- Registre também **o que funciona** — quem só coleta defeito produz diagnóstico enviesado e
  destrói o que já estava certo.
- Descreva comportamento, nunca pessoa ("a aprovação leva 6 dias em média", não "fulano demora").
- **Sem tour, declare-o:** "diagnóstico baseado em relato de terceiros, sem observação direta" é
  uma ressalva honesta e muda o peso da conclusão.

---

## 5. Ferramenta 09 — Diagrama de causas (decompor)

Dois ramos a partir do problema central, cada um em três profundidades:

```
                    ┌─ Sintomas diretos ─ Sintomas subjacentes ─ Fatores contribuintes
  PROBLEMA CENTRAL ─┤
                    └─ Causas diretas ─── Causas subjacentes ─── Fatores contribuintes
```

**A regra que o DIY 09 repete e quase todo mundo quebra:** *causa é a razão pela qual algo
acontece; sintoma é o que se vê como resultado*. Misturar os dois produz plano de ação que trata
sintoma e o problema volta.

Teste rápido: se você **eliminar** este item, o problema desaparece? Então é causa. Se ele apenas
**deixa de ser visível**? Então é sintoma.

**Não procure uma causa-raiz única.** Problema grande tem raízes espalhadas. Mapeie várias e
depois priorize por **influência × esforço** — não pelo que é mais fácil de falar em reunião.

Categorias que ajudam a não ficar só no óbvio (espelham a RBS de `mapeamento-de-riscos.md`):
pessoas · processo · sistema/ferramenta · dado · fornecedor externo · estrutura organizacional e
alçada · contrato · incentivo (o que o sistema recompensa na prática).

**Ponte imediata:** toda causa que **ainda pode piorar** vira linha no `registro-riscos.md`; toda
causa que **já está causando dano** vira linha no `registro-questoes.md`.

---

## 6. Ferramenta 10 — Teoria da mudança (desenhar a intervenção)

Sete colunas, do problema ao objetivo de longo prazo, **com premissas-chave sob cada uma**:

```
Problema → Público-chave → Ponto de entrada → Passos → Efeito mensurável → Benefícios → Objetivo
   ↑             ↑                ↑              ↑            ↑                ↑           ↑
                        PREMISSAS-CHAVE em cada etapa                            stakeholders
```

| Coluna | Pergunta | Tradução para projeto |
|---|---|---|
| Problema | Que problema você quer resolver? | Vem do §3, já reenquadrado |
| Público-chave | Quem é mais afetado e quem você quer ajudar? | Partes interessadas do registro |
| Ponto de entrada | Por onde começar a alcançar esse público? | O primeiro ponto de alavanca real |
| Passos | Que passos produzem a mudança? | Viram **pacotes de trabalho com custo** |
| Efeito mensurável | Qual o efeito mensurável do trabalho? | Vira **métrica**, com linha de base e meta |
| Benefícios | Quais os benefícios mais amplos? | Alimentam o business case |
| Objetivo | Qual a mudança de longo prazo? | Liga ao objetivo do termo de abertura |

### As premissas-chave são o produto mais valioso desta ferramenta

Cada etapa se apoia em algo que você **acredita ser verdade e não provou**. É exatamente ali que
mora o risco. Regra desta skill:

> **Toda premissa-chave da teoria da mudança vira linha no registro de premissas — e, se sua
> falsidade derruba a intervenção, vira risco com P×I, dono e resposta.**

Exemplo: passo "automatizar a regressão" apoia-se na premissa "a fábrica tem capacidade em
novembro". Se essa premissa for falsa, a intervenção inteira cai — logo, é risco de alto impacto,
não nota de rodapé.

---

## 7. Ponte para a governança (o que o diagnóstico gera)

Diagnóstico que não vira decisão é ensaio. Ao fechar, produza obrigatoriamente:

| Saída do diagnóstico | Destino | Artefato |
|---|---|---|
| Causa que ainda pode piorar | Risco | `registro-riscos.md` |
| Causa já causando dano | Questão | `registro-questoes.md` |
| Passo da teoria da mudança | Pacote de trabalho com custo e prazo | EAP / `linha-base-cronograma.md` |
| Custo da intervenção | Trade-off custo × desenvolvimento | `controle-custos-e-desenvolvimento.md` |
| Intervenção que mexe em linha de base | Mudança | `log-de-mudancas.md` → CCB |
| Premissa-chave | Premissa (e risco, se crítica) | `registro-premissas-restricoes.md` |
| Efeito mensurável | Métrica com linha de base e meta | `relatorio-status.md` / business case |
| Decisão sobre qual causa atacar | Decisão nominal | `ata-e-registro-decisoes.md` |

**Custo da intervenção vs. custo do problema.** Antes de recomendar, compare os dois. Intervenção
que custa mais do que o problema custa é uma decisão de conforto, não de gestão — e a skill tem
veto de recomendação sobre isso como sobre qualquer outro gasto.

**Não recomende as quatro causas ao mesmo tempo.** Escolha 1 ou 2 por influência × esforço, com
efeito mensurável e data de reavaliação. Plano de ação com doze frentes é a forma educada de não
fazer nada.

---

## 8. Erros que este modo existe para evitar

- Estimar a solução que veio no pedido, sem verificar se ela resolve o problema.
- Tratar sintoma com plano de ação e ver o problema voltar no trimestre seguinte.
- Diagnosticar por relato, sem nunca ver o processo real acontecer.
- Procurar a causa-raiz única de um problema que tem cinco raízes.
- Plano de ação sem efeito mensurável, sem dono e sem data de reavaliação.
- Premissa-chave tratada como certeza — e depois chamada de "imprevisto".
- Diagnóstico que termina em apresentação, sem virar risco, mudança ou pacote de trabalho.
- Atribuir o problema a uma pessoa quando a causa é estrutural (alçada, incentivo, contrato).

---

## 9. Créditos

Ferramentas do **DIY Toolkit — Development Impact & You**, publicado pela Nesta, sob licença
aberta. Inspirações originais declaradas em cada ficha:

| # | Ferramenta | Inspirada em |
|---|---|---|
| 07 | Experience Tour | Design Council (2011) *Service Safari*, in: Keeping Connected Design Challenge |
| 08 | Problem Definition | Julier J., Kimbell L. (2012) *Problem Definition*, p.30, in: The Social Design Methods Menu |
| 09 | Causes Diagram | Namahn & Yellow Window Service Design, Design Flanders (2012) *Cause Diagram*, in: Service Design Toolkit |
| 10 | Theory of Change | Nesta (2011) *Theory of Change* |

As perguntas originais foram mantidas; o que esta skill acrescenta é a tradução para contexto de
projeto e a ponte para os artefatos PMI (§7).
