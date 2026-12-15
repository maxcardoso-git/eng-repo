# Diagnóstico de Problema — [Título curto do problema]

> Ferramentas DIY Toolkit (Nesta) 08, 07, 09 e 10, traduzidas para projeto.
> Método e regras: `references/resolucao-de-problemas.md`. **Use só as seções que o problema
> exige** (§tailoring no fim) — as quatro juntas são para problema grande, caro ou recorrente.

| Campo | Valor |
|---|---|
| Solicitado por | [nome + papel] |
| Data | [AAAA-MM-DD] |
| Origem | [Questão Q-xx / Risco R-xx materializado / Solicitação / Achado de auditoria / Gate] |
| Facilitador (GP) | [ ] |
| Participantes | [quem contribuiu — diagnóstico de uma pessoa só é hipótese] |
| Ferramentas usadas | [08 · 07 · 09 · 10 — marque as aplicadas e justifique as omitidas] |
| Classificação | [Interno / Confidencial — cliente / Restrito] |

## 0. Pedido, necessidade e dor

| | |
|---|---|
| **O que foi pedido** | [literalmente] |
| **O que é preciso** | [o que resolveria a situação] |
| **O que dói, para quem, agora** | [a dor concreta e o afetado] |
| **O pedido veio com solução embutida?** | [Sim — qual / Não] |

> Se veio com solução embutida, **ela não entra neste documento como premissa**. Ela vira uma
> hipótese a testar na §4, junto com as outras.

---

## 1. Definição do problema (DIY 08)

| # | Pergunta | Resposta |
|---|---|---|
| 1 | Qual é a questão central e por que ela importa? | |
| 2 | Para quem é um problema? (pessoa/área/papel) | |
| 3 | Que fatores de contexto a moldam? (organizacional, contratual, cultural, técnico, político) | |
| 4 | Que evidência há de que vale o investimento? (dado, não impressão) | |

### 1.1 Reenquadramento — obrigatório

| Enquadramento | Formulação | Implicação na solução | Custo provável |
|---|---|---|---|
| Inicial | | | |
| Alternativo A | | | |
| Alternativo B | | | |

**Enquadramento adotado:** [qual] — **por quê:** [ ]
**Enquadramentos descartados e o motivo:** [registre; eles voltam em três meses]

> Um problema reenquadrado muda a solução e quase sempre muda o custo. Pular esta seção é o erro
> mais caro do diagnóstico.

---

## 2. Tour de experiência (DIY 07)

<!-- Omitir só se houver observação direta recente e registrada. Se não houve tour, preencher
apenas o bloco "Ressalva" abaixo e seguir. -->

| Campo | Registro |
|---|---|
| Foco do tour | |
| Data / duração / o que foi acompanhado | |
| **Práticas observadas** (o que de fato acontece) | |
| **Processo documentado** (o que deveria acontecer) | |
| **Diferença entre os dois** | ← *aqui costuma estar o problema* |
| Quem está envolvido | |
| Informação usada / **o que falta** | |
| Ferramentas e sistemas | |
| Ambiente (pressão, interrupções, turnos, distribuição) | |
| **O que funciona bem** | ← *não omita: diagnóstico só de defeito é enviesado* |
| O que não funciona / o que pode melhorar | |
| Notas e observações | |

**Ressalva (se não houve observação direta):** diagnóstico baseado em relato de terceiros, sem
tour. Peso da conclusão reduzido; recomenda-se observação antes de decisão de alto custo.

---

## 3. Diagrama de causas (DIY 09)

**Problema central:** [uma frase, do enquadramento adotado em §1.1]

### 3.1 Sintomas (o que se vê)

| Nível | Item | Como foi observado / medido |
|---|---|---|
| Direto | | |
| Subjacente | | |
| Fator contribuinte | | |

### 3.2 Causas (a razão pela qual acontece)

| ID | Nível | Causa | Categoria | Evidência | Influência (A/M/B) | Esforço p/ atacar (A/M/B) | Destino |
|---|---|---|---|---|---|---|---|
| C-01 | Direta | | pessoas / processo / sistema / dado / fornecedor / alçada / contrato / incentivo | | | | Risco R-xx / Questão Q-xx |
| C-02 | Subjacente | | | | | | |
| C-03 | Contribuinte | | | | | | |

> **Teste sintoma × causa:** se eliminar o item o problema **desaparece**, é causa; se ele apenas
> deixa de ser visível, é sintoma. Não procure causa-raiz única — problema grande tem raízes
> espalhadas.

### 3.3 Causas escolhidas para atacar

| Causa | Por que esta (influência × esforço) | Por que não as outras agora |
|---|---|---|
| | | |

**Máximo de 2 frentes.** Plano com doze ações é a forma educada de não fazer nada.

---

## 4. Teoria da mudança (DIY 10)

| Etapa | Conteúdo | **Premissa-chave** (o que acredito e não provei) |
|---|---|---|
| Problema | | |
| Público-chave | | |
| Ponto de entrada | | |
| Passos para a mudança | | |
| Efeito mensurável | | |
| Benefícios mais amplos | | |
| Objetivo de longo prazo | | |

**Partes interessadas desta mudança:** [quem precisa aprovar, apoiar ou ser avisado]

### 4.1 Efeito mensurável — com número, senão não é efeito

| Métrica | Linha de base (hoje) | Meta | Prazo | Quem mede | Fonte do dado |
|---|---|---|---|---|---|
| | | | | | |

### 4.2 Premissas-chave → risco

| Premissa | Se for falsa, o que acontece | Crítica? | Vira risco (ID) | Como validar antes | Até quando |
|---|---|---|---|---|---|
| | | Sim / Não | R-xx | | |

> Premissa cuja falsidade derruba a intervenção **não é nota de rodapé: é risco de alto impacto**,
> com dono e resposta.

---

## 5. Custo do problema × custo da intervenção

| | Estimativa | Base / fonte |
|---|---|---|
| **Custo de não fazer nada** (o problema custa quanto por período?) | | |
| **Custo da intervenção** | | |
| Efeito no ENT | | |
| Cabe na linha de base? | [Sim / Contingência / Mudança de linha de base] | |
| Riscos novos criados pela intervenção | [IDs] | |

> Intervenção que custa mais do que o problema é decisão de conforto, não de gestão.

---

## 6. Recomendação

**Recomendação do GP:** [o que fazer, em uma frase]

**Alternativas consideradas:**

| # | Alternativa | Custo | Prazo | Risco | Por que não foi a recomendada |
|---|---|---|---|---|---|
| A | Não fazer nada agora | | | | |
| B | | | | | |

**Alçada:** [decisão do GP, conforme (fonte) / **recomendação — decisão é do patrocinador/CCB**]

**Decisão tomada:** [quem, o quê, quando] — registrar em `ata-e-registro-decisoes.md`

**Reavaliação:** [data] — se o efeito mensurável de §4.1 não se mover até lá, o diagnóstico estava
errado e volta para a §1.

---

## 7. Encaminhamentos gerados

| Saída | Destino | ID | Dono | Prazo |
|---|---|---|---|---|
| Causa que pode piorar | `registro-riscos.md` | R-xx | | |
| Causa já causando dano | `registro-questoes.md` | Q-xx | | |
| Passo da mudança | EAP / cronograma | | | |
| Mudança de linha de base | `log-de-mudancas.md` | M-xx | | |
| Premissa-chave | `registro-premissas-restricoes.md` | | | |
| Métrica de efeito | `relatorio-status.md` | | | |

> Diagnóstico que não gera nenhuma linha nesta tabela não terminou.

---

### Nota de Tailoring

**Problema pequeno e localizado:** §0, §1 (com o reenquadramento) e §6 bastam — meia página.
**Causa desconhecida:** acrescente §3. **Relatos conflitantes:** acrescente §2 — é a seção que
resolve discussão sem dado. **Intervenção cara ou politicamente sensível:** as sete seções, com
§4.2 e §5 completas, porque é ali que a decisão será questionada depois.
**Nunca dispense** §1.1 (reenquadramento), §4.1 (efeito mensurável) e §7 (encaminhamentos): sem
elas o documento vira ensaio, não instrumento de gestão.
