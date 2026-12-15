# Changelog — Prumo

## [1.2.1] — 2026-12-11

Correção. Nenhuma mudança de constituição, de limiares, de agentes, de ritos ou de gates — só o que
a 1.2.0 declarou e não chegou a todos os arquivos, mais o que impedia o plugin e os scripts de
funcionarem fora do caminho feliz.

### O diagnóstico

A 1.2.0 trocou o gatilho da Abertura ("primeira invocação sem constituição") por escolha **por
evidência**. A troca chegou ao `AGENTS.md` §1 e ao orquestrador, mas não à tabela de ritos dos mesmos
arquivos, nem a `ritos.md`, nem à camada do Cursor — que continuava mandando "oferecer o rito de
Abertura" a todo projeto sem constituição. Era o defeito da 1.2.0 sobrevivendo exatamente na regra
**sempre ativa** do Cursor.

No Claude Code, o modo recomendado (plugin) tinha duas falhas silenciosas: os `SKILL.md` citam
`CONSTITUICAO.md` e `comum/` sem dizer onde fica a raiz do framework — que, instalado como plugin,
**não é** o diretório de trabalho —, e o `AGENTS.md` §4 mandava "acionar o agente pelo nome", o que
`disable-model-invocation: true` impede o modelo de fazer.

### Corrigido

- **Gatilho da Abertura** em `AGENTS.md` §3, `prumo-orquestrador/SKILL.md` e
  `prumo-orquestrador/references/ritos.md` §1: início futuro e nenhum fato de execução. `ritos.md` dizia "seis ritos" e que a Abertura era "o único
  rito" a gerar a constituição do projeto — a Assunção também gera.
- **Camada Cursor** (`sincronizar-cursor.ps1` e os 11 `.mdc` regenerados): a Assunção entra na lista de
  ritos, e a falta de constituição remete à escolha por evidência do `AGENTS.md` §1.
- **Raiz do framework no plugin.** O bloco Núcleo de cada agente passou a dizer onde estão os arquivos:
  `${CLAUDE_PLUGIN_ROOT}` no plugin do Claude Code, a pasta do `AGENTS.md` fora dele.
- **Encadeamento no Claude Code.** `AGENTS.md` §4, `CLAUDE.md`, o orquestrador e o manual 01: as skills
  só são acionadas pelo usuário (`/prumo:prumo-<agente>`); dentro de um rito a sessão lê o `SKILL.md`
  do próximo agente e assume o perfil, como já era no Cursor.
- **GA fora do modelo de gates** em `gates-de-validacao.md` e no glossário ("G0–G4 e G1Q").
- **Varredura de saúde com sete itens** no curador, em `comum/biblioteca-do-projeto.md` §9 e no manual
  03, contra nove no template do catálogo. Alinhado em nove.
- Contagens desatualizadas: manual 04 ("seis ritos"), manual 01 ("oito checagens"); exemplo de abertura
  encolhida no contrato de resposta (riscos é a etapa 3/5 da Abertura, não 2/4); diagrama de ritos do
  orquestrador sem a Assunção; manual 02 sem Assunção e sem Pedido fora da base em "quem chama quem".
- **Scripts em macOS/Linux.** Caminhos com `\` quebravam `[System.IO.File]` fora do Windows, e pastas
  com ponto (`.cursor`, `.claude-plugin`) ficavam fora da varredura. Caminhos com `/` e `-Force`.
- **Comparação insensível a maiúsculas.** `-ne` em string no PowerShell ignora caixa: mudança só de
  maiúscula num `SKILL.md` passava pelo `-Conferir`. Agora `-cne`, também na checagem 9.

### Alterado

- `sincronizar-cursor.ps1` acusa arquivo **sobrando** em `.cursor/rules` e `.cursor/commands` (agente
  renomeado deixava regra antiga ativa no Cursor). No `-Conferir`, conta como divergência.
- Checagem 9 cobre os **dois** templates de bootstrap — `contexto-projeto.template.md` também é duplicado
  e não era conferido.
- Versão dos dez `SKILL.md` e do `plugin.json` em 1.2.1 — o `version` do `plugin.json` é o que faz o
  Claude Code oferecer a atualização a quem já instalou.

### Decisões registradas

| Decisão | Razão |
|---|---|
| Manter `disable-model-invocation: true` nos dez agentes | Descrições como "status" e "cabe no budget" disparariam o escritório em qualquer conversa do projeto do cliente. O custo é o encadeamento por leitura de arquivo — que já era o protocolo do Cursor |
| `${CLAUDE_PLUGIN_ROOT}` no Núcleo, com a alternativa escrita ao lado | É substituído pelo Claude Code só em skill de plugin; nos outros modos aparece literal, e a frase seguinte diz o que fazer |

## [1.2.0] — 2026-09-11

O escritório passa a **assumir projeto que já está em operação** sem inventar o passado. Nenhuma
alteração na constituição, nos limiares, no número de agentes — nem no fluxo de projeto novo.

### O diagnóstico

O gatilho do rito de Abertura era técnico e binário: *"projeto novo, ou primeira invocação em um
diretório sem `constituicao-projeto.md`"*. Ele não olhava o estágio real do projeto. Rodá-lo num projeto
de oito meses produzia **termo de abertura datado de hoje** — fato sem fonte (Art. 1). Não era o
framework sendo permissivo: era ele sendo enganado pelo próprio gatilho.

Faltavam três coisas, e só três: uma porta de entrada que não mentisse; um artefato que declarasse o que
dá e o que não dá para gerenciar; e uma referência a partir da qual medir.

### Acrescentado

- **Rito de Assunção** (7º) — `curador → iniciacao → riscos → custos → gates`, fechando na **GA**.
  `prumo-controle` fica de fora: não tem sobre o que operar antes do primeiro período fechado pós-marco.
- **Gate GA** — gate **lateral**, sem posição fixa no ciclo; desemboca em G1Q, G2, G3 ou G4 conforme o
  estágio real. Pergunta que responde: *"podemos assumir a gestão a partir de hoje — e com o quê,
  exatamente?"*
- **Mapa de operabilidade** (`prumo-iniciacao/templates/mapa-de-operabilidade.md`) — 🟢🟡🔴 por agente,
  com a fonte que sustenta cada linha e o que destrava cada bloqueio. Reusa a tabela *Mínimo por agente*
  que já existia em `comum/contrato-de-resposta.md`, transformando regra implícita em artefato datado.
- **Termo de assunção** (`prumo-iniciacao/templates/termo-assuncao-projeto.md`) — no lugar do termo de
  abertura, com a seção *"o que este documento não afirma"* obrigatória.
- **Linha de base de partida** — com **declaração de corte** no corpo do artefato, e a regra que a separa
  de rebaseline. Tabela do que pode e não pode ser calculado em
  `prumo-custos/references/controle-custos-e-desenvolvimento.md` §4.5.
- **Inventário do não-sabido** — as pendências do acervo ganham a coluna *consequência de seguir sem*, e
  só fecham por reconstrução com fonte ou por `[NÃO RECONSTITUÍVEL — decisão <GOV-xxx>]`.
- **Verificação de fonte.** Dizer que tem não é ter: o escritório localiza e **lê** o arquivo. Documento
  declarado e não encontrado **bloqueia o ramo que dele depende** — e é cobrado a cada ciclo. Marcações
  novas: `[DECLARADO — NÃO VERIFICADO]`, `[ANTERIOR AO MARCO DE ASSUNÇÃO]`,
  `[NÃO RECONSTITUÍVEL — decisão <GOV-xxx>]`, `[SEM MANDATO RASTREÁVEL]`, `[ONT TOTAL NÃO RASTREÁVEL]`.
- **`docs/novidades-1.2.0.md`** — a nota de novidade escrita para quem **usa** o framework, apontada do
  README em três lugares.
- **9ª checagem** em `verificar-independencia.ps1`: as duas cópias de `constituicao-projeto.template.md`
  são byte a byte idênticas. Divergir ali fazia dois projetos nascerem com constituições diferentes, em
  silêncio.

### Alterado

- **A escolha do rito passou a ser por evidência, nunca por declaração.** O critério é objetivo: existe
  **fato de execução** com fonte — entrega em produção, time alocado com custo incorrido, aceite emitido
  ou aditivo assinado? Contrato assinado com **início futuro é projeto novo**. Quando a declaração do
  cliente contradiz a fonte, o escritório **expõe a contradição e pergunta**, em vez de escolher sozinho.
- **Cláusulas condicionais em G2, G3, G4 e na calibração** — todas começam com "havendo marco de
  assunção" e são **inertes em projeto novo**. A mais importante é a do G3: índices só existem calculados
  a partir do marco, com etiqueta `desde <data> — sem série anterior`.
- **`prumo-controle`:** requisito cuja fonte original não existe mais **não é gap** — é
  `[NÃO RECONSTITUÍVEL]`. Classificar como gap o que não se pode provar que foi pedido é inventar escopo.
- Versão dos dez `SKILL.md` alinhada ao pacote (1.2.0) — estavam em 1.0.1 desde a 1.1.0.

### Decisões registradas

| Decisão | Razão |
|---|---|
| Rito novo em vez de bifurcar a Abertura | Rito é definido por onde fecha. Portão diferente é rito diferente — bifurcar produziria um rito com dois portões |
| Gate GA em vez de reaproveitar o G0 | Seis dos oito itens do G0 pediriam artefato que não pode existir, e o G0 passaria a aprovar com ressalvas **sempre** — corroendo o gate dos projetos que nascem certos |
| Letra em vez de número | GA não tem posição fixa no ciclo. Numerá-la sugeriria uma sequência que não existe |
| Linha de base de partida ≠ rebaseline | Rebaseline substitui linha de base rastreável e exige CCB. Aqui não há o que substituir — e chamar de rebaseline esconderia isso |
| **Perfil inferido: descartado** | Deduzir porte e criticidade da evidência é inferir dado. Contraria o Art. 9, mesmo sendo cômodo |
| Nenhum agente novo | O trabalho mapeia em curador + iniciação; e a checagem 4 rejeita pasta `prumo-*` não registrada |
| Nenhum gate retroativo | Assinar um portão sobre período que ninguém observou é violar o Art. 1 com uma assinatura por cima |

---

## [1.1.0] — 2026-09-10

O Prumo passa a rodar em **Claude Code e em Cursor** com o mesmo comportamento. Nenhuma mudança de
constituição, de agentes, de ritos ou de conteúdo do método.

### O diagnóstico

O framework era operável em uma ferramenta só. Todo o mecanismo de acionamento — plugin, skills,
`disable-model-invocation` — é vocabulário do Claude Code; o Cursor não lê nada disso. Aberto no
Cursor, o repositório era uma pasta de markdown: a IA improvisava um jeito de ajudar, que é
exatamente o que a constituição existe para impedir.

E havia um defeito no lado Claude Code, **corrigido nesta versão**: as dez pastas `prumo-*` ficam na
raiz do plugin, mas o Claude Code varre `skills/` por padrão. Sem declaração explícita no manifesto, o
plugin instalava sem expor agente nenhum. A correção está em *Corrigido*, abaixo.

### Acrescentado

- **`AGENTS.md`** — contrato de operação único, normativo, igual em toda ferramenta: o que carregar
  e em que ordem, roteamento evento → agente, os seis ritos, a forma da resposta, e o protocolo de
  **assumir o perfil do agente** onde não existe mecanismo de subagentes (§4). É o arquivo que
  qualquer IA deve ler primeiro.
- **`CLAUDE.md`** — adaptador do Claude Code. Cobre os dois modos: com plugin (agentes como skills)
  e sem plugin (a sessão assume o perfil), e repete as invariantes.
- **Camada Cursor gerada** — `.cursor/rules/prumo.mdc` sempre ativo como roteador, uma regra por
  agente anexada pela descrição do próprio `SKILL.md`, e os comandos `/prumo` e `/prumo-<agente>`.
- **`sincronizar-cursor.ps1`** — gera os 22 arquivos do Cursor a partir do frontmatter dos dez
  `SKILL.md`. Modo `-Conferir` não escreve e sai 1 se houver divergência.

### Corrigido

- **`plugin.json` não expunha os agentes.** Acrescentado `"skills": ["./"]`, que soma a raiz à
  varredura padrão. Sem isso, `/plugin install prumo@prumo` instalava o pacote sem nenhuma skill.
- **A checagem 7 tratava `.cursor/` e `*.mdc` como violação** — regra escrita quando metadado de
  outra ferramenta era, de fato, sujeira. Agora `.cursor/` é parte do framework: a checagem passou
  a acusar apenas `.git/` e `.mdc` solto fora de `.cursor/rules`.

### Alterado

- **`verificar-independencia.ps1` — oitava checagem:** camada de portabilidade completa
  (`AGENTS.md`, `CLAUDE.md`, o gerador e os 22 arquivos) e **em dia** com os `SKILL.md`, delegando
  a comparação ao `-Conferir` do gerador. Editar um `SKILL.md` sem regenerar agora é violação.
- **README** — bloco de leitura obrigatória para a IA logo na abertura, seção *Onde ele roda* com a
  matriz por ferramenta, instalação separada por ferramenta e árvore atualizada.

### Decisões registradas

| Decisão | Razão |
|---|---|
| Um contrato (`AGENTS.md`), adaptadores finos | Regra duplicada por ferramenta diverge no primeiro mês. Adaptador que não carrega regra não tem o que divergir |
| Camada Cursor gerada, não escrita à mão | A descrição que roteia é a mesma do `SKILL.md`. Derivar elimina a classe inteira de erro de sincronia |
| Sincronia virou checagem, não recomendação | Recomendação de "lembre de rodar o script" é a que ninguém segue. O verificador falha e o empacotamento para |
| `"skills": ["./"]` em vez de mover as pastas para `skills/` | Mover exigiria `../` em todo `SKILL.md` — proibido pela checagem 2 e pela política de autocontenção |

---

## [1.0.1] — 2026-09-10

Independência verificada, travada por script e corrigida onde era frágil. Nenhuma mudança de
arquitetura, de agentes, de conteúdo ou do padrão de atuação.

### O diagnóstico

A independência em relação a pacotes externos **já existia** — verificação em cinco dimensões
(referências, nomes de skill, plugin/marketplace, artefatos gerados no projeto, metadados) não
encontrou nenhuma violação.

A dependência que existia era **interna**: os dez agentes leem `CONSTITUICAO.md`, `comum/*` e
`templates/*` da raiz do framework. Um agente instalado isoladamente — modo que o próprio README
oferecia — perdia exatamente a conduta que define o escritório.

### Corrigido

- **Núcleo embutido em cada agente.** Bloco fixo logo após a identidade, com os dez artigos em uma
  linha cada e a forma da resposta em três partes. Se `CONSTITUICAO.md` e `comum/` não estiverem
  acessíveis, **este bloco é a autoridade**, e o agente declara na abertura que opera em modo
  reduzido. O framework deixa de ter ponto único de falha conceitual.
- **Último caminho que escapava da pasta do agente.** `prumo-iniciacao` referenciava
  um caminho relativo que subia um nível para a pasta `templates/` da raiz. Os dois templates de
  bootstrap passaram a viver em `prumo-orquestrador/templates/` — o orquestrador é quem conduz o
  rito de Abertura, então são dele. A cópia na raiz permanece como versão canônica para humanos.
- **Modo de instalação.** O README e o manual 01 tratavam "upload de cada pasta" como equivalente
  ao plugin. Agora: plugin é o modo recomendado; upload individual é suportado **com a perda
  declarada item a item**.

### Acrescentado

- **`verificar-independencia.ps1`** — sete checagens executáveis: referências a pacote externo ·
  caminhos que escapam · links que não resolvem (resolvidos a partir da raiz do framework ou da
  raiz do agente) · frontmatter e núcleo nos dez agentes · manifests válidos e coerentes ·
  nenhum artefato de projeto real dentro do framework · nenhum metadado de outro ecossistema.
  Exit code 0 limpo, 1 com violações. Lista de termos proibidos configurável no topo.
- **Política de independência** — `docs/manual-01-framework.md` §10 e resumo no `README.md`:
  autocontenção, não sincronização de conteúdo, coexistência sem colisão por construção, e a
  regra de manutenção de que nenhuma referência externa entra no Prumo.

### Decisões registradas

| Decisão | Razão |
|---|---|
| Não reescrever os arquivos de ancestral comum | É método PMI de domínio público e o texto já foi adaptado; o usuário dispensou |
| Manter a arquitetura (orquestrador, constituição, contexto, agentes) | É o padrão de atuação adotado deliberadamente |
| Duplicar dois templates de bootstrap no orquestrador | Alternativa era manter um caminho que escapa da pasta do agente; duplicar dois arquivos pequenos custa menos que a fragilidade |
| Manter o upload individual como modo suportado | Removê-lo seria mais simples, mas há uso real em Claude chat; a perda declarada resolve |


## [1.0.0] — 2026-09-10

Primeira versão. O framework nasce da reorganização de uma skill única de gerente de projeto
(v2.2.0) em um escritório de agentes, com três decisões arquiteturais novas.

### Arquitetura

- **Dirigido por evento, não por pipeline.** Governança não tem ordem natural entre acionamentos.
  O orquestrador roteia por evento e conhece **seis ritos** — sequências curtas usadas só quando o
  evento exige mais de um agente. A maioria dos acionamentos usa um agente e devolve.
- **O catálogo é o barramento.** Agentes não conversam entre si: publicam no acervo e passam
  **ID + versão**. Estado vive em arquivo, não na conversa — o projeto é retomável por outra
  pessoa ou um ano depois. Contrato de passagem em `prumo-orquestrador/references/handoff.md`.
- **Quem produz não valida.** `prumo-gates` nunca gera o artefato que avalia. A asseguração
  independente passa a ser arquitetural, e não uma boa intenção registrada em checklist.

### Constituição

- **`CONSTITUICAO.md`** — dez artigos invioláveis, com mapa de dependências entre eles: fato só
  com fonte · recomenda ≠ decide · autoria ≠ consolidação · nada fora do catálogo · custo e risco
  bloqueiam a recomendação · número sem método não é número · nunca pule do sintoma à solução ·
  tailoring · não inventar · causa operacional, nunca pessoa.
- **Duas constituições, não uma.** A do framework define **conduta** e vive versionada; a do
  projeto define **mandato** (Parte A, inviolável) e **calibração** (Parte B, ratificada no G1) e
  nunca é versionada aqui. Separar as duas evita que um limiar numérico arbitrário vire regra
  permanente disfarçada de rigor.

### Agentes (10)

`prumo-orquestrador` · `prumo-curador` · `prumo-iniciacao` · `prumo-qualificacao` ·
`prumo-planejamento` · `prumo-custos` · `prumo-riscos` · `prumo-controle` · `prumo-gates` ·
`prumo-resolucao`.

Corte por **conjunto de conhecimento que precisa estar junto**, não por artefato. Custos e riscos
ficam separados por concentrarem a matemática mais densa; escopo e prazo ficam juntos em
`prumo-planejamento` porque a integração entre eles *é* o trabalho.

### Interface

- **`comum/contrato-de-resposta.md`** — forma fixa de toda resposta: abertura com pedido /
  necessidade / dor e suficiência 🟢🟡🔴, corpo, fecho com decisão pedida e **rodapé de
  conformidade**. Estrutura curta e fixa sobrevive à sessão inteira; regra longa se dilui.
- **Máximo 5 perguntas bloqueantes**, em bloco, com hipótese ao lado. Teste de bloqueio:
  errado/perigoso → pergunte; apenas impreciso → assuma e marque.
- **🔴 nunca significa parar de trabalhar** — significa entregar a moldura com as lacunas
  nomeadas, com dono e prazo.
- **Mínimo por agente**: tabela do que, faltando, torna cada acionamento 🔴.

### Acervo

- Biblioteca com 12 temas e prefixos de ID, nomenclatura datada (`AAAA-MM-DD_<tipo>_v<N>.md`),
  **versões imutáveis e conviventes**, cabeçalho de proveniência, catálogo e histórico separados,
  **linhagem nos dois sentidos**, migração de acervo pré-existente e varredura de saúde amarrada
  ao ciclo de controle.
- Tema `11-diagnosticos/` (`DIA`) para os diagnósticos de problema.
- `99-fontes-externas/` (`FON`) — sem ela, "fato só com fonte" seria decorativo.

### Documentação

Cinco manuais com mapas mentais: framework e arquitetura · fichas dos agentes · biblioteca ·
ritos e gates · playbook operacional. Mais `README.md` com a arquitetura em uma imagem.

### Herança e correções incorporadas

O conteúdo de método vem do pacote anterior e já traz suas correções de auditoria: escalas de
risco derivadas do limite `T`, tabela de conversão de probabilidade, reserva por nível de
confiança, as quatro fórmulas de ENT, maturidade do IDC, degeneração do IDP, cadeia de aceite
8.3 → 5.5, aditivo e pleito, revisão de benefício no G4, e a declaração explícita de que G0–G4
são padrão da casa e **não** um modelo definido pelo PMI.

Todas as referências cruzadas foram reescritas para a nova arquitetura: menções a seções da skill
antiga viraram artigos da constituição, e os caminhos de template passaram a apontar para o
agente dono.
