# Ata e Registro de Decisões — [Reunião / Comitê]

> **Por que este template existe:** o pacote inteiro exige "fonte" (contrato, **ata**, plano,
> e-mail, dado). Sem ata, a maior parte das decisões de projeto vira "verbal" — que, pela regra de
> precedência de fontes (Art. 1 da `CONSTITUICAO.md`), **não é fato, é premissa a validar**. Esta é a peça que
> transforma conversa em evidência auditável.

| Campo | Valor |
|---|---|
| Reunião / comitê | [Kickoff / Comitê semanal / Gate G_ / Revisão técnica] |
| Data e hora | [AAAA-MM-DD, HH:MM–HH:MM] |
| Local / canal | [ ] |
| Facilitador | [ ] |
| Redator da ata | [ ] |
| Classificação | [Interno / Confidencial — cliente / Restrito] |
| Versão | [N] — distribuída em [data] |

## 1. Participantes

| Nome | Papel | Organização | Presente | Delegou a |
|---|---|---|---|---|
| | | | Sim / Não / Parcial | |

**Ausências relevantes:** [quem faltou e qual decisão ficou sem o dono correto por causa disso]

## 2. Pauta e discussão

| # | Tema | Resumo objetivo da discussão | Fonte apresentada |
|---|---|---|---|
| 1 | | | [documento/versão, métrica, e-mail] |

Linguagem neutra: causa operacional, nunca culpa pessoal. Registre posições divergentes, não só
o consenso — divergência não registrada reaparece como retrabalho.

## 3. Decisões (a seção que dá valor jurídico e de auditoria à ata)

| ID | Decisão | **Quem decidiu** | Alçada da decisão | Impacto (escopo/prazo/custo/risco) | Reversível até |
|---|---|---|---|---|---|
| DEC-01 | | [nome + papel] | [dentro da alçada do GP / CCB / patrocinador] | | |

Regras:

- **Toda decisão tem um nome de quem decidiu**, não "o grupo decidiu".
- Decisão que mexe em linha de base **também** entra em `log-de-mudancas.md` — a ata registra, o
  log controla.
- Decisão contrária à recomendação do GP: registre a recomendação, a decisão e o **risco aceito**
  (Art. 2 da `CONSTITUICAO.md`). Não repita o argumento na ata.
- Decisão sem alçada identificada é uma pendência, não uma decisão.

## 4. Ações

| ID | Ação | Responsável (nome) | Prazo | Depende de | Estado |
|---|---|---|---|---|---|
| AC-01 | | | [AAAA-MM-DD] | | Aberta / Em curso / Concluída |

Ação sem nome e sem data é intenção, não ação.

## 5. Pendências e riscos levantados

| ID | Item | Tipo | Encaminhamento | Destino |
|---|---|---|---|---|
| P-01 | | Pendência / Risco / Questão | | `registro-riscos.md` / `registro-questoes.md` |

## 6. Contradições entre fontes identificadas

<!-- Preencher só quando houver. Ver precedência no Art. 1 da `CONSTITUICAO.md`. -->

| Fonte A | Fonte B | Divergência | Fonte que prevalece | Encaminhamento |
|---|---|---|---|---|
| | | | | |

## 7. Validação da ata

| Etapa | Responsável | Data |
|---|---|---|
| Distribuição | | |
| Prazo para contestação | | [ex.: 2 dias úteis] |
| Ata considerada aceita em | | |

> **Regra de aceite tácito:** declare o prazo. Sem contestação dentro dele, a ata é a fonte da
> verdade da reunião. Sem essa cláusula, a ata é apenas a anotação de uma pessoa.

---

### Nota de Tailoring

Daily e refinamento não geram ata — geram, no máximo, itens no board. Gere ata para: kickoff,
gates, comitês com patrocinador, reuniões com fornecedor/cliente e qualquer reunião que produza
decisão com impacto em escopo, prazo, custo ou risco. Em reunião curta, as seções 3 e 4 sozinhas
já cumprem o papel — o resto é opcional.
