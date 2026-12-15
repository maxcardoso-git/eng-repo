# Handoff — o contrato de passagem entre agentes

> **A decisão arquitetural mais importante do Prumo.** Agentes não conversam entre si: eles
> **publicam no acervo e passam identificadores**. O `CATALOGO.md` é o barramento de estado.
>
> **Por quê.** Um escritório quebrado em agentes que se passam texto na conversa produz
> exatamente a contradição que a biblioteca existe para evitar: o agente de custos publica um ENT
> novo, o de riscos não fica sabendo, o status sai com o número velho, e ninguém percebe até a
> auditoria. Passando ID + versão, cada agente lê a **versão vigente** no momento em que precisa,
> e a coluna "deu origem a" torna visível o que ficou desatualizado.

---

## O bloco de handoff

Toda etapa de rito termina com este bloco. Curto de propósito: se ele precisa ser longo, o
artefato não foi publicado.

```markdown
### Handoff — <agente> → <próximo agente>

| Campo | Valor |
|---|---|
| Rito / etapa | Qualificação · 3 de 5 |
| Produzi | CUS-004 v3 — Linha de base de custos (`04-custos/2026-11-03_linha-base-custos_v3.md`) |
| Base que usei | QLF-002 v1, PLA-005 v2, RIS-001 v4 |
| Superei | CUS-004 v2 |
| Status | ✅ | ⚠️ com ressalva | 🔴 bloqueia recomendação | ❌ insumo ausente |
| Para o próximo | O que ele precisa saber para não reabrir o que já foi decidido |
| Derivados a revisar | CTL-009 v1 (status) — apoiava-se em CUS-004 v2 |
| Premissas em aberto | [A VALIDAR — resp — prazo] |
```

**Regra dura:** `Produzi` e `Base que usei` citam **ID + versão**, sempre. "A EAP" não serve — a
EAP mudou três vezes.

---

## As quatro coisas que trafegam

| Trafega | Não trafega |
|---|---|
| **IDs + versões** dos artefatos | O texto integral do artefato |
| **Status** (✅ ⚠️ 🔴 ❌) | Opinião sobre o trabalho do agente anterior |
| **Premissas ainda abertas** | Premissas já resolvidas e registradas |
| **Derivados a revisar** | Histórico completo da decisão |

O próximo agente **lê o artefato no acervo**. Se ele não conseguir ler, o problema é de
catalogação — acione `prumo-curador` antes de seguir, não improvise repassando o conteúdo.

---

## Status e o que cada um obriga

| Status | Significa | O que o orquestrador faz |
|---|---|---|
| ✅ | Etapa concluída, artefato publicado e catalogado | Próxima etapa, sem pausa |
| ⚠️ | Concluída com ressalva que não impede seguir | Segue; ressalva entra no relatório do rito |
| 🔴 | Custo ou risco vermelho | **Segue até o gate**, mas a recomendação já nasce bloqueada (Art. 5) |
| ❌ | Insumo crítico ausente; produzir seria inventar | **Para**; entrega a moldura, nomeia a lacuna com dono e prazo (Art. 9) |

Note a diferença entre 🔴 e ❌: **vermelho não interrompe o rito** — ele muda o veredito. O que
interrompe é falta de insumo, não má notícia. Um escritório que para de trabalhar toda vez que o
número é ruim deixa de informar exatamente quando mais importa.

---

## Ciclo de vida de um artefato no handoff

```
  agente produz
       │
       ▼
  cabeçalho de proveniência   ← ID, tema, versão, data, motivador, documentos-base
       │
       ▼
  linha no CATALOGO.md        ← vira a versão vigente
       │
       ▼
  linha no HISTORICO.md       ← evento CRIADO / REVISADO, com o motivador
       │
       ▼
  varredura de derivados      ← quem se apoiava na versão anterior?
       │                         continua válido / precisa de revisão / obsoleto
       ▼
  bloco de handoff            ← só agora; passa IDs, não texto
       │
       ▼
  próximo agente lê no acervo
```

Pular a varredura de derivados é o erro que mais degrada um acervo: em poucas semanas ele tem dois
documentos vigentes que se contradizem, e ninguém sabe qual vale.

---

## Handoff quando o rito é interrompido

Rito parado não desaparece — vira **pendência do acervo**, com o mesmo bloco:

```markdown
### Handoff — rito interrompido

| Rito / etapa | Ciclo de controle · parou em 2 de 5 |
| Motivo | ❌ sem dado de desempenho do período |
| Já publicado | CTL-011 v1 (status parcial, marcado "sem medição") |
| Falta | VA e CR do período — responsável: <papel> — até: <data> |
| Retomar em | etapa 2 (`prumo-custos`), assim que o dado existir |
```

Registrado assim, qualquer pessoa — ou qualquer sessão futura — retoma exatamente de onde parou.
É esta a diferença entre um escritório e uma conversa.
