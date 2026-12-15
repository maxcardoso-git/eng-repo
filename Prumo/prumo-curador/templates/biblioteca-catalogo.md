# Catálogo da Biblioteca — [Projeto]

> Índice mestre do acervo do projeto. **Atualizado no mesmo ato em que um artefato é gerado** —
> nunca "depois". Artefato sem linha aqui não existe para efeito de governança.
> Regras completas: `comum/biblioteca-do-projeto.md`.

| Campo | Valor |
|---|---|
| Projeto | [Nome] |
| Raiz da biblioteca | `./biblioteca-<slug>/` |
| Curador (GP) | [Nome] |
| Criada em | [AAAA-MM-DD] |
| Última atualização | [AAAA-MM-DD] |
| Total de artefatos vigentes | [N] |
| Última varredura de saúde | [AAAA-MM-DD — gate G_] |

---

## 1. Registro geral (artefatos vigentes)

| ID | Documento | Tema | v | Data de inclusão | Motivador | Caminho | Documentos-base (ID v) | Gate | Estado | Class. |
|---|---|---|---|---|---|---|---|---|---|---|
| INI-001 | Termo de abertura | 01-iniciacao | v2 | 2026-09-12 | Decisão DEC-03 (ajuste de escopo contratual) | `01-iniciacao/2026-09-12_termo-abertura_v2.md` | FON-001 v1 (contrato) | G0 | Aprovado | Confidencial — cliente |
| | | | | | | | | | | |

**Estados:** `Rascunho` · `Em revisão` · `Aprovado` · `Superado` (ver §2) · `Arquivado`
**Classificação:** `Interno` · `Confidencial — cliente` · `Restrito`

<!-- Ordene por tema e, dentro do tema, por ID. Um artefato = uma linha, sempre a versão vigente. -->

---

## 2. Versões superadas (nada é apagado)

| ID | v | Data de inclusão | Superada em | Substituída por | Motivo da substituição | Caminho |
|---|---|---|---|---|---|---|
| INI-001 | v1 | 2026-08-20 | 2026-09-12 | INI-001 v2 | Escopo contratual alterado pelo aditivo AQU-002 | `01-iniciacao/2026-08-20_termo-abertura_v1.md` |
| | | | | | | |

> O arquivo superado **permanece onde está**. Atas e e-mails antigos que o citam continuam
> resolvendo. Quem diz qual é a versão vigente é a §1, não a pasta.

---

## 3. Mapa de linhagem

### 3.1 Árvore (o que se apoia em quê)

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

### 3.2 Dependências para a frente — *o que quebra se este mudar*

| ID | Deu origem a | Última verificação de impacto |
|---|---|---|
| PLA-002 v2 | CUS-004 v3, PLA-005 v2 | 2026-11-03 |
| | | |

> **Ritual obrigatório ao publicar uma nova versão:** percorra esta coluna e classifique cada
> derivado em `continua válido` / `precisa de revisão` / `obsoleto`. O que precisar de revisão vai
> para a §4. Sem esse passo, a biblioteca acumula documentos que se contradizem.

---

## 4. Pendências do acervo (a lacuna também é informação)

| # | O que falta ou precisa de revisão | Por que importa | Consequência de seguir sem | Gate afetado | Dono | Prazo |
|---|---|---|---|---|---|---|
| 1 | `04-custos` vazio | G1 não passa sem linha de base de custo | Nada de custo é controlável | G1 | | |
| 2 | CTL-009 derivado de CUS-004 v2 (superada) | Status reporta ENT desatualizado | Comitê decide sobre número velho | G3 | | |
| 3 | Contrato citado pelo cliente, não localizado | Mandato sem fonte | **Bloqueia** alçada e teto | GA | | |
| | | | | | | |

> **Em projeto assumido em operação, esta seção é o inventário do não-sabido** — o produto principal do
> gate GA. Item só sai daqui por reconstrução com fonte, ou por `[NÃO RECONSTITUÍVEL — decisão <GOV-xxx>]`,
> que só o patrocinador cria. Nunca por desistência silenciosa.

---

## 5. Saúde da biblioteca

Varredura conforme `comum/biblioteca-do-projeto.md` §9 — executar em todo G3.

| Verificação | Resultado | Itens |
|---|---|---|
| Arquivo na pasta sem linha no catálogo | [OK / N itens] | |
| Linha no catálogo sem arquivo no caminho | | |
| Documentos-base citando versão inexistente | | |
| Artefato vigente com base superada | | |
| Dois artefatos vigentes do mesmo tipo | | |
| Tema obrigatório vazio perto do gate | | |
| Fonte `FON` citada e ausente | | |
| Fonte declarada pelo cliente e nunca localizada | | |
| Itens `[NÃO RECONSTITUÍVEL]` sem decisão registrada | | |

**Conclusão da varredura:** [acervo confiável / com ressalvas / não confiável] — [se não confiável,
isso é ressalva no checklist do gate, não nota de rodapé]

---

## 6. Índice por tema

<!-- Atalho de navegação. Só os IDs; o detalhe está na §1. -->

| Tema | IDs vigentes | Qtd. |
|---|---|---|
| 01-iniciacao | | |
| 02-qualificacao | | |
| 03-planejamento | | |
| 04-custos | | |
| 05-riscos | | |
| 06-execucao-e-aceites | | |
| 07-controle-e-status | | |
| 08-governanca-e-decisoes | | |
| 09-aquisicoes | | |
| 10-encerramento | | |
| 11-diagnosticos | | |
| 99-fontes-externas | | |

---

### Nota de Tailoring

Projeto pequeno: §1, §2 e §4 bastam — a linhagem cabe na coluna "Documentos-base" da §1 e a §3.1
pode ser omitida enquanto o acervo tiver menos de ~15 artefatos. **Nunca dispense** a §1 (registro)
nem a coluna de documentos-base: são elas que transformam pasta em biblioteca. A §5 só faz sentido
a partir do momento em que mais de uma pessoa alimenta o acervo.
