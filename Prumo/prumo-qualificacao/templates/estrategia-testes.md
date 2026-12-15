# Estratégia e Desenhos Preliminares de Teste — [Projeto]

> **Formulário a coletar, não a preencher.** Autor: fábrica / equipe de testes. Aprovador: negócio
> + responsável técnico. **O Gerente de Projeto não desenha cenário de teste** — ele garante que a
> fábrica entrou na qualificação, que a capacidade foi reservada e que a rastreabilidade fecha.
> Cenário ausente vira `[A PRODUZIR — fábrica de testes — responsável — prazo]`.
>
> Testes não começam depois do desenvolvimento.

| Campo | Valor |
|---|---|
| **Autor (fábrica/equipe de testes)** | [ ] — *obrigatório; não pode ser o GP* |
| **Aprovador** | [ ] — *negócio + técnico; não pode ser o GP* |
| Consolidado por (GP) | [ ] |
| Classificação | [Interno / Confidencial — cliente / Restrito] |
| Fábrica/equipe envolvida | [ ] |
| Especificações de referência | [funcional/técnica e versões] |
| Capacidade/janela reservada | [ ] |

## 1. Objetivos e escopo de testes

**Incluído:** [ ]  
**Excluído e risco aceito:** [ ]

## 2. Níveis e tipos

| Nível/tipo | Objetivo | Responsável | Ambiente | Automação esperada | Critério de saída |
|---|---|---|---|---|---|
| Unitário | | Desenvolvimento | | | |
| Integração | | | | | |
| Automatizado integrado/E2E | | Fábrica/time | | | |
| Aceitação funcional | | Negócio/testes | | | |
| Desempenho/resiliência | | | | | |
| Segurança | | | | | |
| Regressão | | | | | |

## 3. Ambientes, dados e ferramentas

| Necessidade | Estado atual | Ação | Responsável | Prazo | Risco |
|---|---|---|---|---|---|
| Ambiente | | | | | |
| Massa/dados sintéticos | | | | | |
| Stub/mock/service virtualization | | | | | |
| Acesso/credenciais | | | | | |
| Pipeline/ferramenta de automação | | | | | |

## 4. Desenhos/cenários preliminares

| ID | RF/RNF/RT | Pré-condição | Fluxo/estímulo | Resultado esperado | Tipo | Automatizar? |
|---|---|---|---|---|---|---|
| CT-001 | | | | | | |

Inclua cenário feliz, alternativos, erros, limites, integração, regressão e requisitos não funcionais.

## 5. Rastreabilidade

| Requisito | Cenários de teste | Cobertura | Lacuna/justificativa |
|---|---|---:|---|
| | | | |

## 6. Estimativa e cronograma

| Atividade | Esforço/custo | Dependência | Início/fim | Time |
|---|---:|---|---|---|
| Desenho detalhado | | | | |
| Automação | | | | |
| Execução integrada | | | | |
| Correção/reteste (reserva) | | | | |

## 7. Riscos de teste

| ID | Causa → evento → efeito | P | I | Dono | Resposta |
|---|---|---:|---:|---|---|
| RTST-01 | | | | | |

## 8. Critérios G1Q

- [ ] Fábrica/equipe de testes revisou requisitos e arquitetura.
- [ ] Cenários preliminares cobrem requisitos críticos.
- [ ] Ambientes, dados, acessos e ferramentas têm plano.
- [ ] Capacidade e janela estão comprometidas.
- [ ] Automação integrada está estimada.
- [ ] Riscos e dependências entraram no mapa geral.

## 9. Aprovação

| Papel | Nome | Decisão | Data |
|---|---|---|---|
| Responsável de testes/fábrica | | | |
| Negócio | | | |
| Equipe técnica | | | |

---

### Nota de Tailoring

Projeto pequeno: níveis de teste + critérios de saída, sem matriz completa de ambientes.
Sempre mantenha três itens: cenários preliminares dos requisitos críticos, ambientes/dados e a
capacidade reservada da fábrica — faltando qualquer um deles, o G1Q e a homologação quebram.
Automação pode ser faseada; a decisão de **não** automatizar precisa estar escrita, com o risco
aceito e o dono do risco.
