# Biblioteca do Projeto — estrutura, catálogo e linhagem

> **Problema que este arquivo resolve.** Governança gera muito artefato. Sem um lugar único, com
> tema, data, motivo e origem, o acervo vira pasta com arquivos soltos: ninguém sabe qual é a
> versão vigente, por que aquele documento existe, nem o que quebra se ele mudar. A biblioteca é
> o **ativo de processo organizacional** do projeto — o que sobra depois que ele acaba.
>
> **Regra dura:** a skill **não gera artefato fora da biblioteca**, e **nenhum artefato existe sem
> linha no catálogo**. Arquivo sem registro é arquivo perdido.

---

## 1. Localizar ou criar a biblioteca (toda invocação)

1. Procure `CATALOGO.md` a partir do diretório de trabalho (`**/CATALOGO.md`). Achou: **essa é a
   biblioteca**, não crie outra.
2. Não achou, mas existem artefatos soltos: execute a **migração** (§8) antes de gerar qualquer
   coisa nova.
3. Não achou nada: crie a estrutura (§2), com `CATALOGO.md` e `HISTORICO.md` a partir dos
   templates `biblioteca-catalogo.md` e `biblioteca-historico.md`.

Uma biblioteca por projeto. Programa com vários projetos: uma por projeto + uma do programa, e o
catálogo do programa referencia os dos componentes.

---

## 2. Estrutura

```
biblioteca-<slug-do-projeto>/
├── CATALOGO.md                    ← índice mestre; a porta de entrada
├── HISTORICO.md                   ← log cronológico, somente acréscimo
├── 01-iniciacao/                  termo, business case, visão, kickoff
├── 02-qualificacao/               espec. funcional, técnica, impactos, testes, pacote G1Q
├── 03-planejamento/               PGP, EAP, cronograma, RACI, comunicações, premissas
├── 04-custos/                     plano de custos, linha de base, EVM por período
├── 05-riscos/                     plano, registro, matriz P×I, análises quantitativas
├── 06-execucao-e-aceites/         entregas, evidências, termos de aceite
├── 07-controle-e-status/          status, log de mudanças, questões, medições
├── 08-governanca-e-decisoes/      atas, registros de decisão, checklists de gate
├── 09-aquisicoes/                 contratos, fazer-ou-comprar, aditivos, pleitos
├── 10-encerramento/               relatório final, lições, handover, benefício
├── 11-diagnosticos/               diagnósticos de problema (DIY 07/08/09/10)
└── 99-fontes-externas/            o que recebemos e não produzimos (§7)
```

Crie a pasta do tema **quando o primeiro documento dele nascer** — pasta vazia é ruído.

### Prefixo de ID por tema

| Tema | Prefixo | Tema | Prefixo |
|---|---|---|---|
| 01-iniciacao | `INI` | 06-execucao-e-aceites | `EXE` |
| 02-qualificacao | `QLF` | 07-controle-e-status | `CTL` |
| 03-planejamento | `PLA` | 08-governanca-e-decisoes | `GOV` |
| 04-custos | `CUS` | 09-aquisicoes | `AQU` |
| 05-riscos | `RIS` | 10-encerramento | `ENC` |
| | | 11-diagnosticos | `DIA` |
| | | 99-fontes-externas | `FON` |

ID = `<PREFIXO>-<sequencial de 3 dígitos>`, ex.: `CUS-004`. **O ID é do artefato, não da versão** —
a v1 e a v3 da linha de base de custo são o mesmo `CUS-004`.

---

## 3. Nome de arquivo — a data está no nome

```
AAAA-MM-DD_<tipo>_v<N>.md
```

Exemplos: `2026-09-10_kickoff_v1.md` · `2026-11-03_linha-base-custos_v3.md` ·
`2026-09-15_ata-comite-gate-g1_v1.md`

- A data é **a de inclusão daquela versão na biblioteca**, não a data do evento. Ata de uma reunião
  de 08/09 catalogada em 10/09 usa `2026-09-10` no nome e registra `Data do evento: 2026-09-08` no
  cabeçalho.
- **Versões são imutáveis e convivem.** A v2 não sobrescreve a v1: nasce como arquivo novo, com sua
  própria data. A v1 permanece onde está — links antigos, atas e e-mails que a citam continuam
  válidos. Quem diz qual é a vigente é o catálogo.
- Use ISO (`AAAA-MM-DD`) sempre. Ordena sozinho e não gera ambiguidade dia/mês.

---

## 4. Cabeçalho de proveniência (obrigatório em todo artefato gerado)

Vai no topo do arquivo, **antes** do título. É o espelho da linha do catálogo — se o catálogo se
perder, ele pode ser reconstruído a partir destes cabeçalhos.

```markdown
<!-- BIBLIOTECA -->
| Campo | Valor |
|---|---|
| **ID** | CUS-004 |
| **Documento** | Linha de base de custos e EVM |
| **Tema** | 04-custos |
| **Versão** | v3 |
| **Data de inclusão** | 2026-11-03 |
| **Motivador** | Mudança M-07 aprovada (replanejamento da release de novembro) |
| **Documentos-base** | PLA-002 v2 (EAP), RIS-001 v4 (registro de riscos), GOV-011 v1 (ata CCB 2026-10-28) |
| **Substitui** | CUS-004 v2 (2026-08-01) |
| **Gate** | G3 |
| **Autor / Aprovador** | [nome] / [nome] |
| **Classificação** | Confidencial — cliente |
<!-- /BIBLIOTECA -->
```

**Documentos-base é o campo que dá valor à biblioteca.** Ele responde: *por que este documento
existe e em cima do que ele foi construído?* Cite **ID + versão** — "a EAP" não serve, porque a EAP
mudou três vezes. Se a base for externa (contrato, e-mail do cliente), catalogue-a em
`99-fontes-externas/` primeiro e cite o `FON-xxx` (§7).

Documento sem base declarada só é legítimo na raiz da árvore (termo de abertura, visão). Em
qualquer outro caso, base vazia é achado: significa que o artefato não é rastreável.

---

## 5. Catálogo (`CATALOGO.md`)

Índice mestre, sempre atualizado **no mesmo ato** em que o artefato é gerado — nunca "depois".
Estrutura completa em `prumo-curador/templates/biblioteca-catalogo.md`. Contém:

1. **Registro geral** — uma linha por artefato vigente: ID, documento, tema, versão, data,
   motivador, caminho, documentos-base, gate, estado, classificação.
2. **Versões superadas** — o que foi substituído, por quê e por qual versão. Nada é apagado.
3. **Mapa de linhagem** — quem deu base a quem, nos dois sentidos (§6).
4. **Pendências do acervo** — o que deveria existir e não existe (a lacuna também é informação).
5. **Saúde da biblioteca** — órfãos, artefatos vencidos, base quebrada (§9).

### Taxonomia de motivador (use uma destas, com o identificador)

| Motivador | Exemplo |
|---|---|
| `Gate` | Preparação do G1Q |
| `Cadência` | Status quinzenal do período 2026-10-16 a 10-31 |
| `Mudança` | M-07 aprovada no CCB |
| `Risco` | Resposta a R-07 (mitigação por spike) |
| `Questão` | Q-03 materializada |
| `Decisão` | DEC-14 do comitê de 2026-09-15 |
| `Solicitação` | Pedido do patrocinador em 2026-10-02 |
| `Exigência contratual` | Cláusula 8.2 — relatório mensal |
| `Achado de auditoria` | Gap identificado na matriz de aderência |

"Motivador: atualização" não é motivador. Diga **o que aconteceu no mundo** que obrigou o
documento a existir ou a mudar.

---

## 6. Linhagem — nos dois sentidos

O catálogo mantém as duas direções, porque elas respondem perguntas diferentes:

- **Documentos-base** (para trás): *em que este documento se apoia?* Responde "posso confiar
  nele?" e "de onde veio este número?".
- **Deu origem a** (para frente): *o que quebra se este documento mudar?* Responde a pergunta que
  aparece toda vez que uma linha de base muda e ninguém sabe o tamanho do estrago.

Quando um artefato ganha nova versão, **percorra a coluna "deu origem a"** e avalie cada derivado:
continua válido, precisa de revisão ou está obsoleto? O resultado vira linha em "Pendências do
acervo". É esta varredura que impede a biblioteca de virar um museu de documentos que se
contradizem.

Representação sugerida no catálogo (texto, para não depender de ferramenta):

```
INI-001 termo v2
└── PLA-002 EAP v2
    ├── CUS-004 linha de base de custos v3
    │   └── CTL-009 status 2026-11-15 v1
    └── PLA-005 linha de base de cronograma v2
        └── CUS-004 linha de base de custos v3   (base compartilhada)
```

---

## 7. Fontes externas (`99-fontes-externas/`)

A skill exige "fato só com fonte". A fonte precisa **existir na biblioteca** ou ser localizável a
partir dela — senão a exigência é decorativa.

Catalogue como `FON-xxx` tudo que o projeto **recebe**: contrato e aditivos, e-mails que decidem
escopo, atas de terceiros, políticas do cliente, normas, relatórios de fornecedor.

- Se o documento pode ser guardado, guarde-o na pasta.
- Se não pode (sistema do cliente, repositório restrito), catalogue um **ponteiro**: onde está,
  quem dá acesso, data de consulta e um resumo do que ele determina.
- Registre a **precedência** da fonte (Art. 1 da `CONSTITUICAO.md`): contrato > ata assinada > plano > e-mail >
  dado de sistema > verbal. Duas fontes em conflito viram questão, não escolha silenciosa.

---

## 8. Migração — quando já existem artefatos soltos

Não gere nada novo antes de organizar o que existe; caso contrário a biblioteca já nasce
incompleta e ninguém confia nela.

1. **Inventarie** os arquivos existentes, sem julgar.
2. **Classifique** por tema e atribua ID.
3. **Date:** use a data real de criação quando houver evidência (metadado, ata, e-mail); quando
   não houver, registre `[DATA INFERIDA — base: <fonte>]`. Nunca invente data exata.
4. **Reconstrua a linhagem** possível; o que não der, marque `[BASE NÃO RASTREADA]` — é achado, e
   um achado honesto vale mais que uma linhagem fabricada.
5. **Identifique duplicatas e versões concorrentes.** Duas linhas de base de custo vivas é
   rebaseline silencioso: escolha a vigente com o patrocinador e registre a decisão.
6. **Catalogue** e só então gere artefato novo.

---

## 9. Saúde da biblioteca (revisar em todo G3)

| Verificação | O que indica |
|---|---|
| Artefato na pasta sem linha no catálogo | Acervo furado — o catálogo deixou de ser confiável |
| Linha no catálogo sem arquivo no caminho | Link quebrado; documento movido ou perdido |
| Documentos-base citando versão que não existe | Linhagem fabricada ou versão apagada |
| Artefato vigente cuja base foi superada | Documento derivado de informação velha — revisar |
| Dois artefatos vigentes do mesmo tipo | Duplicidade; um deles precisa ser marcado como superado |
| Tema obrigatório vazio perto do gate | Lacuna de governança (ex.: G1 sem nada em `04-custos`) |
| `FON` citado como fonte e ausente | "Fato com fonte" que não tem fonte |
| Fonte declarada por alguém e nunca localizada | Bloqueio ativo — o que depende dela segue travado |
| `[NÃO RECONSTITUÍVEL]` sem decisão `GOV` registrada | Pendência encerrada por desistência, não por decisão |

Resultado da varredura vai para "Saúde da biblioteca" no catálogo e, se material, vira ressalva no
checklist do gate.

---

## 10. Erros que esta estrutura existe para evitar

- Gerar o mesmo artefato duas vezes porque ninguém achou o primeiro.
- Atualizar uma linha de base e não saber quais documentos dependiam dela.
- Um número em um relatório que ninguém consegue rastrear até a origem.
- Documento sem data, discutido meses depois como se fosse atual.
- Fim de projeto sem acervo: lições, contratos e decisões dispersos em e-mail e chat.
- Auditoria pedindo "mostre a decisão que autorizou isso" e a resposta ser uma busca no histórico
  de mensagens.
