# Matriz de Aderência ao Cliente

Template para auditar se o que existe (backlog, entregas, documentação) ainda reflete o que o
cliente pediu. Use junto com o modo **Aderência** do `SKILL.md`.

## Antes de preencher

Liste as fontes da verdade usadas — sem isso a matriz não é auditável:

| Fonte | Data | Tipo |
|---|---|---|
| Ex.: Ata de kickoff | 2026-02-10 | Ata |
| Ex.: E-mail de definição de escopo — [assunto] | 2026-02-15 | E-mail |
| Ex.: Backlog original v1 | 2026-02-20 | Backlog |

Se alguma fonte relevante não existir ou não estiver acessível, registre isso como um achado da
auditoria — não como um vazio a ignorar. Ausência de fonte é, em si, um risco de aderência.

## Matriz de rastreabilidade

| ID | Requisito original do cliente | Fonte | Onde está atendido hoje | Status | Classificação |
|---|---|---|---|---|---|
| R-001 | [descrição literal ou próxima do que o cliente pediu] | [ata/e-mail/contrato] | [feature/história/documento] | Atendido / Parcial / Não atendido | — |
| R-002 | ... | ... | ... | Divergente | Drift |
| R-003 | ... | ... | *(nenhum artefato encontrado)* | Não atendido | Gap |
| R-004 | *(sem requisito correspondente)* | — | [feature entregue] | — | Scope creep |

**Status possíveis:**
- **Atendido** — existe artefato que cobre o requisito integralmente, sem divergência de forma.
- **Parcial** — existe artefato, mas cobre só parte do requisito, ou cobre com ressalvas.
- **Não atendido** — nenhum artefato corresponde ao requisito.
- **Divergente** — existe artefato, mas o que ele entrega difere do que foi pedido.

**Classificação da divergência** (só se preenche quando Status é Parcial, Não atendido ou
Divergente):
- **Gap** — requisito sem nenhum artefato correspondente. Resposta típica: priorizar criação.
- **Drift** — requisito foi atendido, mas mudou de forma ao longo do tempo sem registro formal da
  mudança. Resposta típica: formalizar a mudança retroativamente com o cliente, ou revertê-la.
- **Scope creep** — existe entrega que vai além do que foi pedido, sem aprovação formal. Resposta
  típica: validar se o cliente aceita o escopo adicional (e o custo/prazo associado) ou se deve ser
  removido.

## Relatório de saída

Depois de preencher a matriz, resuma assim (linguagem neutra, sem atribuir culpa):

```markdown
## Resumo da auditoria de aderência — [projeto/cliente]

- Total de requisitos avaliados: N
- Atendidos: N (X%)
- Parciais: N
- Gaps: N
- Drifts: N
- Scope creep: N

### Achados prioritários
1. [Gap ou drift de maior impacto] — causa operacional (não pessoal) — encaminhamento proposto
2. ...

### Fontes ausentes ou incompletas
- [se aplicável]
```

Todo achado de gap/drift/scope creep deve vir acompanhado de um encaminhamento proposto — nunca
apresente a lacuna isoladamente.
