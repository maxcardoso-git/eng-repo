# Template — `constituicao-projeto.md`

> Copiar para a raiz do projeto como `constituicao-projeto.md`. Gerado no **rito de Abertura**.
> Não versionar no repositório do framework: contém dado de cliente.
>
> **Duas partes com autoridade diferente — nunca misturar:**
>
> - **Parte A — Mandato.** O que o contrato, o termo e o patrocinador definiram. É genuinamente
>   inviolável: não muda sem voltar a quem definiu. O escritório **não negocia** Parte A.
> - **Parte B — Calibração.** Os limiares numéricos com que o escritório vai operar. Nascem como
>   **default do framework** e são **proposta até serem ratificados no G1**. Enquanto pendentes,
>   valem — e todo veredito que os usar precisa dizer que são defaults.
>
> Nunca inventar conteúdo. Seção sem dado recebe `[A VALIDAR — responsável — prazo]`, nunca
> plausibilidade (Art. 9).

```markdown
# Constituição do Projeto — [PROJETO] ([CLIENTE])

> Gerada em [AAAA-MM-DD] no rito de [Abertura / Assunção], a partir de: [contrato / termo / briefing / ata].
> Classificação: [Interno / Confidencial — cliente / Restrito]

## Como usar este documento
- **Parte A é inviolável.** Questionar exige voltar a quem definiu a demanda.
- **Parte B é calibração.** Ratificada no G1; até lá são defaults do framework, e o veredito diz isso.

---

## PARTE A — Mandato (inviolável)

### A.0 Marco de assunção — só em projeto assumido já em operação

<!-- Remova esta seção em projeto aberto pelo rito de Abertura (Art. 8: omissão declarada não é
esquecimento). Ela está na Parte A porque é mandato: decisão do patrocinador, não negociável pelo
escritório. -->

| Campo | Valor | Fonte |
|---|---|---|
| Data do marco | [AAAA-MM-DD] | [ata / e-mail nominal] |
| Evento que disparou | | |
| Fato de execução que justifica a assunção | [entrega em produção / time alocado / aceite / aditivo] | |
| Aprovado por | [patrocinador] em [data] | |
| Gate de assunção | `GOV-xxx` — GA | |

> **Declaração de corte.** O escritório responde pelo projeto **a partir de [AAAA-MM-DD]**. Este
> documento não afirma nada sobre custo incorrido, prazo consumido, escopo aceito ou decisões
> tomadas antes dessa data — o período anterior é `[ANTERIOR AO MARCO DE ASSUNÇÃO]`, e o que dele
> não foi reconstituível está no inventário do não-sabido, com dono e prazo.

### A.1 Objetivo autorizado
[O que o projeto foi contratado para entregar, e o resultado de negócio esperado. Fonte.]

### A.2 Patrocinador e alçada
| Papel | Nome | Decide o quê | A partir de | Fonte |
|---|---|---|---|---|
| Patrocinador | | | | |
| CCB / comitê | | | | |
| Escritório de projetos | | | | |

> **Campo crítico.** Sem alçada registrada, todo veredito do escritório é recomendação (Art. 2).
> Se não houver fonte, escreva `[SEM ALÇADA FORMALIZADA]` — é achado de G0, não detalhe.

### A.3 Restrições e premissas do contrato
[Funcionais, técnicas, não funcionais, regulatórias. Uma linha por item, com fonte.]

### A.4 Envelope financeiro
| Item | Valor | Fonte |
|---|---|---|
| ONT (linha de base de custo) | | |
| Reserva de contingência | | |
| Reserva de gerenciamento (fora do ONT) | | |
| Tipo de contrato | [Preço fixo / T&M / Reembolsável / Misto] | |

### A.5 Marcos contratuais
| Marco | Data | Consequência de descumprir | Fonte |
|---|---|---|---|

### A.6 Fora do escopo (explicitamente combinado)
[Crítico para não expandir sem voltar a quem definiu. Sem esta seção, todo scope creep é discutível.]

### A.7 SLAs e regras de negócio críticas
[Régua de faturamento por marco, reajuste, disponibilidade, cláusulas regulatórias. Se violadas,
invalidam o combinado.]

### A.8 Prazo contratual para notificar evento
[Dias para notificar formalmente um evento passível de aditivo ou pleito. Perder este prazo
costuma extinguir o direito mesmo com razão.]

---

## PARTE B — Calibração (default do framework até ratificação no G1)

**Status:** `[ ] Ratificada no G1 em ____   [X] Pendente — vigem os defaults`

### B.1 Tolerâncias e limiares

| Parâmetro | Default do framework | Calibrado | Ratificado por |
|---|---|---|---|
| Limite de custo `T` | ±10% do ONT | | |
| Limite de prazo | ±2 sprints / 1 marco | | |
| IDC de atenção / bloqueio | 0,95 / 0,90 | | |
| Períodos para "sustentado" | 3 consecutivos | | |
| VA mínimo para IDC valer como bloqueio | 15–20% | | |
| Score de risco alto | ≥ 12 ou impacto de custo ≥ 4 | | |
| Nível de confiança da reserva | P80 | | |
| Riscos altos sem resposta que bloqueiam | ≥ 2 | | |
| Reserva consumida vs. avanço de VA | ≤ +15 p.p. | | |

> As **escalas de impacto de risco derivam de `T`** — não use a escala genérica sem checar. Uma
> escala cujo grau 4 já estoura sozinho a tolerância total está errada.

### B.2 Abordagem e cadência
| Item | Valor |
|---|---|
| Abordagem | [Preditiva / Híbrida / Adaptativa] |
| Período de controle | [semana / sprint / mês] |
| Regra de medição de VA | [0/100 · 50/50 · marcos ponderados · % físico verificável] |
| Cadência de status | |
| Cadência de revisão de riscos | |

### B.3 Formalismo (tailoring)
| Artefato | Nível | Justificativa |
|---|---|---|
| [ex.: EVM completo] | [completo / leve / omitido] | [por que] |

> Omissão declarada não é esquecimento (Art. 8). Registre o que foi deliberadamente deixado de fora.

### B.4 Asseguração independente
| Papel | Nome | Revisa quais gates |
|---|---|---|
| | | |

> Sem revisor independente, os gates carregam `[SEM ASSEGURAÇÃO INDEPENDENTE]` como ressalva.

---

## Registro de ratificação (G1)

| Item da Parte B | Ratificado como está / Revisado | Novo valor | Quem | Data |
|---|---|---|---|---|
```

---

### Nota de preenchimento

**Projeto pequeno:** A.1, A.2, A.4, A.6 e B.1 bastam. **Nunca dispense A.2 (alçada) nem A.6
(fora do escopo)** — são as duas seções cuja ausência gera as disputas mais caras.

**Projeto que já está em operação:** **não preencha esta constituição pelo rito de Abertura.** Rode o
rito de **Assunção**: ele preenche A.0, reconstrói o mandato a partir das fontes vigentes de hoje,
nomeia o que não é rastreável no inventário do não-sabido e fecha na **GA**. Preencher com `[A VALIDAR]`
sem marco de assunção produz uma constituição que **aparenta** cobrir o passado — e é essa aparência que
faz alguém decidir sobre um número que ninguém verificou.

**Em qualquer dos dois ritos:** o que não tem fonte recebe `[A VALIDAR — responsável — prazo]` quando há
base defensável, e vai para o inventário quando não há. Documento que a pessoa afirma existir e não foi
localizado **não vira premissa**: bloqueia o campo que dele depende, até aparecer.
