# Controle de custos vs. desenvolvimento

Prioridade alta desta skill. Princípios: **administração diligente**, **enfoque no valor**,
**balanceamento de restrições** (domínio Trabalho). Processos [P6]: 7.1–7.4. Medição: valor
agregado ([P7] domínio Medição).

## Tese operacional

Desenvolvimento consome orçamento irreversível (a curva de custo da mudança sobe ao longo do
ciclo). **Mais código sem controle de custo é risco**, não avanço. O Gerente de Projeto só
**recomenda** build quando o incremento cabe na linha de base **ou** há mudança aprovada — a
decisão final é de quem tem alçada (Art. 2 da `CONSTITUICAO.md`).

## 1. Três caixas de dinheiro

| Caixa | Serve para | Não serve para |
|---|---|---|
| **Linha de base de custo (ONT/BAC)** | Trabalho autorizado no escopo | Extra "porque o PO pediu no refining" |
| **Reserva de contingência** | Riscos **identificados** que se materializam | Feature nova; débito técnico opcional |
| **Reserva de gerenciamento** | *Unknown unknowns*; só com aprovação do patrocinador | Estouro crônico de estimativa |

`ONT = pacotes da linha de base + contingência`. Reserva de gerenciamento fica **fora** da linha de
base (controle do patrocinador). `Orçamento total autorizado = ONT + reserva de gerenciamento`.

## 2. Fluxo de decisão (obrigatório)

```
Pedido de desenvolvimento
        │
        ▼
Está na EAP/backlog da linha de base? ──não──► mudança: log + custo + risco → CCB
        │ sim
        ▼
Cabe no orçamento do incremento (VP do período)?
        │ não → 🟡/🔴 (contingência ou replanejamento)
        ▼ sim
IDC maduro (§4) e com tendência ≥ 1, ou há plano de recuperação?
        │ não → recomendação de segurar novo escopo até recuperar ou cortar
        ▼
Riscos novos do build mapeados? ──não──► mapear antes de recomendar
        │ sim
        ▼
Recomendar o incremento e registrar CR quando executar
```

## 3. Estimar (7.2) com honestidade

- Decomponha até o pacote/história; não estime "o projeto" num único número.
- Separe: trabalho de produto, retrabalho esperado, integração, teste, gestão.
- Declare a base da estimativa (análoga, paramétrica, três pontos/PERT, bottom-up) e a incerteza (±%).
- Incerteza alta ⇒ **não** transforme a estimativa em compromisso; use faixa e contingência.
- Quem estima é quem executa. O GP consolida e desafia a base, não substitui o número.

## 4. Controlar (7.4) — fórmulas e legenda PT-PMI

| Sigla PT | Nome por extenso | EN | Fórmula | Leitura |
|---|---|---|---|---|
| VP | Valor Planejado | PV | orçado do trabalho **planejado** até agora | O que deveria estar feito, em valor |
| VA | Valor Agregado | EV | orçado do trabalho **realmente** concluído | Progresso em dinheiro |
| CR | Custo Real | AC | custo incorrido | O que já saiu do caixa |
| VC | Variação de Custos | CV | VA − CR | < 0 = estouro |
| VPR | Variação de Prazos | SV | VA − VP | < 0 = atrasado em valor |
| IDC | Índice de Desempenho de Custos | CPI | VA / CR | < 1 = ineficiente em custo |
| IDP | Índice de Desempenho de Prazos | SPI | VA / VP | < 1 = atrasado (ver §5) |
| ONT | Orçamento No Término | BAC | linha de base de custo | Referência |
| ENT | Estimativa No Término | EAC | ver §4.2 | Previsão de custo final |
| EPT | Estimativa Para Terminar | ETC | ENT − CR | Quanto ainda vai gastar |
| VNT | Variação No Término | VAC | ONT − ENT | Superávit ou déficit previsto |
| IDPT | Índice de Desempenho Para Término | TCPI | ver §4.3 | Eficiência **necessária** daqui pra frente |

### 4.1 Maturidade do dado — antes de usar IDC como gatilho

**Não bloqueie desenvolvimento com base em IDC antes de ~15–20% de VA acumulado.** Com VA pequeno,
o índice oscila violentamente e não é preditivo. Antes desse ponto, reporte o IDC como
*indicativo*, com a ressalva explícita, e decida por burn e por marcos.

"Sustentado" = **no mínimo 3 períodos de controle consecutivos** na mesma direção (default;
calibrar no G1).

VA precisa de regra de medição definida no plano de custos (0/100, 50/50, marcos ponderados,
% físico verificável). **"% que o time acha que fez" não é VA.**

### 4.2 As quatro fórmulas de ENT — escolha e justifique

| Fórmula | Premissa | Quando usar |
|---|---|---|
| `ENT = ONT / IDC` | O desempenho de custo atual persiste | Default; desvio sistêmico (estimativa ruim, produtividade real menor) |
| `ENT = CR + (ONT − VA)` | O desvio foi pontual; o resto sai conforme o orçado | Causa isolada e encerrada (ex.: uma multa, um retrabalho único) |
| `ENT = CR + EPT bottom-up` | A estimativa original não vale mais | Replanejamento; linha de base perdeu aderência |
| `ENT = CR + (ONT − VA) / (IDC × IDP)` | Custo **e** prazo continuam pressionando | Projeto atrasado que consome custo para recuperar |

**Nunca apresente ENT sem dizer qual fórmula foi usada e por quê.**

### 4.3 IDPT — duas versões, e a que importa

- `IDPT(ONT) = (ONT − VA) / (ONT − CR)` — eficiência necessária para terminar **no orçamento
  original**.
- `IDPT(ENT) = (ONT − VA) / (ENT − CR)` — eficiência necessária para terminar na **previsão atual**.

Quando `ENT > ONT`, a versão ONT é a única que responde "dá para voltar ao orçado?", e um
`IDPT(ONT)` acima de ~1,10 quando o IDC histórico é 0,90 significa, na prática, **não dá** — leve
isso ao patrocinador em vez de prometer recuperação.

### 4.4 Sem EVM formal

Projeto pequeno/adaptativo: use **burn de orçamento** (CR / ONT) + **escopo aceito vs. planejado do
incremento** + lead time. Não finja CPI sem VP/VA/CR.

### 4.5 Sem histórico: medir a partir do marco de assunção

Projeto assumido em operação, cujo passado não é reconstituível. A referência é a **linha de base de
partida**, ancorada no **marco de assunção**.

**Linha de base de partida ≠ rebaseline.** *Rebaseline* substitui uma linha de base **rastreável** e exige
mudança aprovada em CCB — fazê-lo em silêncio para "zerar" o IDC é anti-padrão. *Linha de base de partida*
se cria onde **não há** linha de base rastreável, é aprovada no GA pelo patrocinador e carrega a declaração
de corte. **Havendo linha de base rastreável, o caminho é mudança aprovada — não marco de assunção.**

> **Declaração de corte** — vai no corpo do artefato, não em nota de rodapé:
>
> Esta linha de base **não é** a linha de base original e **não a substitui**. Não afirma nada sobre custo
> incorrido, prazo consumido, escopo aceito ou decisões tomadas antes de `<data do marco>`.
> **Não é rebaseline:** nada foi replanejado e nenhum desvio foi zerado — o desvio anterior não é reportado
> porque **não é conhecido**, e essa ausência é achado registrado, não resultado.

**A armadilha:** o **envelope remanescente não se calcula** subtraindo do teto um consumo que não tem
fonte. Sem fonte do saldo, o campo fica **vazio** e vira item do inventário do não-sabido. Subtrair aqui é
inventar o número mais importante do controle.

| Métrica | Pode? | Como declarar |
|---|---|---|
| Burn do remanescente (CR/ONT) | **Sim** | CR contado do marco; ONT = envelope remanescente **com fonte**. Etiqueta `desde <marco>` |
| VP, VA | **Sim, pós-marco** | Só sobre pacotes do escopo remanescente, com a regra de medição de VA declarada no GA |
| IDC / IDP | **Só depois** de 3 períodos pós-marco **e** VA ≥ 15–20% **do remanescente** | Etiqueta obrigatória `IDC desde <data> — sem série anterior`. Antes disso é indicativo, não gatilho (§4.1) |
| ENT | **Sim, com escopo declarado** | É `ENT(pós-marco)` — do remanescente, não do projeto. As quatro fórmulas de §4.2 continuam valendo. **Somar ao custo passado é proibido** enquanto o CR anterior não tiver fonte |
| VNT, IDPT | **Sim, pós-marco** | Mesma etiqueta; `IDPT(ONT)` usa o envelope remanescente |
| ONT do projeto inteiro | **Não**, salvo fonte contratual | `[ONT TOTAL NÃO RASTREÁVEL]` — e o relatório **não apresenta percentual de avanço do projeto** |
| Variação contra o plano original | **Não** | Não existe plano original rastreável. É item do inventário, com dono e prazo |
| Consumo de reserva vs. avanço | **Só com saldo de reserva com fonte** | Sem fonte: "sem reserva rastreável" — que é, em si, candidato a risco 🔴 |

**Misturar período anterior e posterior ao marco no mesmo índice é inventar série histórica.** Se alguém
pedir "o IDC do projeto", a resposta é o IDC pós-marco com a etiqueta, e a explicação de por que o outro
não existe.

## 5. Limites do IDP (e o que usar no lugar)

O IDP **converge para 1,0 no fim do projeto mesmo em atraso**, porque VA e VP se igualam quando
todo o trabalho é concluído. Consequência prática: nas últimas fases, IDP verde não significa nada.

- Perto do encerramento, meça prazo por **marcos, caminho crítico e datas de release**, não por IDP.
- Se o PMO exigir índice de prazo confiável até o fim, use **Earned Schedule** (ES): IDP(t) = ES / AT,
  onde ES é o instante do cronograma em que o VA atual era o VP planejado, e AT é o tempo decorrido.
  Declare quando estiver usando ES em vez de IDP clássico.

## 6. Trade-offs típicos (desenvolvimento × custo)

| Pressão | Resposta correta | Resposta errada |
|---|---|---|
| "Só mais essa tela" | Custo do incremento + risco + log se fora da base | Encaixar calado no sprint |
| Atraso | Cortar Could/Won't; **compressão** (§7); replanejar release; verba via CCB | Horas extras eternas (sobe CR, IDC cai) |
| Dívida técnica | Tratar como investimento: custo agora vs. risco/custo futuro | "Depois a gente vê", sem registro |
| Acelerar com mais gente | Recalcular CR, comunicação e onboarding; Lei de Brooks | Lotear time e esperar o IDC melhorar |
| Fornecedor / fazer-ou-comprar | Custo total de posse + risco de integração (`templates/aquisicoes-e-fazer-ou-comprar.md`) | Olhar só a diária |

## 7. Compressão de cronograma — as duas opções, com o preço de cada uma

| Técnica | O que é | Custo | Risco introduzido |
|---|---|---|---|
| **Compressão (crashing)** | Adicionar recurso às atividades do caminho crítico | **Sobe CR**; retorno decrescente (Brooks) | Queda de IDC; sobrecarga; qualidade |
| **Paralelismo (fast tracking)** | Executar em paralelo o que era sequencial | Custo direto menor | **Sobe risco e retrabalho**; dependências mal resolvidas |

Regra: compressão sem recálculo de ENT e sem novo risco registrado não é decisão, é torcida.
Compressão só vale no **caminho crítico** — acelerar atividade com folga gasta dinheiro sem
antecipar nada.

## 8. Aquisições e contrato (o que o tipo de contrato muda no controle)

| Tipo | Quem carrega o risco de custo | Efeito no controle |
|---|---|---|
| **Preço fixo (PF)** | Fornecedor / consultoria | O cliente não vê a planilha, mas **o estouro interno é seu prejuízo**: mantenha CR e IDC internos mesmo assim |
| **Tempo e materiais (T&M)** | Cliente | Controle por teto contratado e por burn; teto é gatilho de risco |
| **Custos reembolsáveis** | Cliente | Exige comprovação de custo e taxa/incentivo bem definidos |

**Pleito e aditivo.** Em contrato fechado, escopo adicional legítimo se recupera por **aditivo**
(mudança contratual) ou **pleito** (evento atribuível ao cliente: atraso em decisão, ambiente
indisponível, requisito alterado). Para sustentar qualquer um dos dois é preciso, desde o começo:

- registro datado do evento e do impedimento (`registro-questoes.md`);
- notificação formal ao cliente no prazo previsto em contrato;
- nexo causal entre o evento e o custo/prazo adicional (não basta o custo existir);
- quantificação separada do trabalho original.

Descobrir isso no fim do contrato é tarde. Este é o principal instrumento de recuperação de margem
em consultoria — e o mais frequentemente perdido por falta de registro tempestivo.

## 9. Relato ao cliente

Sempre nesta ordem: **custo** (VC, IDC, ENT com a fórmula declarada) → **risco** (exposição e
reserva, com nível de confiança) → prazo → escopo entregue. Progresso de story points sozinho é
incompleto. Expanda a sigla na primeira ocorrência (§4) — jargão sem legenda não é rigor.

## 10. Anti-padrões de custo

- Percentual de tarefas concluídas como proxy de valor (armadilha de medição).
- Usar contingência para scope creep; usar reserva de gerenciamento como verba de feature.
- Rebaseline silencioso para "zerar" o IDC.
- ENT apresentado sem dizer qual das quatro fórmulas foi usada.
- IDC como bloqueio com VA imaturo (< 15–20%).
- IDP ≈ 1,0 no fim do projeto lido como "no prazo" (§5).
- Comprimir cronograma fora do caminho crítico.
- Autorizar épico novo no meio de contrato fechado sem [P6] 4.6 — e sem avaliar aditivo/pleito (§8).
- Chamar de linha de base de partida um rebaseline: havendo linha de base rastreável, o caminho é
  mudança aprovada (§4.5).
- Calcular envelope remanescente subtraindo do teto um consumo sem fonte (§4.5).
- Calcular IDC sobre período que mistura antes e depois do marco de assunção (§4.5).
