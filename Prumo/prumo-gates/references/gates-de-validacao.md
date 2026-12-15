# Gates de validação — modelo da consultoria (derivado de PMBOK 6 e 7)

> **Origem e status do modelo.** GA, G0, G1, G1Q, G2, G3 e G4 são **padrão desta consultoria**. Eles
> combinam os grupos de processo do PMBOK 6 (fluxo Vargas) com a verificação de resultados dos 8
> domínios do PMBOK 7, mas **o PMI não define esse conjunto de gates, nem essa numeração, nem
> esses critérios**. Ao apresentar a um PMO cliente, diga isso explicitamente: apresentar o modelo
> como exigência do PMI é insustentável em auditoria e derruba a credibilidade do resto do pacote.
>
> O que **é** PMI aqui: os processos citados ([P6] 4.1, 5.5, 7.4, 8.3, 11.7…), os domínios de
> desempenho ([P7]) e o conceito de revisão de fase com critérios de saída.

Template de evidência: `templates/checklist-gate.md`.

## Como conduzir um gate

1. Identifique o gate (GA, G0–G4 ou G1Q). Em status periódico, use G3. Projeto que o escritório
   está assumindo já em operação é GA — nunca G0.
2. Marque cada item com evidência (arquivo, ata, métrica) — "ok verbal" não passa.
3. Dimensões **Custo** e **Risco** bloqueiam a **recomendação**: 🔴 em qualquer uma delas impede o
   GP de recomendar prosseguir, mesmo com escopo verde. Não impede o patrocinador de decidir
   (Art. 2 da `CONSTITUICAO.md`).
4. Veredito: **Recomendo prosseguir** / **Prosseguir com ressalvas** (plano de correção datado) /
   **Recomendo segurar**.
5. Registre **quem decidiu**, não só o que o GP recomendou. Decisão contrária à recomendação vira
   registro de questão + risco aceito, e o assunto se encerra.
6. Segurar gera questão e, se mexer em linha de base, item no log de mudanças.

### Asseguração independente

Quem estimou, planejou e reportou **não deveria ser o único a validar**. Todo gate registra um
revisor independente (PMO, QA de projeto ou delegado do patrocinador). Sem ele, preencha
`[SEM ASSEGURAÇÃO INDEPENDENTE]` — é ressalva do gate, não detalhe administrativo.

### Calibração dos limiares (obrigatória no G1)

Todos os números deste arquivo são **default**. No G1, calibre com o patrocinador e registre no
plano de custos e no plano de riscos:

| Parâmetro | Default | Calibrado |
|---|---|---|
| Limite de custo `T` (tolerância) | ±10% do ONT | |
| Limite de prazo | ±2 sprints / 1 marco | |
| IDC de atenção / de bloqueio | 0,95 / 0,90 | |
| Períodos para "sustentado" | 3 períodos consecutivos | |
| VA mínimo para usar IDC como bloqueio | 15–20% | |
| Score de risco alto | ≥ 12 ou I(custo) ≥ 4 | |
| Nível de confiança da reserva | P80 | |
| Nº de riscos altos sem resposta que bloqueia | ≥ 2 | |

Enquanto não houver calibração registrada, os defaults valem — **e o veredito precisa dizer que
são defaults**.

> **Projeto assumido em operação sem G1 à frente:** a calibração é ratificada **na GA** e registrada na
> Parte B. Sem isso, todo veredito daquele projeto dirá "defaults" para sempre.

## GA — Assunção de projeto em operação ([P6] 4.1 adaptado)

> **Gate lateral.** Não tem posição fixa no ciclo de vida: aplica-se no momento em que o escritório assume
> um projeto que já está em curso. GA **não substitui** o gate seguinte — é a condição para que o seguinte
> tenha contra o que medir.
>
> **Não use GA em projeto que ainda não começou.** Contrato assinado com início futuro é projeto novo:
> vale G0. A GA exige ao menos um **fato de execução** com fonte — entrega em produção, time alocado com
> custo incorrido, aceite emitido ou aditivo assinado.

Pergunta que este gate responde: **"Podemos assumir a gestão deste projeto a partir de hoje — e com o quê,
exatamente?"**

- [ ] **Marco de assunção** datado, com o evento que o disparou e a fonte.
- [ ] **Fonte de mandato vigente** identificada — contrato, aditivo ou OS **em vigor hoje**, não o termo
      original. Sem nenhuma, `[SEM MANDATO RASTREÁVEL]`: o veredito máximo é *assumir com ressalvas*.
- [ ] **Alçada vigente registrada** (quem decide o quê hoje, a partir de qual valor).
      `[SEM ALÇADA FORMALIZADA]` é achado, e a partir dali todo veredito é recomendação (Art. 2).
- [ ] **Mapa de operabilidade** publicado: o que cada agente consegue fazer com as fontes que existem, e o
      que destrava cada 🔴. **Cada linha aponta a fonte verificada ou o item do inventário que falta.**
- [ ] **Linha de base de partida** publicada, **com a declaração de corte** (o que ela não afirma sobre o
      passado) escrita no corpo do artefato, não em nota de rodapé.
- [ ] **Inventário do não-sabido**: o que não foi possível reconstruir, cada item com dono, prazo e **a
      consequência de seguir sem ele**. É o produto principal deste gate (Art. 9).
- [ ] **Riscos de herança** nomeados: prazo contratual de notificação vencido ou correndo, entrega sem
      aceite formal, reserva sem saldo rastreável, dependência sem dono.
- [ ] **Biblioteca criada e migração concluída**, com a varredura de saúde e a conclusão (acervo confiável /
      com ressalvas / não confiável).

**Veredito:** *recomendo assumir* · *assumir com ressalvas* (com plano datado para o inventário) ·
*recomendo não assumir sem \<condição nomeada\>*.

**Bloqueia a recomendação em GA:** custo 🔴 ou risco 🔴 (Art. 5) · inventário do não-sabido ausente ·
linha de base de partida sem declaração de corte · fonte declarada pelo cliente e não localizada em item
de que o gate dependa.

### Onde a GA desemboca

| Situação na data do marco | Próximo portão |
|---|---|
| Ainda há fase a qualificar e autorizar | Rito de Qualificação → **G1Q** |
| Em execução, com cadência definida | Próximo Ciclo de controle → **G3** |
| Entrega iminente | **G2** |
| Projeto perto do fim | Encerramento → **G4** |

### Gates que ficaram para trás

Se G1 ou G1Q ficaram para trás, **declare a não aplicabilidade no checklist da GA**, com a razão. Gate
declarado não aplicável é tailoring (Art. 8); gate pulado sem registro é lacuna. **Não existe gate
retroativo** — assinar um portão sobre período que ninguém observou é violar o Art. 1 com uma assinatura
por cima.

## G0 — Iniciação ([P6] 4.1)

- [ ] Termo de abertura (ou equivalente aprovado) com objetivo, patrocinador, restrições.
- [ ] **Alçada do GP e do CCB registrada** (quem decide o quê, a partir de qual valor).
- [ ] Premissas e restrições iniciais registradas.
- [ ] Partes interessadas identificadas em nível inicial.
- [ ] Business case ou justificativa de investimento (quando o porte exigir) — **é a referência da
      revisão de benefício no G4**.
- [ ] Orçamento-teto ou ordem de magnitude explícita — "vamos vendo" não é G0.
- [ ] Riscos iniciais de investir vs. não investir nomeados.
- [ ] **Biblioteca do projeto criada** com `CATALOGO.md` e `HISTORICO.md`; artefatos pré-existentes
      migrados e catalogados.

## G1 — Planejamento da Qualificação ([P6] 4.2 + 7.3 + 11.5)

- [ ] Abordagem de desenvolvimento e ciclo de vida acordados (preditiva/híbrida/adaptativa).
- [ ] Kickoff `.md` aprovado e escopo inicial/a qualificar explícito.
- [ ] Fase de Qualificação com entregas, timebox, responsáveis e critérios G1Q.
- [ ] **Custo-teto da qualificação** aprovado: orçamento e contingência.
- [ ] Arquitetura, aplicações impactadas, plataforma/API, dados, segurança, operação e testes
      convocados — **com nome de responsável, não só de área**.
- [ ] **Mapa de riscos** com P×I, donos e respostas; apetite e limite definidos.
- [ ] **Escalas de impacto derivadas do limite `T`** (não a escala genérica).
- [ ] **Limiares calibrados** e registrados (tabela acima).
- [ ] Processo de mudança (quem aprova o quê, limiar de custo).
- [ ] RACI e plano de comunicações (mesmo que de uma página).
- [ ] Métricas definidas: no mínimo custo (VA/CR ou burn vs. orçamento) e risco (exposição), com a
      **regra de medição de VA** declarada.

## G1Q — Saída da Qualificação / recomendação de desenvolvimento

- [ ] Visão → RF/RNF → RT → componente/time → cenário de teste → item de desenvolvimento
      rastreáveis.
- [ ] Especificação funcional **aprovada pelo negócio** — com autor e aprovador nomeados, nenhum
      deles o GP.
- [ ] Definição arquitetural e especificação técnica revisadas pelos responsáveis técnicos.
- [ ] Aplicações, APIs/gateways, dados, infraestrutura, segurança, operação e legado impactados
      mapeados.
- [ ] Times internos/externos têm responsáveis, lead times e compromissos datados.
- [ ] Fábrica/equipe de testes participou; estratégia, ambientes, dados e desenhos preliminares
      definidos.
- [ ] DoR e DoD derivados das especificações funcional/técnica e da estratégia de testes.
- [ ] Fase de Desenvolvimento estimada, planejada e com **linha de base de custo** proposta.
- [ ] Riscos e dependências críticos possuem resposta, dono e reserva quando aplicável.
- [ ] Abordagem e classificação (projeto, projeto multi-time ou programa) confirmadas.

**Bloqueia a recomendação em G1Q:** impacto sistêmico desconhecido, time crítico sem compromisso,
requisito sem teste, especificação órfã, especificação sem autor/aprovador externos, custo sem
aprovação ou risco acima do limite.

## G2 — Execução / incremento ([P6] 4.3 + 8.3 + 5.5)

Cadeia de aceite correta: **8.3 Controlar a Qualidade → entregas verificadas → 5.5 Validar o
Escopo → entregas aceitas.** (8.2 Gerenciar a Qualidade é garantia de processo — não é o processo
que verifica a entrega.)

- [ ] Entrega do incremento identificada e rastreável ao pedido do cliente.
- [ ] Entregas **verificadas** (8.3) antes de irem para validação.
- [ ] Critérios de aceite verificáveis cumpridos (ou gaps listados).
- [ ] **Aceite formal registrado** (`templates/termo-aceite-entrega.md`) — não "parece pronto".
- [ ] Custo real do incremento registrado contra o planejado do incremento.
- [ ] Riscos do incremento revisados; novos riscos no registro.
- [ ] Nenhuma alteração fora do pacote qualificado entrou sem custo, risco e mudança aprovados.
- [ ] Testes unitários e automatizados integrados executados conforme estratégia.

> **Havendo marco de assunção:** entrega iniciada antes do marco tem o aceite limitado ao que foi
> **verificado agora** (8.3). O que não pôde ser verificado sai **nomeado** no termo de aceite —
> nunca presumido aceito por já estar em produção.

## G3 — Monitorar e controlar ([P6] 4.5, 4.6, 6.6, 7.4, 11.7)

- [ ] Status no formato combinado (escopo, prazo, **custo**, qualidade, riscos).
- [ ] IDC e IDP (ou burn + lead time) com tendência de pelo menos 3 períodos.
- [ ] **Maturidade do dado declarada**: VA acumulado < 15–20% ⇒ IDC é indicativo, não gatilho.
- [ ] Perto do encerramento, prazo medido por marcos/caminho crítico — **IDP degenera para 1,0**.
- [ ] Previsão ENT vs. ONT, **com a fórmula de ENT declarada**; se ENT > ONT, há plano (cortar,
      replanejar ou pedir verba) e IDPT(ONT) avaliado quanto à viabilidade.
- [ ] Log de mudanças atualizado; mudança em execução sem aprovação = achado.
- [ ] Riscos reavaliados na cadência; materializados viraram questões.
- [ ] Uso de reserva justificado (contingência vs. gerenciamento) e **comparado ao avanço**.
- [ ] Eventos passíveis de pleito/aditivo registrados e notificados no prazo contratual.
- [ ] **Varredura de saúde da biblioteca** executada (`biblioteca-do-projeto.md` §9): acervo
      confiável, órfãos e linhagens quebradas tratados, pendências com dono.

### Limiares de alerta (defaults — calibrar no G1)

| Indicador | Atenção | Bloqueia a recomendação de novo desenvolvimento |
|---|---|---|
| IDC | < 0,95 | < 0,90 por ≥ 3 períodos consecutivos, **com VA ≥ 15%** |
| IDP (fora do trecho final) | < 0,95 | < 0,90 no caminho crítico / release |
| Consumo de contingência | Consumo > avanço de VA em ≥ 15 p.p. | Esgotada sem replanejamento |
| Riscos no quadrante alto | 1 item sem dono ou sem resposta | **≥ 2** altos sem resposta e sem decisão de CCB |

> **Reserva se compara ao avanço, não ao calendário.** Consumir 50% da contingência com 80% de VA
> entregue é normal; consumir 50% com 20% de VA é sinal vermelho. Use a diferença em pontos
> percentuais entre consumo de reserva e avanço de VA.

> **Havendo marco de assunção:** IDC, IDP e ENT existem apenas **calculados a partir do marco**, e todo
> relato leva a etiqueta `desde <data do marco> — sem série anterior`. "Sustentado" conta 3 períodos
> **pós-marco**. Sem ONT total rastreável, **não se reporta percentual de avanço do projeto** —
> `[ONT TOTAL NÃO RASTREÁVEL]`. Misturar período anterior e posterior ao marco no mesmo índice é
> inventar série histórica.

## G4 — Encerramento ([P6] 4.7)

- [ ] Entregas aceitas formalmente (`templates/termo-aceite-entrega.md`).
- [ ] Relatório final (escopo, prazo, custo real vs. linha de base, riscos residuais).
- [ ] **Revisão de benefício contra o business case**: o resultado prometido foi obtido? Se ainda
      não é medível, **quem** mede, **quando** e **com qual métrica** — encerrar sem isso contradiz
      o princípio de enfoque no valor.
- [ ] Transição operacional / handover, com dono de cada risco residual.
- [ ] Lições aprendidas (não só retro informal).
- [ ] Contratos/aquisições encerrados ou com estado explícito; pleitos abertos resolvidos ou
      formalmente registrados.
- [ ] Reserva não usada tratada (devolver / registrar).
- [ ] **Biblioteca encerrada e transferida** ao destino combinado, com o `CATALOGO.md` como porta
      de entrada e as fontes externas de acesso perecível transcritas.

> **Havendo marco de assunção e sem business case original rastreável:** a revisão de benefício compara
> contra a **declaração de benefício de partida** registrada na GA, e diz explicitamente que cobre
> **apenas o período pós-assunção**. Reconstruir um business case retroativo para ter contra o que medir
> é inventar a régua depois da corrida (Art. 9).

## Verificação dos 8 domínios ([P7])

Não declare o projeto "sob controle" se não souber responder:

| Domínio | Evidência mínima |
|---|---|
| Partes interessadas | Último engajamento, expectativa atual e nível desejado vs. atual |
| Equipe | Capacidade vs. carga; sobrecarga vira custo e risco |
| Abordagem / ciclo de vida | Cadência acordada com o cliente, não só hábito do squad |
| Planejamento | Linhas de base vivas e **integradas entre si** (escopo-prazo-custo) |
| Trabalho | WIP protegido; mudanças no processo de controle |
| Entrega | Aceite formal; valor, não só output |
| Medição | Métricas que mudam decisão (custo + fluxo + risco) |
| Incerteza | Registro vivo; apetite; reserva com nível de confiança; residual conhecido |

## Relação com outros ritos do time

Gates G0–G4 são da governança do **projeto**. Cerimônias ágeis (planning, review, retro) alimentam
evidência, mas não substituem o portão. Se o time já tem um "go/no-go" interno, use-o como insumo —
a recomendação formal continua sendo deste gate.
