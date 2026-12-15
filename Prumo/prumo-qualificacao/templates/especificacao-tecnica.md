# Especificação Técnica — [Projeto/Entrega]

> **Formulário a coletar, não a preencher.** Autor: arquitetura / tech lead. Aprovador: responsável
> técnico da(s) aplicação(ões) impactada(s). **O Gerente de Projeto não ocupa nenhum dos dois
> papéis** — ele garante integração, rastreabilidade, custo, prazo e aprovação; não inventa a
> solução. Conteúdo ausente vira `[A PRODUZIR — papel — responsável — prazo]`.

| Campo | Valor |
|---|---|
| Especificação funcional de origem | [referência/versão] |
| **Autor (arquitetura/tech lead)** | [ ] — *obrigatório; não pode ser o GP* |
| **Aprovador técnico** | [ ] — *obrigatório; não pode ser o GP* |
| Consolidado por (GP) | [ ] |
| Classificação | [Interno / Confidencial — cliente / Restrito] |
| Versão/status | [Rascunho / Em revisão / Aprovada] |

## 1. Contexto e objetivos técnicos

[Problema técnico, restrições e medidas de sucesso.]

## 2. Estado atual e estado proposto

| Aspecto | Atual | Proposto | Justificativa |
|---|---|---|---|
| Arquitetura | | | |
| Integrações/APIs | | | |
| Dados | | | |
| Segurança | | | |
| Infraestrutura/operação | | | |

**Diagramas/referências:** [links/caminhos para contexto, containers, componentes, sequência, dados]

## 3. Decisões arquiteturais

| ID | Decisão | Alternativas | Trade-off | Aprovador |
|---|---|---|---|---|
| DT-001 | | | Custo / prazo / risco / desempenho | |

## 4. Requisitos técnicos

| ID | RF/RNF de origem | Requisito técnico mensurável | Componente | Critério técnico |
|---|---|---|---|---|
| RT-001 | | | | |

## 5. Alterações por componente/aplicação

| Componente/aplicação | Time responsável | Alteração | Interface/contrato | Migração/compatibilidade | Estimativa |
|---|---|---|---|---|---:|
| | | | | | |

## 6. APIs e integrações

| API/evento/interface | Provedor | Consumidor | Gateway/plataforma | Contrato/versionamento | SLA/NFR | Time |
|---|---|---|---|---|---|---|
| | | | APIGEE / outro | | | |

## 7. Dados

| Entidade/fluxo | Origem | Destino | Transformação | Privacidade/retenção | Migração |
|---|---|---|---|---|---|
| | | | | | |

## 8. Segurança, observabilidade e operação

| Área | Requisito/alteração | Evidência | Responsável |
|---|---|---|---|
| Segurança | | | |
| Logs/métricas/tracing | | | |
| Alertas/runbook/suporte | | | |
| Capacidade/resiliência | | | |

## 9. Estratégia de implantação e reversão

[Ambientes, sequência, janela, feature flags, rollback, continuidade e comunicação.]

## 10. Testabilidade

| RT | Cenário de teste | Nível | Ambiente/dados | Automação |
|---|---|---|---|---|
| | | Unitário / Integração / E2E / NFR | | |

## 11. Riscos, dependências e estimativa

| Item | Tipo | Impacto | Time/dono | Prazo/lead time | Custo | Resposta |
|---|---|---|---|---|---:|---|
| | Risco / Dependência | | | | | |

## 12. Aprovação

| Papel | Nome | Decisão | Data |
|---|---|---|---|
| Arquitetura | | | |
| Aplicações impactadas | | | |
| Plataforma/API | | | |
| Segurança/dados/operação | | | |

---

### Validação

RT sem RF/RNF ou necessidade operacional é solução órfã. RF/RNF que exige mudança e não possui RT/componente é lacuna. Ambos bloqueiam G1Q.

---

### Nota de Tailoring

Alteração em uma única aplicação: contexto e componentes podem ser um parágrafo.
Multi-aplicação ou integração nova: mantenha contratos de API, segurança e observabilidade
detalhados — é a parte que mais gera retrabalho quando fica implícita. Decisão arquitetural
relevante merece registro próprio (ADR) referenciado aqui.
