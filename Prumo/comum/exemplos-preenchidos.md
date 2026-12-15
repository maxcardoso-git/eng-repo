# Exemplos preenchidos — o padrão de qualidade aceito

> **Leia antes do primeiro artefato de cada tipo.** Template mostra formato; exemplo mostra
> **padrão**. Os três exemplos abaixo usam o mesmo projeto fictício para serem comparáveis.
>
> **Projeto de referência:** integração de um novo canal de autoatendimento a três sistemas de
> billing legados. ONT = **R$ 2.000.000**. Tolerância de custo acordada no G1: **`T` = ±10% =
> R$ 200.000**. Período de controle: mensal. Nada aqui é dado real de cliente.

---

## 1. Risco bem escrito (vs. o que costuma aparecer)

### ❌ Como costuma vir

> "Risco: a integração pode atrasar. Probabilidade: alta. Impacto: alto. Ação: acompanhar de perto."

Sem causa, sem efeito mensurável, sem dono, sem gatilho. "Acompanhar de perto" não é resposta —
é a ausência de uma. Isto é achado de auditoria, não linha de registro.

### ✅ Como deve vir

| Campo | Conteúdo |
|---|---|
| **ID** | R-07 |
| **Causa → evento → efeito** | **Por causa de** a política de *rate limit* do gateway de APIs não estar definida para o volume previsto (premissa PR-03, não confirmada pela equipe de plataforma até hoje), **pode ocorrer** reprovação no teste de carga da homologação, **o que resultaria em** reciclo da arquitetura de integração, retrabalho de 3 squads e deslocamento da release de novembro. |
| **Tipo / Categoria** | Ameaça / Técnico-integração |
| **P (nota → valor)** | 4 → **65%**. Base: das 3 integrações anteriores com este gateway, 2 exigiram reciclo por política de limite. Fonte: relatório de fechamento dos projetos X e Y. *(Histórico vence a tabela de conversão.)* |
| **I custo (nota → valor)** | 4 → **R$ 150.000** (50–100% de `T`). Estimativa direta da equipe técnica: 3 squads × 2 sprints de retrabalho. Fonte: ata DEC-14. |
| **I prazo** | 4 — release comprometida (≈ 4 semanas) |
| **Score** | 4 × 4 = **16** → quadrante alto |
| **EMV** | 0,65 × R$ 150.000 = **R$ 97.500** |
| **Gatilho** | Plataforma não confirmar a política de limite até 2026-10-15, **ou** p95 do teste de carga > 200 ms no ambiente de integração. *(Evidência observável, com data e número.)* |
| **Dono** | Gerente da plataforma de APIs (nome) — aceito em 2026-09-30, ata DEC-14 |
| **Estratégia** | **Mitigar** |
| **Ação / custo da resposta** | Spike de validação de carga contra o gateway, com hipótese declarada, **teto de R$ 25.000**, prazo de 2 semanas e critério de conclusão (p95 medido sob 3× o volume previsto). |
| **Justificativa econômica** | Custo da resposta R$ 25.000 < EMV R$ 97.500. Resposta proporcional. |
| **Risco secundário** | O spike consome 2 semanas da equipe de plataforma, atrasando a entrega da API de consulta (novo risco R-19). |
| **Risco residual** | Com o spike concluído, P cai de 4 (65%) para 2 (20%) → EMV residual ≈ **R$ 30.000**, coberto por contingência. |
| **Status** | Ativo — resposta em execução |

**O que torna este risco utilizável:** cada número tem fonte, o gatilho é verificável por alguém
que não escreveu o risco, e a decisão econômica (mitigar vs. aceitar) está justificada.

---

## 2. Reserva de contingência calculada (não chutada)

Três riscos altos no registro, tratados como independentes:

| ID | P | Impacto (R$) | EMV = P×I | P(1−P)×I² |
|---|---:|---:|---:|---:|
| R-07 | 0,65 | 150.000 | 97.500 | 5,119 × 10⁹ |
| R-12 | 0,40 | 76.000 | 30.400 | 1,386 × 10⁹ |
| R-18 | 0,20 | 200.000 | 40.000 | 6,400 × 10⁹ |
| **Total** | | | **167.900** | **12,905 × 10⁹** |

```
media (P50) = Σ EMV                       = R$ 167.900
desvio (σ)  = raiz(12,905 × 10⁹)          = R$ 113.600

Reserva P80 ≈ 167.900 + 0,84 × 113.600    = R$ 263.300
Reserva P90 ≈ 167.900 + 1,28 × 113.600    = R$ 313.300
```

**Como reportar:**

> "Contingência proposta: **R$ 263 mil**, dimensionada em nível de confiança **P80** sobre 3 riscos
> altos independentes. A soma simples dos valores esperados seria R$ 168 mil — usar esse número
> como reserva deixaria metade dos cenários descoberta. Premissa: os três riscos são
> independentes; se o atraso do fornecedor Z afetar R-12 e R-18 simultaneamente, eles devem ser
> agrupados e a reserva recalculada."

**O erro que este exemplo evita:** apresentar R$ 168 mil como "a reserva". É o valor esperado
(≈ P50), não uma reserva — por construção, metade dos cenários estoura.

---

## 3. Veredito de gate (G3) com número, ressalva e alçada

**Dados do período (mês 4 de 12):** VP = R$ 800.000 · VA = R$ 680.000 · CR = R$ 790.000 ·
ONT = R$ 2.000.000 · contingência consumida = 60%.

| Métrica | Cálculo | Valor | Leitura |
|---|---|---|---|
| VA acumulado | 680/2.000 | **34%** | Acima de 15–20% ⇒ **IDC é gatilho válido**, não indicativo |
| VC | 680 − 790 | −R$ 110.000 | Estouro |
| IDC | 680/790 | **0,861** | 3º período consecutivo < 0,90 ⇒ **sustentado** |
| IDP | 680/800 | 0,850 | Válido aqui (projeto na metade; não é o trecho final) |
| ENT | ONT/IDC | **R$ 2.323.000** | **Fórmula: `ONT/IDC`** — o desvio é sistêmico (produtividade real abaixo da estimada em 3 períodos), não pontual |
| VNT | 2.000 − 2.323 | **−R$ 323.000** | Déficit previsto: 16% do ONT, **acima da tolerância `T` de 10%** |
| EPT | ENT − CR | R$ 1.533.000 | |
| IDPT(ONT) | 1.320/1.210 | **1,091** | Precisaria operar a 1,09 tendo operado a 0,86 — **recuperação improvável** |
| Reserva vs. avanço | 60% consumida − 34% de VA | **+26 p.p.** | Limite: +15 p.p. ⇒ 🔴 |

### Veredito

| Dimensão | 🟢🟡🔴 | Evidência |
|---|---|---|
| Escopo / entrega | 🟢 | 3 de 3 incrementos aceitos (`termo-aceite-entrega` TA-02..04) |
| Prazo | 🟡 | IDP 0,85; marco M-03 com 2 semanas de folga consumidas |
| **Custo (bloqueio)** | 🔴 | IDC 0,861 sustentado por 3 períodos; VNT −R$ 323 mil (16% > `T` = 10%) |
| **Risco (bloqueio)** | 🔴 | 2 riscos altos (R-07, R-18) sem resposta implementada; reserva 26 p.p. à frente do avanço |
| Qualidade / aceite | 🟢 | Sem defeito crítico aberto |
| Mudanças em aberto | 🟡 | M-05 e M-06 aguardando CCB há 3 semanas |
| Asseguração independente | 🟡 | Revisão do PMO do cliente em 2026-09-08 (ata DEC-21) |

**Resultado: RECOMENDO SEGURAR novo desenvolvimento fora da linha de base.**

**Base da recomendação:** custo 🔴 e risco 🔴. Limiares usados: **defaults desta skill** — a
calibração do G1 registrou apenas `T` = ±10%; os demais permanecem nos defaults (IDC 0,90 / 3
períodos / +15 p.p. de reserva).

**Alçada:** o GP não tem alçada para reter escopo já contratado (termo v2 não delega). Isto é
**recomendação**; a decisão é do patrocinador / CCB. *(Art. 2 da `CONSTITUICAO.md`.)*

**O que fica bloqueado na recomendação:** os épicos E-08 e E-09, ainda não iniciados.
**O que segue:** o trabalho já em curso da linha de base — parar no meio destrói VA sem reduzir CR.

**Decisões pedidas ao patrocinador (escolher pelo menos uma até 2026-09-20):**

1. **Cortar** escopo Could/Won't equivalente a R$ 320 mil da onda atual; ou
2. **Replanejar** a release de novembro, com novo ONT e nova linha de base (via [P6] 4.6); ou
3. **Injetar** R$ 350 mil (déficit + reserva recomposta), com origem declarada.

**Ressalvas com prazo:** destravar M-05/M-06 no CCB de 2026-09-15; implementar a resposta de R-07
(spike, teto R$ 25 mil) até 2026-09-30.

**Se a decisão for contrária:** registrar em `registro-questoes.md` quem decidiu, a data, o risco
aceito (VNT −R$ 323 mil) e o efeito na reserva. Registrado, o assunto se encerra — sem repetir o
argumento no comitê seguinte.

---

## 4. Trade-off custo × desenvolvimento ("só mais essa tela")

**Pedido:** tela de exportação em CSV, pedida pela área de operações no refinamento.
**Estimativa da equipe:** 120 h ≈ **R$ 42.000** (base: análoga a duas telas do mesmo módulo, ±25%).

| Passo do fluxo de decisão | Resposta |
|---|---|
| Está na EAP / backlog da linha de base? | **Não.** Não consta na EAP 1.x nem no pacote qualificado (rastreabilidade sem RF de origem). |
| Classificação | **Mudança de linha de base** — não é contingência: não existe risco identificado correspondente. |
| Cabe no VP do período? | **Não.** VP restante do período = R$ 90.000; já comprometido = R$ 85.000. |
| IDC maduro e com tendência ≥ 1? | **Não.** IDC 0,861 sustentado (§3), com VA = 34% (dado maduro). |
| Riscos novos mapeados? | Sim: R-21 (retrabalho de exportação por regra de LGPD não definida), P=3 → 40%, I=2 → R$ 36.000, EMV R$ 14.400. |

**Classificação: 🔴 vermelho.**

**Recomendação:** não desenvolver agora. Custo total do pedido = R$ 42.000 + R$ 14.400 de exposição
= **≈ R$ 56.400**, sobre um projeto que já projeta VNT de −R$ 323 mil.

**Alternativas apresentadas ao patrocinador (o GP nunca entrega só o "não"):**

| # | Alternativa | Efeito no ENT | Efeito no prazo | Observação |
|---|---|---|---|---|
| A | Trocar por escopo equivalente (remover o item Could C-11, R$ 45 mil) | Neutro | Neutro | Precisa de aceite do dono do C-11 |
| B | Adiar para a onda 2 | Zero agora | Nenhum | Registrar em `log-de-mudancas.md` como adiado, **não** como recusado — evita virar "esquecido" |
| C | Aprovar como aditivo de R$ 56.400 (custo + reserva do risco) | ENT +R$ 56.400 | +1 sprint | Contrato é preço fixo ⇒ exige aditivo formal, não "encaixe" |
| D | Entregar por *workaround* operacional (extração via relatório existente) | Zero | Zero | Resolve 80% da dor a custo ~zero; validar com operações |

**Recomendação do GP:** **D**, com **B** como plano de continuidade — resolve a necessidade real
sem consumir orçamento em déficit.

**A resposta errada, para contraste:** encaixar as 120 h "dentro da sprint" porque "cabe no time".
Cabe na capacidade e **não cabe no orçamento** — e sem registro vira *scope creep* que só aparece
na auditoria de aderência, quando já não há como recuperar.

---

## 5. O que estes exemplos têm em comum

1. Todo número tem **fonte** (ata, relatório, estimativa nomeada) ou está marcado como premissa.
2. Toda **fórmula é declarada** (qual ENT, qual nível de confiança, qual escala).
3. Todo veredito diz **de quem é a decisão** e se os limiares são calibrados ou defaults.
4. Todo "não" vem com **alternativas** e com o encaminhamento.
5. A linguagem descreve **causa operacional**, nunca pessoa.
