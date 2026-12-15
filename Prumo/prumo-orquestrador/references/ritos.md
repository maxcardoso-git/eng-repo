# Ritos — as sequências do escritório

> Um **rito** é uma sequência curta e nomeada de agentes, disparada por um evento de governança e
> encerrada em um portão humano. Não existe "o pipeline" do escritório: existem sete ritos, e a
> maior parte dos acionamentos não usa nenhum deles — usa um agente só.
>
> **Quando NÃO usar rito:** o pedido cabe em um agente. "Qual o IDC do período?" é `prumo-custos`
> e devolve. Rodar cinco agentes para isso é cerimônia, e cerimônia é o que faz um escritório
> perder credibilidade.

---

## Mapa dos ritos no ciclo de vida

```
   ABERTURA          QUALIFICAÇÃO        ── execução ──         ENCERRAMENTO
  ┌──────────┐      ┌────────────┐                            ┌────────────┐
  │ curador  │      │qualificação│      ┌──────────────┐      │   gates    │
  │iniciação │      │planejamento│      │ CICLO DE     │      │   custos   │
  │ riscos   │  →   │  custos    │  →   │ CONTROLE     │  →   │  curador   │
  │ custos   │      │  riscos    │      │ (a cada      │      └────────────┘
  │  gates   │      │  gates     │      │  cadência)   │            │
  └────┬─────┘      └─────┬──────┘      └──────┬───────┘            ▼
       ▼                  ▼                    ▼                   G4
      G0                 G1Q                  G3
                                               ▲
                          ┌────────────────────┴────────────────────┐
                          │                                         │
                 PEDIDO FORA DA BASE                          INCIDENTE
                 custos → riscos → gates                resolução → riscos
                          │                              → custos → controle
                          ▼                                         │
                    decisão CCB                                     ▼
                                                              encaminhamentos
```

```
   ASSUNÇÃO ──► GA ──┐   entrada lateral: projeto que JÁ está em operação.
  ┌──────────┐       │   Não tem posição fixa — desemboca onde o projeto está:
  │ curador  │       ├──► G1Q  se ainda há fase a autorizar
  │iniciação │       ├──► G3   se em execução com cadência
  │ riscos   │       ├──► G2   se entrega iminente
  │ custos   │       └──► G4   se perto do fim
  │  gates   │
  └──────────┘
```

Leitura do mapa: **Abertura e Qualificação acontecem uma vez**; **Assunção substitui a Abertura** quando o
projeto já está em curso — nunca as duas; o **Ciclo de controle** se repete na cadência acordada;
**Pedido fora da base** e **Incidente** são interrupções que entram por fora e desembocam no ciclo;
**Encerramento** fecha.

---

## 1. Abertura — do nada ao G0

**Gatilho:** projeto novo — início futuro e nenhum fato de execução localizado, inclusive com
contrato já assinado. Diretório sem `constituicao-projeto.md` **não basta** para escolher este rito:
a escolha entre Abertura e Assunção é por evidência (tabela em §2).

| # | Agente | Faz | Publica |
|---|---|---|---|
| 1 | `prumo-curador` | Cria a biblioteca; migra o que já existir solto | `CATALOGO.md`, `HISTORICO.md` |
| 2 | `prumo-iniciacao` | Mandato, alçada, visão, termo, stakeholders, kickoff | `INI-xxx` |
| 3 | `prumo-riscos` | Apetite, limite `T`, escalas derivadas, riscos iniciais | `RIS-xxx` |
| 4 | `prumo-custos` | Teto ou ordem de grandeza, três caixas de dinheiro | `CUS-xxx` |
| 5 | `prumo-gates` | Checklist G0 e recomendação | `GOV-xxx` |

**Produz também:** `constituicao-projeto.md` (Parte A mandato / Parte B calibração) e
`contexto-projeto.md`, a partir de `templates/constituicao-projeto.template.md` e
`templates/contexto-projeto.template.md` (na pasta deste agente). Só a Abertura e a Assunção os
geram.

**Ordem importa:** riscos **antes** de custos, porque a contingência do teto depende da exposição
dimensionada; e ambos **antes** do gate, porque G0 sem teto e sem riscos iniciais nomeados é
"vamos vendo".

**Portão:** G0 — recomendação de iniciar. Decide o patrocinador.

---

## 2. Assunção — do projeto em operação ao GA

**Gatilho:** o escritório vai assumir um projeto **que já está em curso**, sem constituição de projeto e
sem histórico reconstituível. O material típico é pouco: contrato, plano de ação, alguns e-mails.

> **A escolha entre Abertura e Assunção é por evidência, nunca por declaração.** Confira o diretório e
> procure um **fato de execução** com fonte: entrega em produção, time alocado com custo incorrido, aceite
> emitido ou aditivo assinado.
>
> | Evidência verificada | Rito |
> |---|---|
> | Início futuro, nenhum fato de execução | **Abertura** — inclusive com contrato já assinado |
> | Início passado **e** ao menos um fato de execução | **Assunção** |
> | Início passado, nenhum fato de execução localizado | Pergunta bloqueante; hipótese: **Abertura** |
> | A declaração do cliente contradiz a fonte | **Exponha a contradição, cite as duas e pergunte** |
>
> **Na dúvida entre as duas, Assunção.** Abrir um projeto que já corre produz termo de abertura datado de
> hoje para um projeto que começou antes — documento falso é pior que documento ausente (Art. 1).

| # | Agente | Faz | Publica |
|---|---|---|---|
| 1 | `prumo-curador` | Cria a biblioteca; cataloga as fontes verificadas; **inventário do não-sabido** | `CATALOGO.md`, `HISTORICO.md`, `FON-xxx` |
| 2 | `prumo-iniciacao` | **Mapa de operabilidade**; mandato vigente; alçada de hoje; **termo de assunção** | `INI-xxx` |
| 3 | `prumo-riscos` | Apetite, limite `T`, **riscos de herança** | `RIS-xxx` |
| 4 | `prumo-custos` | **Linha de base de partida**, com a declaração de corte | `CUS-xxx` |
| 5 | `prumo-gates` | Checklist GA e recomendação | `GOV-xxx` |

**Produz também:** `constituicao-projeto.md` (com **A.0 Marco de assunção**) e `contexto-projeto.md`.

**Ordem importa:** na Abertura o mandato vem primeiro porque não existe mais nada. Aqui existe um fato
bruto — o que está rodando — e o mandato é reconstruído **contra** esse fato, a partir das fontes vigentes
de hoje. Depois, riscos antes de custos e gates por último, pelas mesmas razões da Abertura.

**`prumo-controle` não entra na sequência:** ele não tem sobre o que operar antes do primeiro período
fechado pós-marco. Entra no Ciclo de controle, como sempre.

**Portão:** GA — recomendação de assumir. Decide o patrocinador, que também fixa a **data do marco**.

---

## 3. Qualificação — do kickoff ao G1Q

**Gatilho:** kickoff aprovado; alguém quer começar a desenvolver.

| # | Agente | Faz | Publica |
|---|---|---|---|
| 1 | `prumo-qualificacao` | Coordena specs, impactos, testes, rastreabilidade, DoR/DoD | `QLF-xxx` |
| 2 | `prumo-planejamento` | EAP, cronograma, RACI, comunicações; integra as linhas de base | `PLA-xxx` |
| 3 | `prumo-custos` | Linha de base de custo da fase de desenvolvimento | `CUS-xxx` |
| 4 | `prumo-riscos` | Reserva por nível de confiança; riscos do desenvolvimento | `RIS-xxx` |
| 5 | `prumo-gates` | Checklist G1Q, rastreabilidade sem órfãos, recomendação | `GOV-xxx` |

**Ordem importa:** planejamento antes de custos porque o VP por período tem de corresponder aos
pacotes do cronograma daquele período — a integração das três linhas de base é o produto real
desta etapa, não os três documentos separados.

**Portão:** G1Q — recomendação de autorizar desenvolvimento.

---

## 4. Pedido fora da base — o rito mais frequente

**Gatilho:** "só mais essa tela", feature pedida no refinamento, aceleração, escopo novo.

| # | Agente | Faz |
|---|---|---|
| 0 | *(condicional)* `prumo-resolucao` | Se o pedido vem com solução embutida, enquadra o problema antes |
| 1 | `prumo-custos` | Classifica: linha de base / contingência / mudança. Verde-amarelo-vermelho |
| 2 | `prumo-riscos` | Riscos criados pelo incremento; efeito na reserva |
| 3 | `prumo-gates` | Recomendação e alternativas |

**Este rito é curto de propósito.** Ele existe para que a resposta a "cabe?" chegue no mesmo dia,
com número e alternativa — e não para transformar cada pedido em projeto.

**Portão:** decisão de CCB ou patrocinador, registrada em ata nominal.

---

## 5. Ciclo de controle — a cadência

**Gatilho:** fim de período, comitê, pedido de status.

| # | Agente | Faz |
|---|---|---|
| 1 | `prumo-controle` | Dado de desempenho, mudanças, questões, previsibilidade |
| 2 | `prumo-custos` | IDC/IDP com maturidade declarada, ENT com fórmula, reservas vs. avanço |
| 3 | `prumo-riscos` | Reavaliação; materializados viram questão |
| 4 | `prumo-curador` | Varredura de saúde do acervo |
| 5 | `prumo-gates` | G3 e recomendação sobre novo desenvolvimento |

**Por que o curador entra aqui:** é o único momento recorrente do projeto. Se a varredura de saúde
não estiver amarrada à cadência, ela não acontece — e um acervo que ninguém verifica deixa de ser
confiável em poucas semanas.

**Portão:** G3.

---

## 6. Incidente — quando já deu errado

**Gatilho:** questão materializada, entrega reprovada, conflito de relatos, problema recorrente.

| # | Agente | Faz |
|---|---|---|
| 1 | `prumo-resolucao` | Enquadra, evidencia, decompõe causas, desenha a intervenção |
| 2 | `prumo-riscos` | Causa que pode piorar vira risco; a que já causa dano vira questão |
| 3 | `prumo-custos` | Custo do problema × custo da intervenção |
| 4 | `prumo-controle` | Mudança de linha de base, se houver; métrica de efeito no status |

**Não há gate próprio.** O incidente desemboca no ciclo de controle seguinte — mas gera
encaminhamentos com dono, prazo e **data de reavaliação** do efeito mensurável.

---

## 7. Encerramento — o G4

**Gatilho:** fim de fase ou de projeto.

| # | Agente | Faz |
|---|---|---|
| 1 | `prumo-gates` | Aceites formais, relatório final, **revisão de benefício**, lições |
| 2 | `prumo-custos` | Custo real vs. ONT, reservas não usadas, encerramento de contratos |
| 3 | `prumo-curador` | Varredura final, pendências encaminhadas, transferência do acervo |

**A revisão de benefício não é opcional.** O projeto não encerra sem comparar o resultado com o
business case — e, quando o benefício ainda não é medível, sem registrar **quem** mede, **quando**
e **com qual métrica**.

**Portão:** G4.

---

## Regras comuns a todos os ritos

1. **Anuncie o rito e onde vai parar** antes de começar.
2. **Uma etapa, um agente.** Não misture perfis.
3. **Passe IDs, não texto.** O handoff é o catálogo (`handoff.md`).
4. **Não peça autorização de rotina** entre etapas. Só para em insumo crítico ausente.
5. **Quem produziu não valida.** `prumo-gates` fecha os ritos justamente por não ter produzido.
6. **Ritos podem ser interrompidos**, nunca esquecidos: rito parado vira pendência do acervo, com
   dono e prazo.
7. **Tailoring vale para ritos também.** Projeto pequeno pode fundir etapas — mas nunca pular a
   etapa de riscos antes de um teto de custo, nem a de gates antes de uma decisão.
