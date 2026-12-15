# Template — Linha de Base de Custos e Valor Agregado

> Processos 7.3 Determinar o Orçamento e 7.4 Controlar os Custos. Domínio de Medição (PMBOK 7). **Artefato de prioridade alta.** Sem esta linha de base, o gate G1 não passa e G3 não tem contra o que controlar.

| **Projeto** | [Nome] |
|---|---|
| **Moeda** | [BRL / outro] |
| **Período de controle** | [Semana / sprint / mês] |
| **Versão da linha de base** | [N] — aprovada em [data] por [patrocinador] |

## 0. Marco de assunção — só quando o projeto foi assumido já em operação

<!-- Remova esta seção inteira em projeto aberto pelo rito de Abertura (Art. 8). -->

| **Marco de assunção** | [AAAA-MM-DD] — aprovado por [patrocinador] em [data], fonte [ata/e-mail] |
|---|---|
| **Natureza desta linha de base** | Linha de base **de partida** — não é rebaseline |

> **Declaração de corte.** Esta linha de base **não é** a linha de base original do projeto e **não a
> substitui**. Ela não afirma nada sobre custo incorrido, prazo consumido, escopo aceito ou decisões
> tomadas antes de [AAAA-MM-DD].
>
> **Não é rebaseline:** nada foi replanejado e nenhum desvio foi zerado — o desvio anterior não é
> reportado porque **não é conhecido**, e essa ausência é um achado registrado no inventário do
> não-sabido, não um resultado.

**Envelope remanescente:** [valor] — fonte: [contrato/OS, cláusula].
Sem fonte do saldo, **deixe vazio e registre no inventário**. Nunca subtraia do teto um consumo que não
tem fonte — é inventar o número mais importante do controle.

## 1. Orçamento (ONT / BAC)

<!-- Projeto assumido: o ONT aqui pode ser o ENVELOPE REMANESCENTE, não o orçamento do projeto inteiro.
Se for, rotule a linha como tal — e, sem orçamento total rastreável, marque
`[ONT TOTAL NÃO RASTREÁVEL]` e não apresente percentual de avanço do projeto. -->

| **Componente** | **Valor** | **Origem da estimativa** |
|---|---|---|
| Pacotes de trabalho / épicos da linha de base | | |
| Gestão do projeto | | |
| **Subtotal da linha de base (sem reservas)** | | |
| Reserva de contingência (riscos identificados) | | Ver registro de riscos / EMV |
| **ONT (linha de base de custo)** | | |
| Reserva de gerenciamento (fora da linha de base) | | Só patrocinador |

## 2. Distribuição no tempo (VP acumulado)

| **Período** | **VP do período** | **VP acumulado** | **Escopo planejado (marco / incremento)** |
|---|---|---|---|
| [P1] | | | |

## 3. Medição do período (G3)

| **Métrica** | **Valor** | **Fórmula / nota** |
|---|---|---|
| VP (PV) | | Trabalho planejado orçado |
| VA (EV) | | % completo verificável × orçado do pacote — não “sentimento” |
| CR (AC) | | Custo real (consultoria + terceiros + licenças do período) |
| VC (CV) = VA − CR | | |
| VPR (SV) = VA − VP | | |
| IDC (CPI) = VA / CR | | |
| IDP (SPI) = VA / VP | | |
| ENT (EAC) | | ONT / IDC se tendência persistir; senão justificar outra fórmula |
| EPT (ETC) | | |
| VNT (VAC) = ONT − ENT | | |
| IDPT (TCPI) | | (ONT − VA) / (ONT − CR) |

**Régua desta skill:** IDC < 0,90 sustentado **veta** desenvolvimento fora da linha de base até CCB.

## 4. Consumo de reservas

| **Tipo** | **Saldo inicial** | **Usado no período** | **Motivo (ID risco/mudança)** | **Saldo** |
|---|---|---|---|---|
| Contingência | | | | |
| Gerenciamento | | | | |

## 5. Trade-off desenvolvimento × custo (obrigatório)

| **Incremento proposto / em curso** | **Custo estimado** | **Cabe na VP do período?** | **Efeito no ENT** | **Decisão** (seguir / cortar / CCB) |
|---|---|---|---|---|
| | | | | |

## 6. Previsões e recomendações

[Uma página: o que o patrocinador precisa decidir. Sem jargão sem número.]

---

### Nota de Tailoring

Projeto pequeno: substitua EVM completo por tabela burn (orçado vs. real vs. % de escopo aceito). Não invente CPI. Projeto contratado por preço fixo ainda precisa de CR interno da consultoria — estouro interno é risco mesmo se o cliente não veja a planilha.
