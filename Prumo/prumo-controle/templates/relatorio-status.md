# Template — Relatório de Status

> Documento recorrente que fornece um relatório sobre o status atual do projeto, incluindo progresso desde o último relatório e previsões de desempenho ([P7] §4.6.7 — Relatórios; domínio de Medição).

<!-- Este é um artefato RECORRENTE — mantenha o mesmo formato entre edições para permitir comparação ao longo do tempo. Preencha apenas as métricas que de fato influenciam alguma decisão (ver critérios SMART de métrica eficaz no guia) — não infle o relatório com números que ninguém vai usar. -->

| **Projeto** | [Nome] |
| --- | --- |
| **Período coberto** | [Data início – Data fim] |
| **Preparado por** | [Nome] |
| **Data de emissão** | [Data] |
| **Marco de assunção** | [AAAA-MM-DD — ou "n/a"] |

<!-- Havendo marco de assunção, TODO índice deste relatório leva a etiqueta `desde <marco>`, e
"sustentado" conta 3 períodos pós-marco. Sem orçamento total rastreável, não apresente percentual de
avanço do projeto. Apresentar número pós-marco como se fosse do projeto inteiro inventa histórico. -->

## 1. Resumo Executivo

[2-4 frases: status geral (ex. "no caminho certo" / "atenção necessária" / "crítico"), e a informação mais importante que o leitor precisa saber antes de qualquer detalhe.]

## 2. Status Geral

| **Dimensão** | **Status** (🟢 No prazo / 🟡 Atenção / 🔴 Crítico) | **Comentário** |
| --- | --- | --- |
| Escopo | | |
| Cronograma | | |
| Custo | | |
| Qualidade | | |
| Riscos | | |

## 3. Progresso desde o Último Relatório

[O que foi concluído no período — entregas, marcos alcançados, decisões tomadas.]

## 4. Indicadores-Chave de Desempenho (KPIs)

<!-- Combine indicadores de antecipação (preveem tendência) com indicadores de espera (medem o que já aconteceu) — ver Domínio de Desempenho de Medição no guia. Custo e risco vêm primeiro. -->

| **KPI** | **Tipo** (Antecipação/Espera) | **Valor Atual** | **Meta** | **Tendência** |
| --- | --- | --- | --- | --- |
| IDC (CPI) | Espera | | ≥ 1,0 | |
| VA acumulado (%) | Contexto | | — | *< 15% ⇒ IDC é indicativo, não gatilho* |
| IDP (SPI) ou lead time P85 | Espera | | ≥ 1,0 / meta P85 | *no trecho final use marcos: IDP → 1,0* |
| ENT vs. ONT | Antecipação | | ENT ≤ ONT | *declarar a fórmula de ENT usada* |
| IDPT(ONT) | Antecipação | | ≤ IDC histórico + 0,05 | *acima disso, recuperar é improvável* |
| Score máximo de risco / nº de altos sem dono | Antecipação | | 0 altos órfãos | |
| Consumo de contingência − avanço de VA (p.p.) | Antecipação | | ≤ +15 p.p. | *reserva se compara ao avanço, não ao calendário* |

## 5. Riscos e Questões em Destaque

<!-- Não repita o registro de riscos completo — traga apenas os itens que mudaram de status ou exigem atenção da audiência deste relatório específico. -->

| **Item** | **Tipo** (Risco/Questão) | **Impacto** | **Ação em Curso** |
| --- | --- | --- | --- |
| [Item] | | | |

## 6. Desenvolvimento vs. custo (período)

| **Incremento** | **CR no período** | **VA gerado** | **Autorizado na linha de base?** | **Recomendação** |
| --- | --- | --- | --- | --- |
| | | | | Seguir / cortar / CCB |

## 7. Decisões ou Aprovações Necessárias

[Liste explicitamente qualquer decisão que o leitor deste relatório precisa tomar — não deixe isso implícito no meio do texto.]

## 8. Próximos Passos (Próximo Período)

[O que está planejado para o próximo ciclo de relato.]

---

### Nota de Tailoring

Adapte a audiência: patrocinador — seções 1, 2, 6 e 7 (uma página). Operação — 3 a 5.
