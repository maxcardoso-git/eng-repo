# Glossário e convenções

Referência curta, compartilhada por todos os agentes. Consulte antes de citar sigla, processo ou
número em documento que sai para o cliente.

---

## 1. Convenção de citação — o problema do "4.6"

O framework usa duas edições do guia do PMI ao mesmo tempo, e **elas têm numerações que colidem**:
`4.6` é *Realizar o Controle Integrado de Mudanças* na 6ª edição e *Artefatos* na 7ª. Por isso,
nunca se cita um número sem qualificador:

| Forma | Significa | Exemplo |
|---|---|---|
| `[P6] 7.4` | Processo da 6ª edição (mapa de processos) | `[P6] 7.4 Controlar os Custos` |
| `[P7] §2.3` | Seção da 7ª edição (princípios e domínios) | `[P7] §2.3 Abordagem de Desenvolvimento` |

**Por que as duas.** A 7ª edição é baseada em princípios e domínios — é a doutrina. A 6ª edição
mantém os 49 processos numerados, que é o vocabulário que o PMO do cliente ainda usa para pedir
artefato. O framework fala as duas línguas de propósito.

---

## 2. Siglas de valor agregado (PT-PMI)

Expandir sempre na primeira ocorrência em documento de negócio. Jargão sem legenda não é rigor.

| Sigla | Nome por extenso | EN | Fórmula |
|---|---|---|---|
| VP | Valor Planejado | PV | orçado do trabalho planejado até agora |
| VA | Valor Agregado | EV | orçado do trabalho realmente concluído |
| CR | Custo Real | AC | custo incorrido |
| VC | Variação de Custos | CV | VA − CR |
| VPR | Variação de Prazos | SV | VA − VP |
| IDC | Índice de Desempenho de Custos | CPI | VA / CR |
| IDP | Índice de Desempenho de Prazos | SPI | VA / VP |
| ONT | Orçamento No Término | BAC | linha de base de custo |
| ENT | Estimativa No Término | EAC | quatro fórmulas — declarar qual |
| EPT | Estimativa Para Terminar | ETC | ENT − CR |
| VNT | Variação No Término | VAC | ONT − ENT |
| IDPT | Índice de Desempenho Para Término | TCPI | duas versões — declarar qual |

---

## 3. Vocabulário do framework

| Termo | Definição operacional |
|---|---|
| **Risco** | Evento **incerto** que, se ocorrer, afeta objetivos. Ainda não aconteceu |
| **Questão** | Problema **atual**. Já aconteceu. Risco materializado vira questão |
| **Sintoma** | O que se vê como resultado |
| **Causa** | A razão pela qual algo acontece. Eliminada, o problema desaparece |
| **Premissa** | O que se toma como verdadeiro sem prova. Se crítica, é risco |
| **Restrição** | Limite dado, não negociável no nível do projeto |
| **Gap** | Requisito pedido sem nenhum artefato correspondente |
| **Drift** | Requisito atendido de forma diferente da pedida, sem registro da mudança |
| **Scope creep** | Entrega além do pedido, sem aprovação formal |
| **Mandato** | O que o contrato e o termo autorizam. Parte A da constituição do projeto |
| **Calibração** | Os limiares numéricos acordados. Parte B da constituição do projeto |
| **Rito** | Sequência curta e nomeada de agentes (Abertura, Assunção, Qualificação, Ciclo, …) |
| **Acervo** | O conjunto catalogado de artefatos do projeto |
| **Linhagem** | Cadeia de quais documentos deram base a qual |
| **Marco de assunção** | Data a partir da qual o escritório responde pelo projeto. Decisão do patrocinador, registrada em ata |
| **Linha de base de partida** | Referência de escopo e custo criada no marco. **Não é rebaseline**: não afirma nada sobre o período anterior |
| **Inventário do não-sabido** | O que não foi possível reconstruir, com dono, prazo e **consequência de seguir sem** |
| **Mapa de operabilidade** | O que cada agente consegue fazer com as fontes que existem hoje, com o que destrava cada 🔴 |
| **Fato de execução** | Evidência de que o projeto já começou: entrega em produção, time alocado com custo incorrido, aceite emitido ou aditivo assinado. Cada um exige fonte |

---

## 4. Os gates — e o que eles são

| Gate | Momento | Âncora [P6] |
|---|---|---|
| **GA** | Assunção de projeto já em operação | 4.1 adaptado — **gate lateral, sem posição fixa no ciclo** |
| **G0** | Iniciação autorizada | 4.1 Termo de abertura |
| **G1** | Planejamento da qualificação aprovado | 4.2 + 7.3 + 11.5 |
| **G1Q** | Saída da qualificação — recomendação de desenvolver | gate de fase |
| **G2** | Incremento verificado e aceito | 4.3 + 8.3 + 5.5 |
| **G3** | Ciclo de controle | 4.5, 4.6, 6.6, 7.4, 11.7 |
| **G4** | Encerramento | 4.7 |

> **Origem do modelo.** GA, G0–G4 e G1Q são **padrão deste framework**, derivados dos grupos de
> processo da 6ª edição e dos domínios da 7ª. **O PMI não define este conjunto de gates, nem esta
> numeração, nem estes critérios.** Ao apresentar a um PMO cliente, diga isso — apresentar como
> exigência do PMI é insustentável em auditoria e derruba a credibilidade do resto.
>
> O que **é** PMI: os processos citados, os domínios de desempenho e o conceito de revisão de fase
> com critérios de saída.

**Cadeia de aceite correta:** `[P6] 8.3 Controlar a Qualidade` → entregas **verificadas** →
`[P6] 5.5 Validar o Escopo` → entregas **aceitas**. (8.2 Gerenciar a Qualidade é garantia de
processo, não verificação de entrega.)

---

## 5. Limiares default do framework

Todos são **default**, calibráveis no G1 e registrados na Parte B da constituição do projeto.
Enquanto não houver calibração registrada, valem — **e o veredito precisa dizer que são defaults**.

| Parâmetro | Default |
|---|---|
| Limite de custo `T` | ±10% do ONT |
| Limite de prazo | ±2 sprints / 1 marco |
| IDC de atenção / bloqueio | 0,95 / 0,90 |
| Períodos para "sustentado" | 3 consecutivos |
| VA mínimo para IDC valer como bloqueio | 15–20% |
| Score de risco alto | ≥ 12 ou impacto de custo ≥ 4 |
| Nível de confiança da reserva | P80 |
| Riscos altos sem resposta que bloqueiam | ≥ 2 |
| Reserva consumida vs. avanço de VA | ≤ +15 p.p. |

---

## 6. Marcações padronizadas

| Marcação | Uso |
|---|---|
| `[A VALIDAR — responsável — prazo]` | Premissa assumida que precisa de confirmação |
| `[A PRODUZIR — papel — responsável — prazo]` | Conteúdo que cabe a outro papel escrever |
| `[PENDENTE — a designar]` | Autor ou aprovador ainda sem nome |
| `[DATA INFERIDA — base: <fonte>]` | Data reconstruída na migração de acervo |
| `[BASE NÃO RASTREADA]` | Linhagem que não foi possível reconstruir |
| `[SEM ASSEGURAÇÃO INDEPENDENTE]` | Gate sem revisor independente |
| `[DECLARADO — NÃO VERIFICADO]` | Afirmado por uma pessoa, sem arquivo conferido. **Não vale como fonte** |
| `[ANTERIOR AO MARCO DE ASSUNÇÃO]` | Período que o escritório não cobre e sobre o qual não afirma nada |
| `[NÃO RECONSTITUÍVEL — decisão <GOV-xxx>]` | Pendência encerrada por decisão registrada, nunca por desistência silenciosa |
| `[SEM MANDATO RASTREÁVEL]` | Nenhuma fonte vigente de autoridade localizada. Veredito máximo: assumir com ressalvas |
| `[ONT TOTAL NÃO RASTREÁVEL]` | Orçamento do projeto inteiro sem fonte — **não se reporta percentual de avanço** |
| 🟢 🟡 🔴 | Suficiência de dado, e status por dimensão em gate |

> **Fonte declarada não é fonte.** Antes de citar um documento, localize-o e **leia-o**. Arquivo que a
> pessoa afirma existir e não está no diretório não vira `[A VALIDAR]`: vira item do inventário do
> não-sabido, e **bloqueia o que depende dele** até aparecer. Sem acesso a disco (chat sem leitura de
> arquivo), toda fonte citada entra como `[DECLARADO — NÃO VERIFICADO]` e isso é dito na abertura.
