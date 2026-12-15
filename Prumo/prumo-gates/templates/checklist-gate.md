# Template — Checklist de Gate

> Evidência do portão GA e G0–G4 (**modelo desta consultoria**, derivado de PMBOK 6/7 — não é um modelo
> definido pelo PMI). Copie a lista completa de `references/gates-de-validacao.md` e marque aqui só
> o gate vigente.

| **Projeto** | [Nome] |
|---|---|
| **Gate** | [GA / G0 / G1 / G1Q / G2 / G3 / G4] |
| **Data** | [AAAA-MM-DD] |
| **Facilitador (GP)** | [Nome] |
| **Revisor independente** | [PMO / QA de projeto / delegado do patrocinador] — ou `[SEM ASSEGURAÇÃO INDEPENDENTE]` |
| **Participantes** | [Nomes / papéis] |
| **Classificação** | [Interno / Confidencial — cliente / Restrito] |

## Limiares aplicados

| Parâmetro | Valor usado | Origem |
|---|---|---|
| Limite de custo `T` | | [calibrado no G1, ata DEC-xx / **default da skill**] |
| IDC de bloqueio / períodos | | |
| VA acumulado (maturidade do IDC) | | |
| Score de risco alto | | |
| Reserva vs. avanço (p.p.) | | |

> Se qualquer linha acima disser "default", **o veredito precisa declarar isso**. Limiar não
> calibrado é premissa, não regra acordada.

## Se o gate for GA — assunção de projeto em operação

<!-- Preencha este bloco APENAS em GA. Em qualquer outro gate, remova-o (Art. 8: omissão declarada). -->

| **Marco de assunção** | [AAAA-MM-DD] |
|---|---|
| **Evento que disparou** | [Troca de fornecedor, entrada da consultoria, decisão do comitê…] |
| **Fonte do marco** | [Ata, e-mail nominal, contrato — com data] |
| **Aprovado por** | [Nome do patrocinador] em [data] |
| **Fato de execução que justifica GA** | [Entrega em produção / time alocado / aceite / aditivo — com fonte] |
| **Gates declarados não aplicáveis** | [G1, G1Q… com a razão — gate pulado sem registro é lacuna] |

### Fontes conferidas

| Fonte | Estado | O que dela foi extraído |
|---|---|---|
| [arquivo, com caminho] | [Verificado / **Declarado, não encontrado** / Encontrado, ilegível] | [ ] |

### Inventário do não-sabido

<!-- É o produto principal deste gate. GA sem esta tabela preenchida não fecha. -->

| # | O que não foi possível reconstruir | Por que importa | Consequência de seguir sem | Dono | Prazo |
|---|---|---|---|---|---|
| 1 | | | | | |

## Veredito

| **Dimensão** | **🟢 / 🟡 / 🔴** | **Evidência (arquivo, ata ou métrica)** |
|---|---|---|
| Escopo / entrega | | |
| Prazo | | |
| **Custo (bloqueia a recomendação)** | | IDC + VA acumulado, ENT **com a fórmula declarada**, VNT, reservas |
| **Risco (bloqueia a recomendação)** | | Score máximo, altos sem resposta, residual, reserva vs. avanço |
| Qualidade / aceite | | Verificação 8.3 + aceite formal 5.5 |
| Mudanças em aberto | | |
| Asseguração independente | | |

**Recomendação do GP:** [Recomendo prosseguir / Prosseguir com ressalvas / Recomendo segurar]

**Base da recomendação:** [dimensões 🔴 e limiares usados]

**Alçada:** [o GP decide, conforme (fonte) / **é recomendação — a decisão é do patrocinador/CCB**]

## Decisão tomada

| Quem decidiu (nome + papel) | Decisão | Data | Coincide com a recomendação? |
|---|---|---|---|
| | | | Sim / **Não** |

<!-- Decisão contrária à recomendação: registrar em registro-questoes.md o risco aceito, a reserva
afetada e quem decidiu. Registrado, o assunto se encerra — não repita o argumento no gate seguinte. -->

**Desenvolvimento novo autorizado?** [Sim / Não] — se não, o que fica bloqueado e o que **segue**
(parar trabalho em curso destrói VA sem reduzir CR):

**Ressalvas, dono e prazo de correção:**

| ID | Ressalva | Dono | Prazo |
|---|---|---|---|

**Decisões pedidas ao patrocinador (com prazo):**

| # | Opção | Efeito no ENT | Efeito no prazo |
|---|---|---|---|

---

### Nota de Tailoring

G3 pode ser uma seção extra do relatório de status. G0, G1, G1Q e G4 merecem este arquivo separado
para auditoria. Exemplo completo de veredito G3 preenchido: `comum/exemplos-preenchidos.md` §3.
