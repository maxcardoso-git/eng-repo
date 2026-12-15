# Manual 02 — Os agentes

> Ficha de cada agente: o que faz, o que **não** faz, quando é acionado, o que produz e o que o
> impede de recomendar. Antes das fichas, o mapa que explica **por que são dez**.

---

## 1. Mapa do escritório

```
                          ┌──────────────────────┐
     você ───────────────►│  prumo-orquestrador  │  entende, critica, roteia
                          └──────────┬───────────┘
                                     │
        ┌────────────────────────────┼────────────────────────────┐
        │                            │                            │
   ── CICLO DE VIDA ──         ── DOMÍNIOS COM VETO ──      ── TRANSVERSAIS ──
        │                            │                            │
  ┌─────┴──────┐              ┌──────┴──────┐            ┌────────┴────────┐
  │ iniciacao  │              │   custos    │            │    curador      │
  │qualificacao│              │   riscos    │            │   resolucao     │
  │planejamento│              └──────┬──────┘            └────────┬────────┘
  │  controle  │                     │                            │
  └─────┬──────┘                     │                            │
        └──────────────┬─────────────┴────────────────────────────┘
                       ▼
              ┌─────────────────┐
              │   prumo-gates   │  audita — nunca produziu o que avalia
              └─────────────────┘
```

**Três famílias, e o auditor separado:**

- **Ciclo de vida** — acompanham o projeto no tempo: abrir, qualificar, planejar, controlar.
- **Domínios com veto** — custo e risco são os dois que **bloqueiam a recomendação** (Art. 5).
  Ficam separados porque concentram a matemática mais densa; fundi-los deixaria uma das duas rasa.
- **Transversais** — curador (memória) e resolução (diagnóstico) atendem qualquer momento.
- **Gates** — fica sozinho de propósito: **quem produz não valida**.

## 2. Por que dez e não quatro

O corte não é por artefato, é por **conjunto de conhecimento que precisa estar junto**. Valor
agregado e diagnóstico de causa-raiz não cabem no mesmo contexto sem uma das duas ficar
superficial. Ao mesmo tempo, mais agentes que estes começaria a fatiar domínios que precisam
decidir juntos — escopo e prazo, por exemplo, ficam ambos em `prumo-planejamento` porque a
integração entre eles *é* o trabalho.

---

## 3. `prumo-orquestrador` — a porta de entrada

| | |
|---|---|
| **Faz** | Entende pedido/necessidade/dor, critica a suficiência dos dados, escolhe agente ou rito, mantém o contrato de resposta, fecha com decisão pedida |
| **Não faz** | Nenhum artefato técnico. Não calcula, não especifica, não emite veredito de gate |
| **Aciona-se** | Sempre que não estiver claro qual agente serve, e para conduzir qualquer rito |
| **Produz** | Roteamento, relatório de rito, declaração de suficiência |
| **Bloqueia** | Nada — ele encaminha o bloqueio de quem tem competência para declará-lo |

É onde vive a **interface**: a abertura padronizada, as no máximo 5 perguntas com hipótese ao
lado, o fecho com decisão e o rodapé de conformidade.

---

## 4. `prumo-curador` — o arquivista

| | |
|---|---|
| **Faz** | Cria e mantém a biblioteca, catálogo e histórico; cabeçalho de proveniência; linhagem nos dois sentidos; migração de acervo; varredura de saúde |
| **Não faz** | Não opina sobre custo, risco ou escopo |
| **Aciona-se** | Primeira invocação no projeto · sempre que algo for publicado · em todo ciclo de controle · no encerramento |
| **Produz** | `CATALOGO.md`, `HISTORICO.md`, resultado da varredura, pendências do acervo |
| **Bloqueia** | Publicação sem cabeçalho, catálogo ou histórico (Art. 4) |

É o dono do barramento por onde os outros nove se comunicam. Se o acervo perde integridade, todos
passam a trabalhar sobre versões diferentes da verdade.

---

## 5. `prumo-iniciacao` — o mandato

| | |
|---|---|
| **Faz** | Alçada, visão, termo de abertura, business case, partes interessadas, premissas, **kickoff `.md`** |
| **Não faz** | Não planeja execução, não qualifica solução, não emite o veredito do G0 |
| **Aciona-se** | Projeto novo · demanda recebida · briefing para traduzir em governança |
| **Produz** | `INI-xxx`, mais `constituicao-projeto.md` e `contexto-projeto.md` |
| **Bloqueia** | Objetivo sem patrocinador · "vamos vendo" no lugar de teto · visão que descreve solução |

**A pergunta que só ele faz:** *onde está registrada a alçada?* Sem resposta, todo veredito do
escritório passa a ser recomendação — e isso muda o tom de tudo o que vem depois.

---

## 6. `prumo-qualificacao` — sabemos o suficiente para gastar em código?

| | |
|---|---|
| **Faz** | Coordena especificação funcional, técnica, impactos e testes; fecha a rastreabilidade; deriva DoR/DoD |
| **Não faz** | **Não escreve** nenhuma das especificações (Art. 3) |
| **Aciona-se** | Kickoff aprovado; antes de autorizar desenvolvimento |
| **Produz** | `QLF-xxx` — pacote de qualificação e matriz de rastreabilidade |
| **Bloqueia** | Órfão na rastreabilidade · time crítico sem compromisso datado · spec sem autor externo |

Sua entrega real não são os documentos: é **o encadeamento** entre eles e o mapa de quem se
comprometeu com o quê, com data.

---

## 7. `prumo-planejamento` — o plano contra o qual se mede desvio

| | |
|---|---|
| **Faz** | PGP, EAP, cronograma com caminho crítico, RACI, comunicações — e **integra** as linhas de base |
| **Não faz** | Não determina orçamento nem dimensiona reserva |
| **Aciona-se** | G1 · replanejamento · quando surge dúvida de capacidade |
| **Produz** | `PLA-xxx` |
| **Bloqueia** | Capacidade não confirmada sem risco registrado · EAP sem gestão e testes · caminho crítico ausente |

**O produto real é a integração:** o VP de cada período tem de corresponder aos pacotes do
cronograma daquele período. Três linhas de base que não fecham entre si é achado, não detalhe.

---

## 8. `prumo-custos` — o primeiro veto

| | |
|---|---|
| **Faz** | Linha de base de custo, valor agregado, classificação de todo pedido extra, contrato, aditivo e pleito |
| **Não faz** | Não decide escopo nem prazo; recomenda com base no envelope |
| **Aciona-se** | "Cabe no budget?" · feature extra · fechamento de período · negociação contratual |
| **Produz** | `CUS-xxx` |
| **Bloqueia** | Estouro · IDC em queda sustentada com VA maduro · reserva usada como verba de feature |

**A disciplina que o distingue:** ENT sem dizer qual das quatro fórmulas é opinião; IDC com VA
imaturo é ruído; IDP perto do fim é ilusão. Ver Art. 6.

E o instrumento mais esquecido em consultoria: **aditivo e pleito**, que exigem registro datado e
notificação dentro do prazo contratual. Descobrir no fim do contrato é tarde.

---

## 9. `prumo-riscos` — o segundo veto

| | |
|---|---|
| **Faz** | Apetite e limite, escalas derivadas de `T`, identificação, P×I, EMV, reserva por nível de confiança, questões |
| **Não faz** | Não trata o que já aconteceu como risco — vira questão |
| **Aciona-se** | Abertura · toda mudança · incidente · cadência de revisão |
| **Produz** | `RIS-xxx` |
| **Bloqueia** | ≥2 riscos altos sem resposta · reserva esgotada sem replanejamento · escala não derivada de `T` |

**A ordem que não se inverte:** apetite e limite → escalas → identificação → P×I → EMV → reserva.
Listar risco antes de definir o limite produz escala genérica, e escala genérica destrói a
capacidade de priorizar.

**A entrega mais valiosa não é a lista** — é a reserva defensável, com nível de confiança
declarado.

---

## 10. `prumo-controle` — como estamos, quando fica pronto, ainda é o que foi pedido

| | |
|---|---|
| **Faz** | Relatório de status, log de mudanças, previsibilidade por percentil, auditoria de aderência |
| **Não faz** | Não calcula EVM nem reavalia P×I — consolida o que custos e riscos publicaram |
| **Aciona-se** | Cadência · "quando fica pronto?" · "isso é mudança?" · suspeita de desvio de escopo |
| **Produz** | `CTL-xxx` |
| **Bloqueia** | Nada diretamente; mas "sem medição" é o achado principal de um período sem dado |

**A regra que mais protege a consultoria:** nunca responder "quando fica pronto" com data única.
Faixa com percentil é defensável; data pontual sem histórico, não.

---

## 11. `prumo-gates` — o auditor

| | |
|---|---|
| **Faz** | Conduz GA e G0–G4, exige evidência, emite recomendação, registra quem decidiu, cuida do aceite formal e do encerramento com revisão de benefício |
| **Não faz** | **Nunca produz o artefato que avalia** |
| **Aciona-se** | Fim de rito · fim de fase · aceite de entrega · encerramento |
| **Produz** | `GOV-xxx` — checklist, ata, termo de aceite, relatório final |
| **Bloqueia** | Custo 🔴 ou risco 🔴 · "ok verbal" no lugar de evidência · encerramento sem revisão de benefício |

É o agente que dá **asseguração independente por arquitetura** (manual 01, §8).

---

## 12. `prumo-resolucao` — descobrir qual é o problema

| | |
|---|---|
| **Faz** | Enquadra e reenquadra, evidencia por observação direta, separa sintoma de causa, desenha a intervenção com premissas explícitas |
| **Não faz** | Não estima solução que ninguém provou ser a resposta |
| **Aciona-se** | Algo deu errado · ninguém concorda sobre o problema · **pedido chega com solução embutida** |
| **Produz** | `DIA-xxx` |
| **Bloqueia** | Intervenção mais cara que o problema |

**A regra:** nunca pule do sintoma à solução. Boa parte do retrabalho de projeto vem de resolver
com competência o problema errado.

---

## 13. Quem chama quem

```
orquestrador ──► qualquer um

iniciacao   ──► riscos ──► custos ──► gates          (Abertura · Assunção)
custos      ──► riscos ──► gates                     (Pedido fora da base)
qualificacao ─► planejamento ─► custos ─► riscos ─► gates   (Qualificação)
controle    ──► custos ──► riscos ──► curador ──► gates     (Ciclo)
resolucao   ──► riscos ──► custos ──► controle              (Incidente)
gates       ──► custos ──► curador                          (Encerramento)

curador     ◄── todos, sempre que houver algo a publicar
```

**Nenhum agente chama `prumo-gates` para validar a si mesmo** — o orquestrador é que o aciona, ao
fim do rito.

---

## 14. Tabela de decisão rápida

| Se a frase que chegou é… | Acione |
|---|---|
| "temos uma demanda nova" | `iniciacao` |
| "estamos prontos para desenvolver?" | `qualificacao` |
| "monta o cronograma / a EAP" | `planejamento` |
| "cabe no budget?" · "só mais essa tela" | `custos` |
| "quais são os riscos?" · "o risco aconteceu" | `riscos` |
| "como estamos?" · "quando fica pronto?" | `controle` |
| "podemos avançar?" · "aceita a entrega?" | `gates` |
| "está dando errado e não sabemos por quê" | `resolucao` |
| "onde está o documento X?" · "organiza isso" | `curador` |
| "assumi um projeto que já está rodando" | `orquestrador` (rito de Assunção) |
| qualquer dúvida sobre qual acionar | `orquestrador` |
