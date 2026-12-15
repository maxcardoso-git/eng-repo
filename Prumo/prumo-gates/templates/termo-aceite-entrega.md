# Termo de Aceite de Entrega — [Entrega / Incremento / Fase]

> Formaliza a saída de **[P6] 5.5 Validar o Escopo**: entregas **verificadas** (8.3 Controlar a
> Qualidade) que passam a ser **entregas aceitas**. Gates G2 e G4. Sem este documento, "entregue"
> é opinião — e em contrato fechado é também a peça que sustenta faturamento e encerramento.

| Campo | Valor |
|---|---|
| Projeto | [Nome] |
| Entrega / incremento | [Identificação e versão] |
| Referência de escopo | [EAP 1.x / épico / RF-xx do pacote de qualificação] |
| Período de execução | [início – fim] |
| Gate | [G2 / G4] |
| Classificação | [Interno / Confidencial — cliente / Restrito] |

## 1. Escopo entregue

| ID | Item entregue | Requisito de origem (RF/RNF/RT) | Onde está (ambiente/versão/artefato) |
|---|---|---|---|
| | | | |

**Fora desta entrega (e por quê):** [itens do pedido original que não vieram — evita que a
ausência vire drift silencioso]

## 2. Verificação da qualidade ([P6] 8.3) — antes da validação

| Evidência | Resultado | Referência |
|---|---|---|
| Testes unitários | Aprovado / Com ressalva | |
| Testes automatizados integrados / E2E | | |
| Testes de aceitação funcional | | |
| Requisitos não funcionais (desempenho, segurança) | | |
| Revisão técnica / code review | | |

> Entrega que não passou por 8.3 **não vai** para validação. Aceitar sem verificar transfere o
> defeito para produção com um documento assinado por cima.

## 3. Critérios de aceite ([P6] 5.5)

| # | Critério acordado | Atendido | Evidência | Observação |
|---|---|---|---|---|
| 1 | | Sim / Parcial / Não | | |

## 4. Ressalvas aceitas

<!-- Preencher só quando o aceite for com ressalva. Ressalva sem dono e sem data não é ressalva: é gap. -->

| ID | Ressalva | Impacto | Dono | Prazo de correção | Risco aceito |
|---|---|---|---|---|---|
| RES-01 | | | | | |

## 5. Efeitos da entrega

| Dimensão | Registro |
|---|---|
| Custo real do incremento vs. planejado (VP) | |
| VA reconhecido com esta entrega | |
| Riscos encerrados por esta entrega (IDs) | |
| Riscos novos ou residuais gerados (IDs) | |
| Itens de garantia / suporte pós-entrega | |
| Efeito contratual (marco de faturamento?) | [Sim / Não — referência contratual] |

## 6. Decisão de aceite

**Resultado:** [ ] Aceito · [ ] Aceito com ressalvas (§4) · [ ] Não aceito

**Justificativa (obrigatória se não aceito ou com ressalvas):**

| Papel | Nome | Organização | Decisão | Data |
|---|---|---|---|---|
| Responsável pela verificação técnica (8.3) | | | | |
| **Aprovador de negócio / cliente (5.5)** | | | | |
| Gerente de Projeto (consolidação) | | | | |

> O GP **não assina como aprovador**. Ele registra, consolida e responde pelo processo — quem
> aceita a entrega é quem a recebe (Art. 3 da `CONSTITUICAO.md`).

---

### Nota de Tailoring

Incremento pequeno de time ágil: as seções 1, 3 e 6 cabem em meia página, e a review da sprint
pode ser o evento de aceite — desde que o resultado fique **escrito e nominal**. Entrega
contratual, marco de faturamento ou encerramento de fase: use o documento completo, com §5
preenchida. Se o cliente tem formulário próprio de aceite, use o dele e referencie aqui.
