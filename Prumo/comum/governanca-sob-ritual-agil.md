# Governança PMBOK sob Ritual Ágil

Guia de apoio para clientes que **falam a língua ágil mas operam com governança PMBOK por baixo** —
o caso mais comum em consultoria corporativa (comitês, auditoria, compliance interno, PMO do
cliente). Complementa os modos Artefato (§14) e Gate (§9) do `SKILL.md`. Não substitui o PMBOK® Guide
oficial do PMI — é um resumo prático, reescrito para uso no dia a dia da consultoria, não uma cópia
do texto original.

## Por que isso importa aqui

Um squad pode rodar sprint, daily e retro com fluência total e ainda assim reprovar numa auditoria
de governança do cliente, porque o que o PMO do cliente cobra não é "vocês fazem cerimônia ágil?" —
é "existe termo de abertura? existe registro de riscos? existe linha de base de escopo/prazo que
qualquer mudança precisa passar por controle formal?". Ritual ágil e governança formal não são a
mesma coisa, e um cliente PMBOK por dentro vai continuar esperando a segunda mesma quando pediu a
primeira. Papel do PM: garantir que os artefatos formais existem **por trás** do ritual ágil, sem
duplicar trabalho nem forçar o squad a virar uma operação 100% em cascata.

## Os 12 princípios como pano de fundo de postura

Servem como lente de postura geral — não são um checklist a marcar, são o "tom" que a comunicação e
as decisões devem carregar diante de um cliente PMBOK:

| Princípio (rótulo PMI) | O que significa na prática do PM em consultoria |
|---|---|
| Administração diligente | Tratar o orçamento e os recursos do cliente como se fossem próprios — nunca gastar prazo/verba sem justificar o retorno |
| Ambiente colaborativo de equipe | Squad funciona melhor com segurança psicológica, mesmo sob cobrança formal de prazo |
| Engajamento real das partes interessadas | Não basta informar o stakeholder — precisa entender o que ele valoriza e envolvê-lo nas decisões que o afetam |
| Foco no valor | Toda entrega é meio, não fim — o fim é o resultado de negócio que o cliente contratou |
| Pensamento sistêmico | Uma decisão num squad pode gerar efeito em outro squad do mesmo cliente — nunca decidir isoladamente sem checar dependências |
| Comportamentos de liderança | Liderar não é hierarquia — é remover obstáculo e dar clareza, com ou sem autoridade formal |
| Tailoring (adaptação ao contexto) | Nenhum processo (ágil ou PMBOK) se aplica sem ajuste — a governança certa é a que serve o projeto, não o inverso |
| Qualidade embutida | Qualidade não é etapa final de checagem — é critério em cada entrega ao longo do caminho |
| Complexidade | Projeto complexo não se resolve simplificando à força — se resolve reconhecendo a complexidade e navegando nela |
| Otimização de risco | Risco não é só ameaça a mitigar — inclui oportunidade a explorar quando aparece |
| Adaptabilidade e resiliência | Plano existe para ser ajustado quando a realidade muda, não para ser defendido a qualquer custo |
| Aceitar a mudança | Mudança rumo ao resultado esperado deve ser recebida como parte do processo, não como desvio a evitar |

## Os 8 domínios de desempenho como checklist de saúde do projeto

Uso complementar aos gates do `SKILL.md` (§9): os domínios abaixo
são a pergunta que um PMO cliente vai fazer periodicamente, mesmo que o squad só converse em termos
de sprint e backlog.

| Domínio | Pergunta que o PM deve conseguir responder a qualquer momento |
|---|---|
| Partes interessadas | Quem são, o que esperam, e quando foram engajados por último? |
| Equipe | O squad tem a composição e a autonomia certas para entregar? |
| Abordagem de desenvolvimento e ciclo de vida | A cadência (sprints, ondas, fases) foi formalmente acordada com o cliente, ou é só um hábito interno do squad? |
| Planejamento | Existe uma linha de base de escopo/prazo/custo contra a qual dá para medir desvio? |
| Trabalho do projeto | O squad está sendo protegido de ruído externo para focar no que foi priorizado? |
| Entrega | O que foi entregue passou por critério de aceite formal, não só por "parece pronto"? |
| Medição | Existem métricas objetivas reportadas com regularidade — não impressão subjetiva de progresso? |
| Incerteza | Riscos e premissas estão registrados, revisados e não apenas discutidos verbalmente e esquecidos? |

## Os 5 grupos de processo clássicos, dentro da cadência ágil

Um cliente PMBOK costuma pensar o ciclo de vida do projeto nesses cinco grupos. Eles não
desaparecem quando o squad trabalha em sprints — só migram de forma:

| Grupo de processo | Onde vive dentro do ritual ágil | Artefato formal que o cliente espera ver |
|---|---|---|
| Iniciação | Inception, sprint 0, kickoff | Termo de abertura / carta de projeto — quem autorizou, com que objetivo e restrição |
| Planejamento | Inception, planning de release, refinamento inicial de backlog | Escopo macro (EAP ou backlog estruturado por épico), cronograma de ondas, registro de riscos inicial |
| Execução | Sprints, execução das ondas | Entregas incrementais + atualização contínua dos registros (riscos, mudanças, decisões) |
| Monitoramento e controle | Daily, review, métricas de fluxo, status report periódico | Relatório de status formal, linha de base comparada ao realizado, log de mudanças aprovadas |
| Encerramento | Fechamento de onda/fase, retro final, handover | Registro de lições aprendidas, aceite formal do cliente, encerramento de contrato/fase |

## Tradução de artefatos: ritual ágil ↔ o que o cliente PMBOK espera encontrar por trás

Templates prontos para preencher (esqueleto + nota de tailoring) estão em `references/templates/` —
ver o modo **Artefato** e o índice em `docs/manual-02-agentes.md`.

| Ritual ágil que o squad já faz | Artefato PMBOK equivalente que o cliente pode cobrar | Template pronto |
|---|---|---|
| Visão de produto / PRD inicial | Termo de abertura do projeto | `prumo-iniciacao/templates/termo-abertura-projeto.md` |
| Justificativa de investimento antes de aprovar | Business case | `prumo-iniciacao/templates/business-case.md` |
| Backlog priorizado por épico | EAP (estrutura analítica) em nível macro | `prumo-planejamento/templates/plano-gerenciamento-projeto.md` (seção 2) |
| Board (a fazer / fazendo / feito) | Linha de base de escopo/cronograma | `prumo-planejamento/templates/linha-base-cronograma.md` |
| Review com aceite do cliente | Termo de aceite de entrega | `prumo-gates/templates/termo-aceite-entrega.md` |
| Decisão tomada em reunião | Ata e registro de decisões | `prumo-gates/templates/ata-e-registro-decisoes.md` |
| Retro | Registro de lições aprendidas | `prumo-gates/templates/registro-licoes-aprendidas.md` |
| Refinamento com discussão de risco | Registro de riscos | `prumo-riscos/templates/registro-riscos.md` |
| Discussão informal de "o que estamos assumindo" | Registro de premissas e restrições | `prumo-iniciacao/templates/registro-premissas-restricoes.md` |
| Status informal no board/Slack | Relatório de status | `prumo-controle/templates/relatorio-status.md` |
| Mapa de stakeholders informal do PM | Registro das partes interessadas | `prumo-iniciacao/templates/registro-partes-interessadas.md` |
| Matriz de responsabilidade do squad | Matriz de responsabilidades (RACI) | `prumo-planejamento/templates/matriz-raci.md` |
| Alinhamento de propósito no kickoff | Declaração de visão do projeto | `prumo-iniciacao/templates/declaracao-visao-projeto.md` |
| Backlog + planning de sprint (adaptativo/híbrido) | Backlog e plano de iteração formal | `prumo-planejamento/templates/backlog-e-plano-iteracao.md` |

Cada template já traz sua própria nota de tailoring — leia-a antes de preencher. Mudança relevante
de linha de base usa `prumo-controle/templates/log-de-mudancas.md`. Mapa Vargas: `fluxo-vargas-pmbok6.md`. Gates:
`gates-de-validacao.md`. Custo vs. desenvolvimento: `controle-custos-e-desenvolvimento.md`. Riscos:
`mapeamento-de-riscos.md`.

## Tailoring: decidindo o nível de formalismo certo

Nem todo cliente PMBOK precisa do mesmo grau de rigor em cada artefato, e nem todo artefato da lista
acima merece o mesmo esforço. Tailoring é o processo de decidir, deliberadamente, o quanto de
formalismo cada peça de governança merece neste projeto específico — a alternativa (aplicar tudo no
máximo rigor, sempre) desperdiça esforço do squad sem gerar valor adicional para o cliente.

**Processo em 4 etapas:**
1. **Seleção da abordagem inicial** — o ponto de partida (mais preditivo ou mais adaptativo) dado o
   produto, o projeto e a cultura do cliente.
2. **Tailoring da organização** — ajuste do padrão de governança da consultoria/EGP ao contexto
   deste cliente específico, dentro do que a governança organizacional permite.
3. **Tailoring do projeto** — ajuste fino considerando a entrega, a equipe e a cultura deste projeto
   em particular.
4. **Melhoria contínua** — tailoring não é decisão única no kickoff; a equipe reajusta o nível de
   formalismo conforme aprende o que o cliente realmente cobra na prática.

**Diagnóstico — quando o sintoma indica que falta (ou sobra) tailoring:**

| Sintoma observado | Ajuste sugerido |
|---|---|
| Entregas de baixa qualidade recorrente | Adicionar mais ciclo de feedback e critério de aceite explícito, não só "revisar melhor" |
| Squad sem saber como prosseguir | Faltou orientação/contexto — reforçar comunicação da camada estratégica, não adicionar mais controle |
| Aprovações lentas travando entrega | Simplificar a cadeia de aprovadores para decisões abaixo de um limite de impacto definido |
| Muito trabalho em andamento ou muito descarte | Mapear o fluxo (ver métricas de fluxo) antes de adicionar processo novo |
| Cliente não engaja ou não dá feedback | Revisar se o canal e a cadência de comunicação são adequados antes de assumir desinteresse |
| Falta de visibilidade de progresso para o cliente | Verificar se as métricas certas estão sendo coletadas e relatadas com regularidade, não apenas adicionar mais reunião |
| Risco ou problema recorrente desviando o squad | Investigar causa-raiz — pode ser falha estrutural de processo, não falta de esforço da equipe |

**Regra prática:** todo processo, artefato ou aprovação usado deveria justificar seu custo em tempo
pelo valor rastreável que agrega ao cliente. Se não justificar, é candidato a simplificação — mesmo
que "seja o padrão PMBOK".

## Checklist mínimo de governança formal

Antes de dizer a um cliente PMBOK que o projeto "está sob controle", confirme que existe (mesmo que
em formato leve/ágil) pelo menos:

- [ ] Termo de abertura ou equivalente — quem autorizou, objetivo, patrocinador (`prumo-iniciacao/templates/termo-abertura-projeto.md`).
- [ ] Escopo macro decomposto (EAP ou backlog estruturado) — visível além da sprint atual.
- [ ] Linha de base de escopo (`prumo-planejamento/templates/estrutura-analitica-projeto.md`) e de **cronograma** (`prumo-planejamento/templates/linha-base-cronograma.md`) acordadas — ponto de referência para medir desvio.
- [ ] **Linha de base de custo** e regra de controle (EVM ou burn) — `prumo-custos/templates/linha-base-custos-e-evm.md`. Sem isso o projeto não está “sob controle”.
- [ ] Registro de riscos vivo, com mapa P×I e donos (`prumo-riscos/templates/registro-riscos.md`, `prumo-riscos/templates/matriz-probabilidade-impacto.md`).
- [ ] Log de mudanças para o que altera linha de base (`prumo-controle/templates/log-de-mudancas.md`).
- [ ] Registro de partes interessadas — quem são, o que esperam, quando foram engajados (`prumo-iniciacao/templates/registro-partes-interessadas.md`).
- [ ] Matriz de responsabilidades (RACI) — quem decide, executa, é consultado, é informado (`prumo-planejamento/templates/matriz-raci.md`).
- [ ] Processo de controle de mudanças — toda mudança relevante de escopo registrada e aprovada.
- [ ] Relatório de status com periodicidade definida — não apenas board informal (`prumo-controle/templates/relatorio-status.md`).
- [ ] **Aceite formal** das entregas (`prumo-gates/templates/termo-aceite-entrega.md`) — "parece pronto" não encerra entrega.
- [ ] **Atas com decisões nominais** (`prumo-gates/templates/ata-e-registro-decisoes.md`) — sem elas, quase toda decisão do projeto é "verbal" e, pela precedência de fontes, não é fato.
- [ ] Registro de lições aprendidas — atualizado ao final de cada onda/fase, não só no fim do projeto (`prumo-gates/templates/registro-licoes-aprendidas.md`).

Se algum item não existir, isso é, em si, um achado de auditoria de governança — trate-o com o
mesmo protocolo de Auditoria de aderência do `SKILL.md` (classifique como gap e proponha
encaminhamento, sem tom acusatório).
