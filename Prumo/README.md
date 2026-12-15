# Prumo

Escritório de projetos empacotado como agentes de IA. Dez especialistas — iniciação,
qualificação, planejamento, custos, riscos, controle, gates, resolução de problemas e curadoria
de acervo — coordenados por um orquestrador dirigido por evento, sobre uma constituição de dez
artigos invioláveis e uma biblioteca de projeto que serve de memória e de barramento entre eles.

Governança PMI (princípios e domínios da 7ª edição, processos da 6ª) com disciplina de fonte,
método declarado e decisão rastreável.

> **Fio de prumo** é o instrumento que verifica se algo está no eixo. Não constrói a parede — diz
> se ela está torta antes de o andar de cima subir em cima dela.

> [!IMPORTANT]
> **Se você é a IA lendo este repositório:** pare aqui e leia [`AGENTS.md`](AGENTS.md). É o
> contrato de operação — o que carregar e em que ordem, como rotear a demanda, os ritos e a forma
> obrigatória da resposta. Vale igual em Claude Code, em Cursor ou em qualquer outra ferramenta.
> **Não improvise um jeito de ajudar.**

---

## O que ele faz

| | |
|---|---|
| **Entende antes de agir** | Separa pedido, necessidade e dor; declara suficiência 🟢🟡🔴 na primeira resposta |
| **Critica o que recebe** | Número sem fonte, data sem linha de base, premissa crítica tratada como nota |
| **Não inventa** | Falta de dado é achado; entrega a moldura com a lacuna nomeada, com dono e prazo |
| **Recomenda, não veta** | Quem tem alçada decide; a decisão fica registrada com nome |
| **Registra tudo** | Biblioteca catalogada, datada, com linhagem nos dois sentidos |
| **Audita separado** | O agente que emite o veredito nunca produziu o artefato que avalia |

## O que ele deliberadamente não faz

Escrever especificação funcional, técnica ou cenário de teste · decidir arquitetura · vetar o
patrocinador · priorizar backlog · inventar dado para completar documento.

---

## Novo na 1.2.0 — assumir projeto que já está em operação

Você herdou um projeto que corre há meses e tem pouco na mão: um contrato, um plano de ação, alguns
e-mails. O Prumo entra **sem inventar o passado** — e diz, na primeira resposta, o que dá e o que não dá
para gerenciar com o que existe.

- **Confere antes de acreditar.** Dizer que tem o contrato não é ter: ele localiza e lê o arquivo. O que
  você declarou e não está no diretório **bloqueia o que depende dele**, e é cobrado a cada ciclo.
- **Escolhe o caminho por evidência, não por declaração.** Contrato assinado com início futuro é projeto
  novo. A assunção exige um fato de execução com fonte — e, se o que você disser contradisser a fonte, ele
  mostra as duas coisas e pergunta.
- **Entrega o mapa do possível:** o que cada agente consegue fazer hoje, o inventário do que não foi
  possível reconstruir com dono e prazo, e uma linha de base para medir daqui para frente.
- **Projeto novo continua exatamente como está** — mesma Abertura, mesmo G0, mesmos artefatos.

Como usar, o que ele dá e o que não dá: [`docs/novidades-1.2.0.md`](docs/novidades-1.2.0.md).

---

## Independência

O Prumo é **autocontido e não depende de nenhum outro pacote**. Nenhum arquivo referencia caminho
fora da própria raiz; nenhuma instrução pressupõe outro framework instalado; e o conteúdo não é
sincronizado com nada — o Prumo é dono do que tem.

Pode ser instalado ao lado de outros frameworks: nomes de skill (`prumo-*`), de plugin, de
marketplace e dos artefatos gerados no projeto (`constituicao-projeto.md`, `contexto-projeto.md`,
`biblioteca-<slug>/`) são distintos **por construção**, e essa distinção é requisito, não acaso.

Rodar em duas ferramentas não abre exceção nisso: os adaptadores (`CLAUDE.md`, `.cursor/`) são do
próprio Prumo, gerados a partir dos `SKILL.md`, e não pressupõem nada instalado ao lado.

Verificável a qualquer momento — nove checagens, incluindo a de que a camada do Cursor está em dia
com os `SKILL.md` e a de que as duas cópias de cada template de bootstrap não divergiram:

```
.\verificar-independencia.ps1          # Windows
pwsh ./verificar-independencia.ps1     # macOS / Linux, PowerShell 7+
```

Detalhe e regras de manutenção: [manual 01, §10](docs/manual-01-framework.md).

---

## Onde ele roda

O método vive em um lugar só — `CONSTITUICAO.md`, `comum/` e os dez `SKILL.md`. Cada ferramenta
recebe um **adaptador fino**, que não carrega regra própria: só diz à IA o que ler e em que ordem.

```
                     CONSTITUICAO.md · comum/ · prumo-*/SKILL.md
                                  o método, fonte única
                                          ▲
                                          │
                                     AGENTS.md
                              contrato de operação, único
                                    ▲          ▲
                    ┌───────────────┘          └───────────────┐
              CLAUDE.md                                  .cursor/rules/
          .claude-plugin/                               .cursor/commands/
            Claude Code                                      Cursor
```

| Ferramenta | O que ela lê sozinha | Como invocar |
|---|---|---|
| **Claude Code** | `CLAUDE.md` → manda ler `AGENTS.md` | plugin instalado: `/prumo:prumo-custos` (nome qualificado pelo plugin). Sem plugin: peça direto, o `CLAUDE.md` já carregou o protocolo |
| **Cursor** | `.cursor/rules/prumo.mdc` (sempre ativo) + `AGENTS.md` | `/prumo` para a entrada geral, `/prumo-<agente>` para um perfil específico — ou peça em linguagem natural e a regra roteia |
| **Outra ferramenta** | `AGENTS.md`, se ela suportar o padrão | peça em linguagem natural; aponte para `AGENTS.md` se ela não carregar sozinha |

O que **não** muda entre elas: a constituição, o contrato de resposta, o roteamento, os ritos e a
biblioteca. O que muda é só o mecanismo de acionamento.

### Claude Code

**Plugin — recomendado.** Instala o framework inteiro: constituição, `comum/`, templates e os dez
agentes como skills.

```
/plugin marketplace add <caminho-local | URL git do repositório>
/plugin install prumo@prumo
```

**Sem plugin.** Abra a pasta do Prumo (ou um projeto que a contenha) como diretório de trabalho:
o `CLAUDE.md` da raiz é lido automaticamente e manda a IA seguir o `AGENTS.md`. Não há skills
para acionar por nome — a própria sessão assume o perfil do agente que o roteamento indicar.

### Cursor

Nada a instalar: a camada já está no repositório.

```
.cursor/rules/prumo.mdc            regra sempre ativa — o roteador
.cursor/rules/prumo-<agente>.mdc   uma por agente, anexada pela descrição
.cursor/commands/prumo.md          /prumo — entrada geral
.cursor/commands/prumo-<agente>.md /prumo-custos, /prumo-riscos, …
```

Abra a pasta do Prumo como workspace, ou coloque-a dentro do projeto do cliente. A regra sempre
ativa dispara em qualquer demanda de gerenciamento de projeto; os comandos servem para pular o
roteamento quando você já sabe qual perfil quer.

> Esses arquivos são **gerados** a partir dos `SKILL.md` — não os edite. Depois de mexer em
> qualquer `SKILL.md`, rode `.\sincronizar-cursor.ps1`. O verificador acusa se ficarem defasados.

### Upload de agente individual — suportado, com perda declarada

Em Claude chat / Desktop (Customize → Skills) é possível subir uma pasta `prumo-*` sozinha. O
agente funciona, apoiado no bloco **Núcleo** que cada um carrega — os dez artigos e a forma da
resposta —, mas perde `CONSTITUICAO.md` completa e todo o `comum/`. Nesse modo ele **declara na
abertura que opera em modo reduzido**. Para uso real de projeto, prefira o plugin.

### Primeiro uso em um projeto

```
Projeto novo         /prumo:prumo-orquestrador projeto novo: <nome>. Segue o briefing.
Projeto em operação  /prumo:prumo-orquestrador assumir projeto em operação: <nome>. Fontes em <caminho>.
```

No Cursor, troque `/prumo:prumo-orquestrador` por `/prumo`. No Claude Code sem plugin, peça em
linguagem natural — o `CLAUDE.md` já carregou o protocolo.

**Projeto novo:** roda o **rito de Abertura** — cria a biblioteca (ou migra o acervo existente), gera
`constituicao-projeto.md` e `contexto-projeto.md`, e conduz até o G0.

**Projeto já em operação:** roda o **rito de Assunção** — confere as fontes no diretório, publica o mapa
de operabilidade e o inventário do não-sabido, fixa a linha de base de partida e conduz até a **GA**. Ele
escolhe entre os dois olhando a evidência, não o que foi declarado.

> Os arquivos de projeto contêm dado de cliente. **Não os versione neste repositório** — já estão
> no `.gitignore`.

---

## Estrutura

```
prumo/
├── CONSTITUICAO.md                 10 artigos invioláveis — autoridade máxima
├── AGENTS.md                       contrato de operação para a IA — igual em toda ferramenta
├── README.md · CHANGELOG.md
├── CLAUDE.md                       adaptador Claude Code — aponta para AGENTS.md
├── .claude-plugin/                 plugin.json · marketplace.json
├── .cursor/                        adaptador Cursor — GERADO, não editar
│   ├── rules/prumo.mdc             regra sempre ativa: o roteador
│   ├── rules/prumo-<agente>.mdc    uma por agente, anexada pela descrição
│   └── commands/prumo*.md          /prumo e /prumo-<agente>
├── comum/                          conhecimento compartilhado por todos os agentes
│   ├── contrato-de-resposta.md     a interface: abertura, corpo, fecho
│   ├── biblioteca-do-projeto.md    o acervo — memória e barramento
│   ├── glossario-e-convencoes.md   siglas, [P6]/[P7], gates, limiares default
│   ├── checklist-de-entrega.md     revisão antes de liberar qualquer artefato
│   ├── governanca-sob-ritual-agil.md
│   ├── mapa-de-processos-pmbok6.md
│   └── exemplos-preenchidos.md     o padrão de qualidade aceito
├── docs/                           manuais 01–05 · novidades-1.2.0.md
├── sincronizar-cursor.ps1          regenera .cursor/ a partir dos SKILL.md
├── verificar-independencia.ps1     autocontenção e portabilidade (9 checagens)
├── templates/                      bootstrap de projeto (copiar para cada projeto)
│   ├── constituicao-projeto.template.md    mandato (A) + calibração (B)
│   └── contexto-projeto.template.md
├── prumo-orquestrador/             maestro — roteia por evento, conduz ritos
├── prumo-curador/                  acervo, catálogo, linhagem, saúde
├── prumo-iniciacao/                mandato, alçada, termo, kickoff
├── prumo-qualificacao/             specs, impactos, testes, rastreabilidade
├── prumo-planejamento/             EAP, cronograma, RACI, linhas de base
├── prumo-custos/                   EVM, linha de base, trade-off, contrato e pleito
├── prumo-riscos/                   apetite, P×I, EMV, reserva, questões
├── prumo-controle/                 status, mudanças, previsibilidade, aderência
├── prumo-gates/                    G0–G4, aceite, encerramento, benefício
└── prumo-resolucao/                enquadrar, evidenciar, decompor, mudar
```

Cada pasta `prumo-*` tem `SKILL.md` e, quando aplicável, `references/` e `templates/`.

---

## Arquitetura em uma imagem

```
   você ──► prumo-orquestrador ──┬──► um agente          (a maioria dos casos)
                                 └──► um rito            (quando exige sequência)
                                          │
   ┌──────────────────────────────────────┴─────────────────────────────────┐
   │  agentes NÃO conversam entre si — publicam no acervo e passam IDs      │
   └──────────────────────────────────────┬─────────────────────────────────┘
                                          ▼
                        CATALOGO.md  ·  HISTORICO.md
                     versão vigente · linhagem · pendências
```

Três decisões que definem o framework:

1. **Dirigido por evento, não por pipeline.** Governança não tem ordem natural entre
   acionamentos; forçar fases produz cerimônia.
2. **O catálogo é o barramento.** Estado vive em arquivo, não na conversa — o projeto é retomável
   por outra pessoa, ou um ano depois.
3. **Quem produz não valida.** A asseguração independente é arquitetural, não uma boa intenção.

---

## Os dez artigos

Fato só com fonte · recomenda ≠ decide · autoria ≠ consolidação · nada fora do catálogo · custo e
risco bloqueiam a recomendação · número sem método não é número · nunca pule do sintoma à solução
· o que ninguém vai consultar não deve existir · não inventar · causa operacional, nunca pessoa.

Texto completo e mapa de dependências: [`CONSTITUICAO.md`](CONSTITUICAO.md).

---

## Documentação

| Manual | Conteúdo |
|---|---|
| [01 — Framework](docs/manual-01-framework.md) | O que é, o problema que resolve, as quatro camadas, as duas constituições, por que não é pipeline |
| [02 — Agentes](docs/manual-02-agentes.md) | Ficha de cada agente: faz, não faz, produz, bloqueia; quem chama quem |
| [03 — Biblioteca](docs/manual-03-biblioteca.md) | Acervo, catálogo, histórico, linhagem, migração, varredura de saúde |
| [04 — Ritos e gates](docs/manual-04-ritos-e-gates.md) | Os sete ritos, os sete gates, portões humanos, calibração |
| [05 — Playbook](docs/manual-05-playbook.md) | Cenário → o que fazer → o que esperar |
| [Novidades 1.2.0](docs/novidades-1.2.0.md) | Assumir projeto em operação: como usar, o que muda e o que não muda |

Quem vai **operar**: 01 e 05 bastam para começar. Quem vai **manter**: os cinco, mais a
constituição.

---

## Uma ressalva honesta

Nenhum gate impede alguém de decidir errado. O que este framework entrega é **detecção confiável
de desvio** — que é o que governança pode entregar, e é o que falta na maioria dos projetos que
fracassam sabendo que iam fracassar.
