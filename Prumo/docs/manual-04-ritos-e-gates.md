# Manual 04 — Ritos, gates e portões humanos

> Como o escritório se move no tempo. Este manual explica **por que existem sete ritos e não um
> pipeline**, o que cada gate pergunta e onde exatamente o humano decide.

---

## 1. Rito não é pipeline

Um pipeline pressupõe ordem natural entre as etapas. Governança não tem essa ordem: os
acionamentos são eventos independentes. Por isso o escritório tem **roteamento por evento** e
apenas sete **ritos** — sequências curtas, usadas só quando o evento exige mais de um agente.

```
                              EVENTO
                                │
                  ┌─────────────┴─────────────┐
                  ▼                           ▼
         cabe em UM agente          exige SEQUÊNCIA
                  │                           │
                  ▼                           ▼
            roteia e devolve                RITO
         (a maioria dos casos)        (sete, abaixo)
```

**A maioria dos acionamentos não usa rito.** "Qual o IDC do período?" é `prumo-custos` e devolve.
Rodar cinco agentes para isso é cerimônia — e cerimônia é o que faz um escritório perder
credibilidade mais rápido que erro técnico.

---

## 2. Os sete ritos no ciclo de vida

```
   ABERTURA          QUALIFICAÇÃO        ── execução ──         ENCERRAMENTO
  ┌──────────┐      ┌────────────┐                            ┌────────────┐
  │ curador  │      │qualificação│      ┌──────────────┐      │   gates    │
  │iniciação │      │planejamento│      │   CICLO DE   │      │   custos   │
  │ riscos   │  →   │  custos    │  →   │   CONTROLE   │  →   │  curador   │
  │ custos   │      │  riscos    │      │ (repete na   │      └─────┬──────┘
  │  gates   │      │  gates     │      │  cadência)   │            │
  └────┬─────┘      └─────┬──────┘      └──────┬───────┘            ▼
       ▼                  ▼                    ▼                   G4
      G0                 G1Q                  G3
                                               ▲
                          ┌────────────────────┴────────────────────┐
                 PEDIDO FORA DA BASE                          INCIDENTE
                 custos → riscos → gates                resolução → riscos
                          │                              → custos → controle
                          ▼                                         │
                    decisão CCB                                     ▼
                                                              encaminhamentos
```

```
   ASSUNÇÃO ──► GA ──┐  entrada lateral: o projeto JÁ está em operação.
  ┌──────────┐       ├──► G1Q  se ainda há fase a autorizar
  │ curador  │       ├──► G3   se em execução com cadência
  │iniciação │       ├──► G2   se entrega iminente
  │ riscos   │       └──► G4   se perto do fim
  │ custos   │
  │  gates   │
  └──────────┘
```

**Abertura e Qualificação acontecem uma vez.** A **Assunção substitui a Abertura** quando o projeto já
está em curso — nunca as duas. O **Ciclo de controle** se repete na cadência. **Pedido fora da base** e
**Incidente** entram por fora e desembocam no ciclo. **Encerramento** fecha.

Detalhe etapa a etapa: `prumo-orquestrador/references/ritos.md`.

---

## 3. Ordens que não são arbitrárias

Duas sequências merecem explicação, porque a ordem carrega a lógica:

**Abertura: riscos antes de custos.** A contingência do teto depende da exposição dimensionada.
Definir o teto primeiro e "encaixar" os riscos depois produz reserva que é sobra de conta, não
resposta a incerteza.

**Qualificação: planejamento antes de custos.** O VP de cada período tem de corresponder aos
pacotes do cronograma daquele período. Sem a decomposição e o tempo, a linha de base de custo não
é medível — é um número total sem distribuição.

Em ambos, **gates por último**, sempre: quem produz não valida.

---

## 4. Os sete gates

| Gate | Pergunta | Bloqueia se faltar |
|---|---|---|
| **GA** | Podemos assumir, e com o quê exatamente? | Marco datado, mandato vigente, mapa de operabilidade, linha de base de partida, **inventário do não-sabido** |
| **G0** | Podemos iniciar? | Autorização, **alçada registrada**, objetivos, restrições, teto, biblioteca criada |
| **G1** | O plano da qualificação se sustenta? | Custo-teto, riscos com limite `T`, **limiares calibrados**, times com nome |
| **G1Q** | Podemos desenvolver? | Rastreabilidade sem órfãos, specs com autor externo, linha de base proposta |
| **G2** | A entrega pode ser aceita? | Verificação, critérios cumpridos, **aceite formal**, custo do incremento |
| **G3** | Seguimos como estamos? | Dado real, IDC/IDP com maturidade, ENT com fórmula, reservas, saúde do acervo |
| **G4** | Podemos encerrar? | Aceites, custo real, **revisão de benefício**, residual com dono, lições, acervo transferido |

> **GA é gate lateral:** não tem posição fixa no ciclo, e desemboca onde o projeto estiver. Existe
> separado justamente para **não tocar no G0** — se o projeto assumido passasse pelo G0, seis dos oito
> itens seriam "não rastreável" e o G0 passaria a aprovar com ressalvas sempre, perdendo o valor para os
> projetos que nascem certos.

> **Origem do modelo.** GA, G0–G4 e G1Q são **padrão deste framework**, derivados dos grupos de
> processo do PMBOK 6 e dos domínios do PMBOK 7. **O PMI não define este conjunto de gates.**
> Ao apresentar a um PMO cliente, diga isso — apresentar como exigência do PMI é insustentável em
> auditoria e derruba a credibilidade do resto.

---

## 5. A cadeia de aceite

Erro comum é ancorar o aceite no processo errado. A cadeia correta:

```
[P6] 8.3 Controlar a Qualidade  →  entregas VERIFICADAS
                                          │
                                          ▼
[P6] 5.5 Validar o Escopo       →  entregas ACEITAS
```

`8.2 Gerenciar a Qualidade` é garantia de **processo**, não verificação de entrega. Entrega que
não passou por 8.3 não vai para validação: aceitar sem verificar transfere o defeito para
produção com uma assinatura por cima.

---

## 6. Portão humano: onde exatamente você decide

O escritório **recomenda; quem tem alçada decide** (Art. 2). Os gates *são* os portões: cada rito
termina apresentando uma recomendação e **para**.

```
   ┌───────────────── dentro do rito ─────────────────┐
   │  agente → agente → agente        sem pausa       │
   │            ▲                                     │
   │            │ só interrompe: insumo crítico ausente
   └────────────┼─────────────────────────────────────┘
                ▼
        ┌───────────────┐
        │     GATE      │  recomendação + alternativas
        └───────┬───────┘
                ▼
        ┌───────────────┐
        │  VOCÊ DECIDE  │  registrado com nome, data e risco aceito
        └───────────────┘
```

**Perguntar "posso chamar o agente de riscos agora?" no meio de um rito quebra o contrato.** Não é
diligência: é transferir para você o trabalho de coordenar.

### O que interrompe e o que não interrompe

| Situação | Símbolo | O que acontece |
|---|---|---|
| Etapa concluída | ✅ | Próxima, sem pausa |
| Ressalva menor | ⚠️ | Segue; entra no relatório do rito |
| Custo ou risco vermelho | 🔴 | **Segue até o gate** — mas a recomendação já nasce bloqueada |
| Insumo crítico ausente | ❌ | **Para**; entrega a moldura e nomeia a lacuna com dono e prazo |

Note a diferença entre 🔴 e ❌: **má notícia não interrompe o rito** — ela muda o veredito. O que
interrompe é falta de insumo. Um escritório que para de trabalhar quando o número é ruim deixa de
informar exatamente quando mais importa.

---

## 7. Decisão contrária à recomendação

É legítima e prevista. O protocolo:

1. Registre **quem** decidiu, **quando**, o **risco aceito** e a **reserva afetada**.
2. Não repita o argumento; não bloqueie a execução.
3. **Registrado, o assunto se encerra** — não volta no gate seguinte.

Esse fechamento é deliberado. Escritório que reabre a mesma discussão a cada comitê para de ser
ouvido, e aí perde também as discussões que importam.

---

## 8. Calibração: por que os números são defaults

Todo limiar do framework nasce **default** e é ratificado no **G1**, indo para a Parte B da
constituição do projeto.

| Parâmetro | Default |
|---|---|
| Limite de custo `T` | ±10% do ONT |
| IDC de atenção / bloqueio | 0,95 / 0,90 |
| Períodos para "sustentado" | 3 consecutivos |
| VA mínimo para IDC valer como bloqueio | 15–20% |
| Score de risco alto | ≥ 12 ou impacto de custo ≥ 4 |
| Nível de confiança da reserva | P80 |
| Riscos altos sem resposta que bloqueiam | ≥ 2 |
| Reserva consumida vs. avanço de VA | ≤ +15 p.p. |

Enquanto não houver calibração registrada, os defaults valem — **e o veredito precisa dizer que
são defaults**. Número apresentado como regra acordada quando é chute de framework é a forma mais
elegante de perder uma discussão técnica.

---

## 9. Asseguração independente

Todo gate registra um revisor independente: PMO, QA de projeto ou delegado do patrocinador. Sem
ele, o campo recebe `[SEM ASSEGURAÇÃO INDEPENDENTE]` — **ressalva do gate, não detalhe
administrativo**.

O framework já dá metade dessa independência por arquitetura, porque `prumo-gates` nunca produziu
o que avalia. A outra metade — um par humano — é do projeto.

---

## 10. Tailoring de ritos

Ritos também se ajustam. Projeto pequeno pode fundir etapas. Duas coisas **nunca** se pulam:

1. **A etapa de riscos antes de um teto de custo.** Teto sem exposição dimensionada é um número
   que ninguém consegue defender.
2. **A etapa de gate antes de uma decisão.** Decisão sem registro nominal não existe para efeito
   de auditoria.

Rito interrompido não desaparece: vira **pendência do acervo**, com dono, prazo e o ponto exato de
retomada.
