# Matriz de Impactos e Dependências — [Projeto]

> Mapa sistêmico da qualificação. Inclua impactos diretos, indiretos, legado, operação e times externos.

| ID | Domínio | Item impactado | Mudança/apoio necessário | RF/RT | Time/dono | Dependência | Lead time/compromisso | Custo | P×I | Estado |
|---|---|---|---|---|---|---|---|---:|---:|---|
| IMP-001 | Aplicação | | | | | | | | | |
| IMP-002 | API/gateway | | | | | | | | | |
| IMP-003 | Dados | | | | | | | | | |
| IMP-004 | Infra/cloud/rede | | | | | | | | | |
| IMP-005 | Segurança/compliance | | | | | | | | | |
| IMP-006 | Operação/suporte | | | | | | | | | |
| IMP-007 | Testes/fábrica | | | | | | | | | |
| IMP-008 | Fornecedor/aquisição | | | | | | | | | |

## Dependências entre times

| ID | Time solicitante | Time provedor | Entrega/decisão requerida | Necessário até | Compromisso confirmado? | Escalonamento |
|---|---|---|---|---|---|---|
| DEP-001 | Time principal | Plataforma APIGEE | [API/política/proxy] | | | |
| DEP-002 | Time principal | Fábrica de testes | Estratégia, desenhos e execução | | | |

## Caminhos críticos de coordenação

[Sequências de dependências que controlam o início/fim do desenvolvimento ou testes.]

## Lacunas

| ID | Informação ausente | Responsável por descobrir | Prazo | Impacto se não resolvida | Bloqueia G1Q? |
|---|---|---|---|---|---|
| LAC-001 | | | | | |

## Verificação

- [ ] Toda aplicação/interface citada na especificação técnica aparece.
- [ ] Todo time tem um contato, compromisso e data.
- [ ] Dependência não confirmada foi convertida em risco.
- [ ] Custos dos times externos/fornecedores entraram na estimativa.
- [ ] Testes, operação, segurança e dados foram analisados — não apenas desenvolvimento.

---

### Nota de Tailoring

Uma única aplicação impactada: uma tabela curta resolve. Multi-time: mantenha lead time e data de
compromisso por linha — é o campo que transforma dependência em risco gerenciável.
Dependência sem responsável e sem data **é risco ativo**: leve para o registro de riscos no mesmo
dia, não espere o gate.
