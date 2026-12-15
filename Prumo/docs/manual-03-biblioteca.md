# Manual 03 — A biblioteca do projeto

> A peça que transforma dez agentes em um escritório. Este manual explica **por que ela existe**,
> como está organizada e por que a linhagem é o campo mais valioso do catálogo.
>
> Especificação operacional completa: `comum/biblioteca-do-projeto.md`.

---

## 1. O problema

Governança gera muito artefato. Sem um lugar único, com tema, data, motivo e origem, o acervo vira
pasta com arquivos soltos, e cinco perguntas ficam sem resposta:

```
   "qual versão vale?"          "por que este documento existe?"
              │                            │
              └────────────┬───────────────┘
                           ▼
                 PASTA COM ARQUIVOS SOLTOS
                           ▲
              ┌────────────┴───────────────┐
              │                            │
   "de onde veio este número?"   "o que quebra se eu mudar isto?"
                           │
                           ▼
              "quem aprovou isso, e quando?"
```

A biblioteca responde as cinco. É o **ativo de processo organizacional** do projeto — o que sobra
depois que ele acaba.

---

## 2. Duas funções, não uma

A biblioteca faz dois trabalhos que costumam ser confundidos:

| Função | Serve a | Sem ela |
|---|---|---|
| **Memória** | Pessoas, auditoria, o próximo projeto | Conhecimento morre no fim do contrato |
| **Barramento** | Os dez agentes, entre si | Agentes trabalham sobre versões diferentes da verdade |

A segunda é a que sustenta a arquitetura do framework. Agentes **não conversam**: publicam no
acervo e passam identificadores.

---

## 3. Estrutura

```
biblioteca-<slug>/
├── CATALOGO.md      ← índice mestre: a porta de entrada
├── HISTORICO.md     ← log cronológico, somente acréscimo
├── 01-iniciacao/          termo, business case, visão, kickoff          INI
├── 02-qualificacao/       specs, impactos, testes, pacote G1Q           QLF
├── 03-planejamento/       PGP, EAP, cronograma, RACI, comunicações      PLA
├── 04-custos/             plano, linha de base, EVM por período         CUS
├── 05-riscos/             plano, registro, matriz, quantificação        RIS
├── 06-execucao-e-aceites/ entregas, evidências, termos de aceite        EXE
├── 07-controle-e-status/  status, mudanças, questões, medições          CTL
├── 08-governanca-e-decisoes/ atas, decisões, checklists de gate         GOV
├── 09-aquisicoes/         contratos, TCO, aditivos, pleitos             AQU
├── 10-encerramento/       relatório final, lições, handover, benefício  ENC
├── 11-diagnosticos/       diagnósticos de problema                      DIA
└── 99-fontes-externas/    o que recebemos e não produzimos              FON
```

Pasta de tema nasce **quando o primeiro documento dele nasce** — pasta vazia é ruído.

**`99-fontes-externas` merece atenção.** O Art. 1 exige fonte para todo fato. Se a fonte não está
na biblioteca nem é localizável a partir dela, a exigência é decorativa. Contrato, e-mail que
decide escopo, ata de terceiro, política do cliente: tudo entra como `FON-xxx` — o documento, ou
um **ponteiro** com onde está, quem dá acesso, data de consulta e o que ele determina.

---

## 4. A data está no nome, e as versões convivem

```
AAAA-MM-DD_<tipo>_v<N>.md        2026-11-03_linha-base-custos_v3.md
```

A data é a **de inclusão daquela versão na biblioteca** — não a do evento. Ata de reunião de 08/09
catalogada em 10/09 usa `2026-09-10` no nome e registra a data do evento no cabeçalho.

**Versões são imutáveis e convivem.** A v2 não sobrescreve a v1: nasce como arquivo novo, e a v1
permanece onde está.

> **Por que assim.** Atas, e-mails e decisões antigas citam a v1. Se ela for sobrescrita, todas
> essas referências passam a apontar para um texto que não é o que foi discutido — e a auditoria
> perde o rastro exatamente onde mais precisa dele. Quem diz qual é a vigente é o catálogo, não a
> pasta.

---

## 5. O cabeçalho de proveniência

Todo artefato carrega, antes do título, um bloco com: ID · documento · tema · versão · **data de
inclusão** · **motivador** · **documentos-base (ID + versão)** · substitui · gate · autor e
aprovador · classificação.

É o **espelho da linha do catálogo**: se o catálogo se perder, ele pode ser reconstruído a partir
dos cabeçalhos. Redundância deliberada, porque índice único é ponto único de falha.

**Motivador não é "atualização".** É o que aconteceu no mundo que obrigou o documento a existir ou
mudar: `Gate G1Q` · `Mudança M-07` · `Decisão DEC-14` · `Risco R-07` · `Cadência quinzenal` ·
`Exigência contratual cláusula 8.2` · `Achado de auditoria`.

---

## 6. Linhagem — o campo que dá valor ao acervo

O catálogo mantém as duas direções, porque respondem perguntas diferentes:

```
        ┌── documentos-base (para trás) ──┐
        │  "em que este se apoia?"        │
        │  → posso confiar nele?          │
        │  → de onde veio este número?    │
        ▼                                 │
   ┌─────────────┐                        │
   │  ARTEFATO   │────────────────────────┘
   └─────────────┘
        │
        └── deu origem a (para frente) ───┐
           "o que quebra se este mudar?"  │
           → aparece toda vez que uma     │
             linha de base muda           │
```

**O ritual que quase todo mundo pula.** Ao publicar uma versão nova, percorra a coluna "deu origem
a" e classifique cada derivado: `continua válido` / `precisa de revisão` / `obsoleto`. O que
precisar de revisão vira pendência do acervo.

Sem esse passo, em poucas semanas há dois documentos vigentes que se contradizem, e ninguém sabe
qual vale. É a forma mais silenciosa de um acervo morrer.

Exemplo de árvore, mantida em texto para não depender de ferramenta:

```
FON-001 contrato v1
└── INI-001 termo v2
    ├── PLA-002 EAP v2
    │   ├── CUS-004 linha de base de custos v3
    │   │   └── CTL-009 status 2026-11-15 v1
    │   └── PLA-005 linha de base de cronograma v2
    └── RIS-001 registro de riscos v4
        └── CUS-004 linha de base de custos v3   (base compartilhada)
```

---

## 7. Catálogo e histórico — a diferença

| | `CATALOGO.md` | `HISTORICO.md` |
|---|---|---|
| Responde | **O que existe hoje** | **O que aconteceu, quando e por quê** |
| Forma | Índice; uma linha por artefato vigente | Log cronológico, somente acréscimo |
| Correção | Edita-se a linha | **Nunca se edita**: acrescenta-se evento `CORRIGIDO` |
| Usado por | Agentes, a cada leitura | Auditoria, retomada, lições |

O histórico é o que responde "mostre a decisão que autorizou isto" sem uma busca no chat.

---

## 8. Migração — quando já existem artefatos soltos

Não gere nada novo antes de organizar o que existe: biblioteca que nasce incompleta não ganha
confiança depois.

```
inventariar  →  classificar por tema e dar ID  →  datar  →  reconstruir linhagem
                                                    │              │
                                        sem evidência?      não deu?
                                                    ▼              ▼
                                    [DATA INFERIDA — base: X]  [BASE NÃO RASTREADA]
                                                    │              │
                                                    └──────┬───────┘
                                                           ▼
                                    resolver duplicatas  →  catalogar  →  liberar o novo
```

Marcações honestas valem mais que tabela bonita (Art. 9). **Duas linhas de base vivas é rebaseline
silencioso**: a vigente se decide com o patrocinador, e a decisão fica registrada.

---

## 9. Saúde do acervo — a varredura

Executada em todo ciclo de controle. Nove verificações:

| Verificação | O que indica |
|---|---|
| Arquivo na pasta sem linha no catálogo | Acervo furado |
| Linha no catálogo sem arquivo no caminho | Link quebrado |
| `Documentos-base` citando versão inexistente | Linhagem fabricada |
| Artefato vigente com base superada | Derivado de informação velha |
| Dois artefatos vigentes do mesmo tipo | Duplicidade |
| Tema obrigatório vazio perto do gate | Lacuna de governança |
| `FON` citado como fonte e ausente | "Fato com fonte" sem fonte |
| Fonte declarada por alguém e nunca localizada | Bloqueio ativo — o que depende dela segue travado |
| `[NÃO RECONSTITUÍVEL]` sem decisão `GOV` registrada | Pendência encerrada por desistência, não por decisão |

Conclusão: **acervo confiável / com ressalvas / não confiável**. Não confiável é ressalva de gate.

> **Por que a varredura está amarrada à cadência.** É o único momento recorrente do projeto. Se
> ela não estiver presa a um rito que acontece de qualquer jeito, não acontece — e um acervo que
> ninguém verifica deixa de ser confiável em poucas semanas.

---

## 10. Encerramento do acervo

No G4: todo artefato aprovado ou explicitamente arquivado · pendências encaminhadas · fontes
externas de **acesso perecível** transcritas (o acesso ao sistema do cliente sobrevive ao fim do
contrato?) · biblioteca transferida ao destino combinado, com o catálogo como porta de entrada ·
lições sobre o próprio acervo — o que faltou catalogar e custou caro.
