# Mapeamento de riscos

Prioridade alta. Princípio PMBOK 7: **otimize as respostas aos riscos**. Domínio: **Incerteza**.
Processos [P6]: 11.1–11.7.

Risco = evento ou condição **incerta** que, se ocorrer, afeta objetivos (positivo = oportunidade,
negativo = ameaça). Questão = risco que **já ocorreu** (ou problema atual) — vai para
`templates/registro-questoes.md`.

## 1. Apetite e limite (antes da lista — e antes das escalas)

- **Apetite:** quanto de incerteza o patrocinador aceita em troca de valor.
- **Limite (tolerância):** variação aceitável em torno do objetivo. Ex.: custo ±10%, prazo
  ±2 sprints, disponibilidade 99%.
- Limite mais estreito ⇒ mais riscos caem no quadrante que exige resposta (não "aceitar").

Risco **geral** do projeto: exposição agregada (não a soma cega dos IDs). Informe nível + tendência.

> **Regra de consistência.** A escala de impacto é **derivada do limite**, nunca fixa. Uma escala
> cujo grau 4 já estoura sozinho a tolerância total do projeto está errada — ela transforma
> qualquer risco médio em crise e destrói a capacidade de priorizar.

## 2. Ciclo operacional (nunca pule 11.2 e 11.3)

| Processo [P6] | Pergunta | Saída nesta skill |
|---|---|---|
| 11.1 Planejar | Cadência, papéis, escalas, limiares | `templates/plano-gerenciamento-riscos.md` |
| 11.2 Identificar | O que pode acontecer e **por quê** | Linhas no `templates/registro-riscos.md` |
| 11.3 Qualitativa | P×I, urgência, proximidade | `templates/matriz-probabilidade-impacto.md` |
| 11.4 Quantitativa | Quanto em dinheiro/prazo (se material) | EMV, faixa de ENT, reserva (§6) |
| 11.5 Respostas | O que faremos **agora** | Estratégia + ação + custo da resposta |
| 11.6 Implementar | A ação saiu do papel? | Status da resposta |
| 11.7 Monitorar | Mudou P, I ou contexto? | Revisão; auditoria; novos riscos |

## 3. Estrutura de um risco identificável

Use causa → evento incerto → efeito:

> **Por causa de** [causa / premissa frágil], **pode ocorrer** [evento], **o que resultaria em**
> [efeito no objetivo, em custo/prazo/escopo].

Proibido: "atraso no projeto", "problemas técnicos", "o cliente pode mudar de ideia" sem causa e
efeito mensurável. Exemplo de risco bem escrito: `exemplos-preenchidos.md` §1.

## 4. Categorias (RBS leve)

- **Técnico / produto** — arquitetura, integração, qualidade, débito.
- **Execução** — capacidade, dependência entre squads, estimativa.
- **Organizacional** — decisões lentas, rotatividade, conflitos de prioridade.
- **Externo** — regulatório, fornecedor, terceiros, mercado.
- **Custo** — taxa, câmbio, escopo oculto, retrabalho (sempre cruzar com [P6] 7.4).

## 5. Escalas — ordinal **e** a conversão que a torna calculável

O erro clássico é ter escala ordinal (1–5) e, na hora de quantificar, chutar a probabilidade.
As duas tabelas abaixo são **obrigatórias**: sem elas, não existe EMV nem contingência defensável.

### 5.1 Probabilidade — ordinal → percentual

| Nota | Significado | Faixa | **Valor de cálculo** |
|---|---|---|---|
| 1 | Raro | ≤ 10% | **5%** |
| 2 | Pouco provável | 10–30% | **20%** |
| 3 | Possível | 30–50% | **40%** |
| 4 | Provável | 50–80% | **65%** |
| 5 | Quase certo | > 80% | **90%** |

Se o time tiver base histórica (ex.: "esse fornecedor atrasou em 4 das últimas 6 entregas"), use o
percentual observado e registre a fonte. Histórico **sempre** vence a tabela.

### 5.2 Impacto — derivado do limite de custo `T` acordado no §1

Seja `T` = tolerância de custo aprovada (ex.: 10% do ONT).

| Nota | Custo (fração de `T`) | **Valor de cálculo** | Prazo | Escopo/qualidade |
|---|---|---|---|---|
| 1 | < 10% de `T` | 5% de `T` | Folga absorve | Cosmético |
| 2 | 10–25% de `T` | 18% de `T` | Marco interno | Workaround |
| 3 | 25–50% de `T` | 38% de `T` | Marco cliente em risco | Recorte visível |
| 4 | 50–100% de `T` | 75% de `T` | Release comprometida | Objetivo parcialmente perdido |
| 5 | > `T` (estoura sozinho a tolerância) | 150% de `T` (ou estimativa direta) | Falha de compromisso contratual | Objetivo principal perdido |

**Exemplo de instanciação.** ONT = R$ 2.000.000, `T` = ±10% = R$ 200.000. Então: I=1 ≈ R$ 10 mil ·
I=2 ≈ R$ 36 mil · I=3 ≈ R$ 76 mil · I=4 ≈ R$ 150 mil · I=5 ≥ R$ 200 mil.

Sempre que possível, **substitua o valor de cálculo pela estimativa direta em R$** do risco
específico, com fonte. A tabela é o piso metodológico, não o teto.

**Score = P × I.** Quadrante alto: score ≥ 12 **ou** impacto de custo ≥ 4 (defaults — calibrar no
G1). Custo da resposta deve ser < impacto esperado (P × impacto monetário). Se não for, documente
**aceitar** e reserve.

## 6. Quantificação (11.4) e dimensionamento da contingência

### 6.1 EMV por risco

`EMV_i = P_i (decimal, §5.1) × Impacto_i (R$, §5.2)`

### 6.2 A soma de EMV **não é** a reserva

`Σ EMV` é o **valor esperado** da exposição — aproximadamente o P50. Metade dos cenários fica
acima dele. Usar `Σ EMV` como contingência é subdimensionar a reserva por construção.

### 6.3 Reserva por nível de confiança (método padrão desta skill)

Para riscos binários e razoavelmente independentes:

```
media  (P50) = Σ [ P_i × I_i ]
desvio (σ)   = raiz( Σ [ P_i × (1 − P_i) × I_i² ] )

Reserva P80 ≈ media + 0,84 × σ
Reserva P90 ≈ media + 1,28 × σ
```

Declare sempre **qual nível de confiança** foi usado e que a premissa é de independência.
Riscos correlacionados (ex.: três riscos que dependem do mesmo fornecedor) devem ser agrupados em
um único risco composto antes do cálculo, ou a reserva sai otimista.

### 6.4 Quando o porte exige mais que a fórmula

| Técnica | Use quando | Saída |
|---|---|---|
| **Simulação de Monte Carlo** | Orçamento/prazo material, muitas incertezas, distribuições conhecidas | Curva S; ONT/prazo em P50/P80/P90 |
| **Árvore de decisão** | Decisão com alternativas e resultados incertos (fazer/comprar, plataforma A/B) | EMV por caminho; alternativa recomendada |
| **Análise de sensibilidade (tornado)** | Precisa saber **qual** variável domina a incerteza | Ranking de variáveis por influência |
| **Estimativa de três pontos (PERT)** | Incerteza concentrada em poucos pacotes | Faixa e desvio por pacote |

Se nenhuma dessas foi feita e o projeto é material, isso é uma **lacuna declarada** no registro —
não um silêncio.

## 7. Estratégias de resposta

**Ameaças:** evitar · mitigar · transferir · aceitar (ativa, com reserva / passiva).
**Oportunidades:** explorar · melhorar · compartilhar · aceitar.

Resposta **proporcional** ao score e **oportuna**. Toda resposta tem dono, prazo, custo e um
**risco secundário** verificado (a resposta cria risco novo?) e um **risco residual** declarado
(o que sobra depois da resposta).

## 8. Mapa visual mínimo

Sempre que mapear, produza:

1. Lista no registro (ID, causa-evento-efeito, P, I, score, dono, gatilho, resposta, custo da
   resposta, residual, status).
2. Matriz 5×5 com os IDs plotados.
3. Top 5 por score **e** top 5 por impacto de custo (podem diferir).
4. Reserva calculada (§6.3) com o nível de confiança declarado.
5. Riscos de **desenvolvimento extra** (cada épico novo = pelo menos um risco de custo/retrabalho).

## 9. Gatilhos e cadência

- Revisão no planning, após incidente, após mudança aprovada e no G3.
- Gatilho = evidência observável (IDC < 0,90 em 3 períodos; fornecedor > 5 dias; premissa
  invalidada). Gatilho sem métrica observável não é gatilho.
- Sem dono = risco não gerenciado (achado de auditoria).

## 10. Relação desenvolvimento × risco

Antes de recomendar build: o incremento **reduz** um risco alto (ex.: spike que quebra incerteza)
ou **cria** risco de custo? Spike com teto de custo, hipótese e critério de conclusão é resposta
válida (mitigar incerteza). Feature opcional com score alto de ameaça de custo = 🟡/🔴 no protocolo
de custos.
