# Template — Linha de Base de Cronograma

> Processos [P6] 6.1–6.6. Terceira linha de base, ao lado de escopo (`estrutura-analitica-projeto.md`)
> e custo (`linha-base-custos-e-evm.md`). **As três precisam fechar entre si**: o VP de cada
> período tem de corresponder aos pacotes previstos para aquele período. Divergência é achado de
> gate, não detalhe de planilha.

| **Projeto** | [Nome] |
|---|---|
| **Versão da linha de base** | [N] — aprovada em [data] por [patrocinador] |
| **Abordagem** | [Preditiva (marcos e caminho crítico) / Híbrida / Adaptativa (ondas e cadência)] |
| **Unidade de controle** | [Semana / sprint / mês] |
| **Calendário** | [Dias úteis, feriados, janelas de indisponibilidade, congelamento de produção] |

## 1. Marcos

| ID | Marco | Data-base | Tipo | Compromisso externo? | Origem |
|---|---|---|---|---|---|
| M-01 | | [AAAA-MM-DD] | Interno / Cliente / Contratual / Regulatório | Sim / Não | [contrato/ata] |

Marco contratual mal identificado é a origem mais comum de multa e de pleito. Marque-os.

## 2. Cronograma por pacote (roll-up da EAP)

| ID EAP | Pacote / épico | Time | Início | Fim | Duração | Predecessoras | Folga | **Crítico?** | VP do período |
|---|---|---|---|---|---|---|---:|---|---:|
| 1.1 | | | | | | | | Sim / Não | |

- **Regra dos 100%:** todo pacote da EAP aparece aqui, incluindo gestão, testes, correção e
  homologação. Trabalho que "não tem linha" é trabalho que vai estourar.
- **Predecessora com time externo** (plataforma/API, fábrica de testes, segurança) precisa de data
  de compromisso registrada em `matriz-impactos-dependencias.md`, não de estimativa do GP.

## 3. Caminho crítico

**Sequência crítica:** [IDs em ordem]
**Duração total:** [ ] · **Folga total do caminho:** [ ]

| Atividade crítica | Risco associado (ID) | Consequência de 1 semana de atraso |
|---|---|---|

> Só faz sentido comprimir (crashing/fast tracking) o **caminho crítico**. Acelerar atividade com
> folga gasta dinheiro sem antecipar entrega — ver `controle-custos-e-desenvolvimento.md` §7.

## 4. Premissas de capacidade

| Time | Alocação assumida (FTE/%) | Confirmada por | Período | Risco se não se confirmar |
|---|---|---|---|---|

Cronograma construído sobre capacidade não confirmada é premissa, não plano. Toda linha aqui sem
confirmação vira risco no `registro-riscos.md`.

## 5. Reserva de prazo

| Tipo | Quantidade | Onde está alocada | Critério de uso |
|---|---|---|---|
| Contingência de prazo (riscos identificados) | | [buffer de projeto / por pacote] | |
| Reserva de gerenciamento de prazo | | Fora da linha de base | Só patrocinador |

## 6. Controle (6.6) — medição do período

| Métrica | Valor | Nota |
|---|---|---|
| Marcos concluídos vs. planejados | | |
| Desvio no caminho crítico (dias) | | O indicador que realmente move a data final |
| Folga consumida (%) | | |
| IDP (SPI) | | **Perde sentido no trecho final** — ver §7 |
| Lead time P85 (se adaptativo) | | `metricas-fluxo-e-previsibilidade.md` |

## 7. Aviso sobre IDP no fim do projeto

O IDP converge para 1,0 no encerramento mesmo em projeto atrasado, porque VA e VP se igualam
quando todo o trabalho termina. **Nas fases finais, meça prazo por marcos e caminho crítico**, ou
use *Earned Schedule* — declarando que está usando ES.

## 8. Rebaseline

| Versão | Data | Motivo | Mudança aprovada (M-xx) | Aprovador |
|---|---|---|---|---|

Alterar datas sem passar por [P6] 4.6 é **rebaseline silencioso** — anti-padrão desta skill. A
linha de base antiga permanece registrada; comparação de desempenho sempre cita contra qual versão.

---

### Nota de Tailoring

**Adaptativo:** substitua §2 e §3 por cadência de iterações, roadmap de ondas e marcos externos —
mas mantenha §1 (marcos contratuais), §4 (capacidade) e §5 (reserva). **Preditivo/contratual:**
mantenha tudo, com caminho crítico explícito. Projeto pequeno: §1 + §2 resumida + §4 bastam.
Nunca dispense §1 e §4 — marco contratual e capacidade não confirmada são as duas causas
dominantes de estouro de prazo.
