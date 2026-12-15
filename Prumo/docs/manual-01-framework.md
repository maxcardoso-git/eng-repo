# Manual 01 — O que é o Prumo

> Leia este primeiro. Ele explica **por que o framework existe**, como está constituído e por que
> as peças se conectam do jeito que se conectam. Os manuais 02 a 05 detalham agentes, acervo,
> ritos e operação.

---

## 1. O nome

Fio de prumo é o instrumento que verifica se algo está no eixo. Não constrói a parede — diz se ela
está torta, antes que o andar de cima suba em cima dela. **"Fora de prumo" é exatamente o que um
gate detecta.**

O framework não executa projeto. Ele verifica, registra e recomenda — e faz isso cedo o bastante
para a correção ainda ser barata.

---

## 2. O problema que o Prumo resolve

Escritório de projetos falha por três motivos, quase sempre nesta ordem:

| Falha | Como aparece | O que o Prumo faz |
|---|---|---|
| **A informação não tem lastro** | Números sem fonte, datas sem base, "todo mundo concordou" | Art. 1 e 9: fato só com fonte, e não inventar |
| **O conhecimento se perde** | Artefatos espalhados, versões concorrentes, ninguém sabe qual vale | A biblioteca: acervo catalogado com linhagem |
| **A decisão não é rastreável** | "Alguém aprovou isso?", "por que fizemos assim?" | Art. 2 e 4: recomendação, decisão nominal, ata |

Note o que **não** está na lista: falta de método. Método PMI existe em abundância. O que falta é
a disciplina de aplicá-lo com lastro, memória e rastro — e é isso que um framework pode garantir
melhor que uma pessoa sob pressão.

---

## 3. Como o Prumo é constituído

Quatro camadas, da mais estável para a mais volátil.

```
┌─────────────────────────────────────────────────────────────────┐
│  1. CONSTITUIÇÃO DO FRAMEWORK          CONSTITUICAO.md          │
│     10 artigos invioláveis · vale para todo projeto             │
│     Muda raramente, e só por revisão explícita                  │
└───────────────────────────┬─────────────────────────────────────┘
                            │ todo agente lê antes de agir
┌───────────────────────────▼─────────────────────────────────────┐
│  2. CONHECIMENTO COMPARTILHADO          comum/                  │
│     contrato de resposta · biblioteca · glossário · checklist   │
│     doutrina · exemplos preenchidos                             │
└───────────────────────────┬─────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────┐
│  3. AGENTES                             prumo-*/                │
│     10 especialistas · cada um com suas referências e templates │
│     Orquestrador roteia; nove trabalham                         │
└───────────────────────────┬─────────────────────────────────────┘
                            │ produzem e consomem
┌───────────────────────────▼─────────────────────────────────────┐
│  4. PROJETO                             (fora do framework)     │
│     constituicao-projeto.md · contexto-projeto.md               │
│     biblioteca-<slug>/ com CATALOGO.md e HISTORICO.md           │
└─────────────────────────────────────────────────────────────────┘
```

**Por que quatro e não uma.** Cada camada tem uma taxa de mudança diferente. Conduta muda a cada
anos; doutrina, a cada revisão de método; agentes, quando o escopo do escritório muda; projeto,
todo dia. Misturar camadas de taxas diferentes é o que faz um framework apodrecer: você não
consegue corrigir o projeto sem mexer na conduta.

---

## 4. As duas constituições — e por que são duas

| | Constituição do framework | Constituição do projeto |
|---|---|---|
| Arquivo | `CONSTITUICAO.md` | `constituicao-projeto.md` |
| Onde vive | No framework, versionado | Na raiz do projeto, **nunca versionado aqui** |
| Responde | **Como** o escritório se conduz | **O que** vale neste contrato |
| Conteúdo | 10 artigos invioláveis | Parte A (mandato) + Parte B (calibração) |
| Muda quando | Revisão do framework | Aditivo contratual (A) ou ratificação no G1 (B) |

**Parte A — Mandato.** O que o contrato, o termo e o patrocinador definiram: objetivo, alçada,
envelope financeiro, marcos contratuais, fora de escopo, SLAs. É genuinamente inviolável — o
escritório não negocia Parte A.

**Parte B — Calibração.** Os limiares com que o escritório opera: limite de custo `T`, IDC de
bloqueio, score de risco alto, nível de confiança da reserva. Nascem como **default do framework**
e são **proposta até serem ratificados no G1**. Enquanto pendentes, valem — e todo veredito que os
usar precisa dizer que são defaults.

> **Por que a Parte B existe.** Um limiar numérico fixo em um framework é uma armadilha: ele parece
> rigor e é arbitrariedade. `IDC < 0,90 bloqueia` é razoável em projeto de 12 meses e absurdo em
> projeto de 6 semanas. Separando calibração de conduta, o framework mantém a disciplina sem
> impor o número errado.

---

## 5. Os dez artigos, em uma frase cada

| Art. | Em uma frase |
|---|---|
| 1 | Fato só com fonte; e há uma ordem de precedência entre fontes |
| 2 | O escritório recomenda; quem tem alçada decide; a decisão fica registrada com nome |
| 3 | O escritório consolida e verifica; não escreve a especificação no lugar de quem responde |
| 4 | Nada existe fora do catálogo |
| 5 | Custo e risco bloqueiam a recomendação — não a decisão |
| 6 | Número sem fórmula, maturidade e origem do limiar não é número |
| 7 | Nunca pule do sintoma à solução |
| 8 | O que ninguém vai consultar não deve existir |
| 9 | Não inventar: falta de dado é achado, e achado é informação |
| 10 | Causa operacional, nunca pessoa; e uma só versão da verdade |

Texto completo e mapa de dependências entre eles: `CONSTITUICAO.md`.

---

## 6. Por que este escritório não é uma esteira

A tentação natural é montar um pipeline: fase 1 → fase 2 → fase 3. **Não funciona para
governança**, e entender isso é entender o framework.

Entrega de software é sequencial: alguém escreve a história, alguém desenha, alguém implementa,
alguém testa. Há uma ordem natural.

Governança de projeto é **dirigida por evento**. Os acionamentos reais são:

```
   chegou uma demanda        pediram feature extra       o comitê é quinta
          │                          │                          │
          ▼                          ▼                          ▼
   ┌────────────────────────────────────────────────────────────────┐
   │                        O ESCRITÓRIO                            │
   └────────────────────────────────────────────────────────────────┘
          ▲                          ▲                          ▲
          │                          │                          │
   um risco materializou      a fase acabou          "quando fica pronto?"
```

Não há ordem natural entre eles. Um pipeline forçaria seis fases para responder "cabe no budget?"
— e cerimônia desnecessária é a forma mais rápida de um escritório perder credibilidade.

Por isso a arquitetura é: **roteamento por evento** + **um punhado de ritos**. Rito é uma
sequência curta e nomeada, usada só quando o evento exige mais de um agente. São sete, detalhados
no manual 04 — e um deles, a **Assunção**, existe para o caso de o projeto já estar rodando quando o
escritório chega.

---

## 7. A decisão arquitetural central: o catálogo é o barramento

Quebrar governança em dez agentes cria um risco óbvio: o agente de custos publica um ENT novo, o
de riscos não fica sabendo, o status sai com o número velho.

**Antídoto: agentes não conversam entre si — publicam no acervo e passam identificadores.**

```
  prumo-custos                                    prumo-controle
       │                                                ▲
       │ publica                                        │ lê
       ▼                                                │
  ┌──────────────────────────────────────────────────────────┐
  │  CATALOGO.md    ← versão vigente, linhagem, pendências   │
  │  HISTORICO.md   ← o que aconteceu, quando e por quê      │
  └──────────────────────────────────────────────────────────┘
       ▲                                                │
       │ publica                                        ▼ lê
  prumo-riscos                                    prumo-gates
```

O handoff carrega **ID + versão**, nunca o texto. Cada agente lê a versão vigente no momento em que
precisa, e a coluna "deu origem a" torna visível o que ficou desatualizado quando algo muda.

Efeito colateral valioso: **o estado vive em arquivo, não na conversa**. Uma sessão nova, outra
pessoa ou um ano depois, o projeto é retomável.

---

## 8. Asseguração independente por arquitetura

Em quase todo escritório de projetos, quem estima, planeja e reporta é quem também valida. É
conflito de interesse estrutural, e nenhuma quantidade de boa intenção resolve.

No Prumo, **`prumo-gates` nunca produz o artefato que avalia**. A separação não é organizacional —
é arquitetural. O agente que emite o veredito literalmente não tem os templates de linha de base
nem de especificação.

É o motivo mais forte para o escritório ser dividido em agentes, e não ser um só.

---

## 9. O que o Prumo deliberadamente não faz

| Não faz | Porque |
|---|---|
| Escrever especificação funcional, técnica ou cenário de teste | Art. 3 — quem responde pelo conteúdo é quem assina |
| Decidir arquitetura ou solução | Registra impacto em custo, prazo e risco; o "como" é da equipe técnica |
| Vetar o patrocinador | Art. 2 — recomenda, e registra a decisão de quem tem alçada |
| Priorizar backlog | Oferece as ferramentas; a priorização é do dono do produto |
| Inventar dado para completar documento | Art. 9 — entrega a moldura com a lacuna nomeada |
| Garantir que ninguém desvie | Garante que **o desvio seja detectado e registrado** — que é o que governança pode entregar |

Esse último merece honestidade: nenhum gate impede alguém de decidir errado. Ele impede que a
decisão errada passe despercebida.

---

## 10. Independência e autocontenção

O Prumo é um framework **autocontido**. Isso não é uma característica acidental — é requisito de
projeto, e existe um script que o verifica.

### As quatro regras

1. **Nenhum arquivo referencia caminho fora da raiz do framework.** Não há `../` escapando, não há
   dependência de pacote externo, não há pressuposto de que outro plugin esteja instalado.
2. **O Prumo não sincroniza conteúdo com nenhum outro pacote.** Se algum arquivo tem ancestral
   comum com material de outra origem, ele já divergiu e vai continuar divergindo: o Prumo é dono
   do seu conteúdo, e nenhuma atualização externa entra por sincronização.
3. **Coexistência sem colisão.** O Prumo pode ser instalado ao lado de qualquer outro framework.
   Nomes de skill (`prumo-*`), nome de plugin, nome de marketplace e nomes dos artefatos que ele
   gera na raiz do projeto (`constituicao-projeto.md`, `contexto-projeto.md`,
   `biblioteca-<slug>/`) são distintos **por construção**. Essa distinção é requisito, não acaso —
   quem renomear precisa reverificar.
4. **Nenhuma referência a pacote externo entra no Prumo.** Vale para SKILL, referência, template e
   documentação. Precisar de algo de fora significa trazer o conteúdo para dentro e assumi-lo, ou
   não usá-lo.

### O núcleo embutido

Cada agente carrega, logo depois da sua identidade, um bloco **Núcleo** com os dez artigos em uma
linha cada e a forma da resposta em três partes.

> **Por quê.** `CONSTITUICAO.md` e `comum/` vivem na raiz. Um agente instalado isoladamente não os
> enxerga — e perderia justamente a conduta que define o framework. Com o núcleo embutido, ele
> mantém os invioláveis em qualquer modo de instalação e **declara na abertura que opera em modo
> reduzido**. É degradação graciosa: o framework deixa de ter um ponto único de falha conceitual.

### Verificação

```
.\verificar-independencia.ps1
```

Nove checagens: referências externas · caminhos que escapam · links que não resolvem · frontmatter
e núcleo nos dez agentes · manifests válidos · nenhum arquivo de projeto real versionado ·
nenhum metadado de outro ecossistema, nem regra de ferramenta solta fora de `.cursor/rules` ·
camada de portabilidade completa e **em dia** com os `SKILL.md` · as duas cópias de cada template
de bootstrap idênticas.

A oitava merece nota: os arquivos do Cursor são gerados a partir do frontmatter dos dez agentes.
Editar um `SKILL.md` sem regenerar não é um deslize tolerado — é violação, e o empacotamento para.

```
.\sincronizar-cursor.ps1
```

Rode as duas coisas antes de empacotar e depois de qualquer mudança estrutural.

---

## 11. Instalação e portabilidade

### O método em um lugar, um adaptador fino por ferramenta

O escritório roda em Claude Code e em Cursor com o mesmo comportamento. Isso não foi obtido
escrevendo o método duas vezes — **regra duplicada por ferramenta diverge no primeiro mês**.

```
        CONSTITUICAO.md · comum/ · prumo-*/SKILL.md      o método, fonte única
                              ▲
                         AGENTS.md                       contrato de operação, único
                    ▲                    ▲
             CLAUDE.md              .cursor/rules/ + .cursor/commands/
           .claude-plugin/
            Claude Code                        Cursor
```

| Camada | Papel | Pode conter regra? |
|---|---|---|
| `CONSTITUICAO.md`, `comum/`, `SKILL.md` | O método | **É** a regra |
| `AGENTS.md` | O que ler, em que ordem, como rotear, como responder | Sim — e é o único lugar neutro que pode |
| `CLAUDE.md`, `.cursor/*` | Dizer à IA daquela ferramenta que carregue os de cima | **Não.** Adaptador que carrega regra vira uma segunda constituição |

A diferença real entre as duas ferramentas é só o mecanismo de acionamento: no Claude Code os dez
agentes são skills chamadas pelo nome; no Cursor **a própria sessão assume o perfil** do agente —
carrega o `SKILL.md` inteiro, executa sob aquela persona, publica no acervo e só então troca,
anunciando a troca. O `AGENTS.md` §4 descreve esse protocolo, e ele é o que preserva a regra de
que quem produz não valida quando não há subagentes de verdade.

> **Os arquivos do Cursor são gerados.** `.cursor/rules/prumo-<agente>.mdc` nasce do frontmatter
> do `SKILL.md` correspondente — inclusive a descrição que faz o Cursor escolher a regra. Editar
> o arquivo gerado é escrever no lugar errado: edite o `SKILL.md` e rode
> `.\sincronizar-cursor.ps1`.

### Claude Code — plugin, modo recomendado

Instala o framework inteiro: constituição, conhecimento compartilhado, templates e os dez agentes.

```
/plugin marketplace add <caminho-local | URL git do repositório>
/plugin install prumo@prumo
```

O manifesto declara `"skills": ["./"]`, que soma a raiz do plugin à varredura padrão de `skills/`.
As dez pastas `prumo-*` vivem na raiz porque cada `SKILL.md` lê `CONSTITUICAO.md`, `comum/` e
`templates/` por caminho relativo à raiz — movê-las para `skills/` exigiria `../` em todos eles,
proibido pela regra 1 desta seção.

Instalado como plugin, porém, a raiz do framework **não é o diretório de trabalho** — é a pasta do
plugin. Por isso o bloco Núcleo de cada `SKILL.md` diz onde ela está: `${CLAUDE_PLUGIN_ROOT}`, que o
Claude Code substitui pelo caminho real ao carregar a skill.

As skills têm `disable-model-invocation: true`: só o usuário as aciona, pelo nome qualificado
(`/prumo:prumo-orquestrador`), e o modelo não as dispara sozinho em conversa que não é do escritório.
Dentro de um rito, a sessão lê o `SKILL.md` do próximo agente e assume o perfil — o mesmo protocolo
do Cursor (`AGENTS.md` §4).

### Claude Code — sem plugin

Abra a pasta do Prumo, ou um projeto que a contenha, como diretório de trabalho. O `CLAUDE.md` da
raiz é lido sozinho e manda seguir o `AGENTS.md`. Não há skill para chamar pelo nome: vale o
protocolo de assumir o perfil, igual ao do Cursor.

### Cursor

Nada a instalar. A regra `.cursor/rules/prumo.mdc` é sempre ativa e roteia qualquer demanda de
gerenciamento de projeto; `/prumo` abre o orquestrador e `/prumo-<agente>` pula direto para um
perfil. Basta abrir a pasta do Prumo como workspace, ou tê-la dentro do projeto do cliente.

### Upload de agente individual — suportado, com perda declarada

Em Claude chat / Desktop, via Customize → Skills, é possível subir uma pasta `prumo-*` sozinha.
Nesse modo o agente **funciona**, apoiado no bloco Núcleo, mas perde:

| Perde | Efeito prático |
|---|---|
| `CONSTITUICAO.md` completa | Fica com os dez artigos resumidos, sem o mapa de dependências e a seção de aplicação |
| `comum/contrato-de-resposta.md` | Mantém a forma em três partes, perde a tabela de mínimo por agente e os sinais de crítica |
| `comum/biblioteca-do-projeto.md` | Não consegue conduzir migração de acervo nem varredura de saúde |
| `comum/glossario-e-convencoes.md` | Perde a legenda de siglas e os limiares default consolidados |
| `comum/exemplos-preenchidos.md` | Perde o padrão de qualidade de referência |

O agente deve **declarar o modo reduzido na abertura**. Para uso real de projeto, prefira o
plugin.

### Bootstrap de projeto — uma vez por projeto

1. Acione `prumo-orquestrador` e diga se o projeto é novo ou já está em operação, apontando as fontes.
2. Ele confere o diretório e escolhe o rito pela evidência: **Abertura** (fecha no G0) ou
   **Assunção** (fecha na GA). Nos dois casos cria a biblioteca e gera `constituicao-projeto.md` e
   `contexto-projeto.md` a partir de `prumo-orquestrador/templates/`.
3. Se já houver artefatos soltos, ele migra o acervo **antes** de gerar qualquer coisa nova.

Não copie os arquivos de projeto de volta para o repositório do framework: contêm dado de cliente
e estão no `.gitignore`.
---

## 12. Mapa de leitura

```
manual-01  ── o que é, princípios, arquitetura        ← você está aqui
    │
    ├── manual-02  ── ficha de cada agente
    │
    ├── manual-03  ── a biblioteca: acervo, catálogo, linhagem
    │
    ├── manual-04  ── ritos, gates e portões humanos
    │
    └── manual-05  ── playbook: cenário → o que fazer → o que esperar
```

Quem vai **operar**: 01 e 05 bastam para começar; 04 quando o primeiro gate chegar.
Quem vai **manter o framework**: os cinco, mais `CONSTITUICAO.md`.
