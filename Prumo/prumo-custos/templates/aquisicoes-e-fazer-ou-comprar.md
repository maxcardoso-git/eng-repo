# Template — Aquisições, Fazer-ou-Comprar e Gestão Contratual

> Processos [P6] 12.1 Planejar, 12.2 Conduzir e 12.3 Controlar as Aquisições. Cobre também o
> instrumento que mais recupera margem em consultoria e que mais se perde por falta de registro
> tempestivo: **aditivo e pleito** (§5).

| Campo | Valor |
|---|---|
| Projeto | [Nome] |
| Tipo de contrato principal | [Preço fixo / Tempo e materiais / Custos reembolsáveis / Misto] |
| Classificação | [Interno / Confidencial — cliente / Restrito] |

## 1. Decisão fazer-ou-comprar

| Critério | Fazer internamente | Comprar / terceirizar |
|---|---|---|
| Custo direto no horizonte do projeto | | |
| **Custo total de posse** (manutenção, licença, suporte, saída) | | |
| Prazo até a primeira entrega | | |
| Capacidade e competência disponíveis hoje | | |
| Risco de integração e de dependência | | |
| Retenção de conhecimento crítico | | |
| Efeito em risco de custo (ID no registro) | | |

**Decisão:** [ ] · **Quem decidiu:** [nome + alçada] · **Data:** [ ] · **Fonte:** [ata DEC-xx]

> Comparar só a diária do fornecedor com o custo da hora interna é o erro clássico. Compare custo
> **total de posse** e risco de integração. Se a decisão for por EMV entre alternativas, use árvore
> de decisão (`mapeamento-de-riscos.md` §6.4).

## 2. Escopo contratado

| ID | Item / serviço | Critério de aceite | Entregável | Prazo | Valor | Contrato |
|---|---|---|---|---|---:|---|

**Explicitamente fora do contrato:** [a fronteira do escopo contratado é a origem de metade das
disputas — escreva-a]

## 3. Tipo de contrato e o que ele muda no controle

| Tipo | Quem carrega o risco de custo | O que o GP controla obrigatoriamente |
|---|---|---|
| **Preço fixo (PF)** | Fornecedor / consultoria | CR e IDC **internos**: o cliente não vê a planilha, mas o estouro é prejuízo próprio |
| **Tempo e materiais (T&M)** | Cliente | Burn contra o teto contratado; o teto é gatilho de risco, não meta |
| **Custos reembolsáveis** | Cliente | Comprovação de custo; taxa/incentivo; elegibilidade de despesa |

## 4. Administração do contrato ([P6] 12.3)

| Item | Registro |
|---|---|
| Gestor do contrato (cliente / fornecedor) | |
| SLA / níveis de serviço acordados | |
| Penalidades e bônus | |
| Cadência de medição e faturamento | |
| Documento que autoriza faturar | [`termo-aceite-entrega.md`] |
| Cláusulas de mudança e de rescisão | |
| Prazo contratual para **notificar** evento (§5) | [ex.: 5 dias úteis — **crítico**] |

## 5. Aditivo e pleito — recuperação de escopo e custo

**Aditivo:** alteração formal do contrato (escopo, prazo, valor), negociada e assinada.
**Pleito:** recomposição por evento **atribuível à outra parte** (decisão em atraso, ambiente
indisponível, requisito alterado, informação não fornecida).

Para sustentar qualquer um dos dois, é preciso ter, **desde o dia do evento**:

- [ ] Registro datado do evento e do impedimento (`registro-questoes.md`).
- [ ] **Notificação formal** dentro do prazo contratual (§4) — perder o prazo costuma extinguir o
      direito, mesmo com razão.
- [ ] **Nexo causal** entre o evento e o custo/prazo adicional (não basta o custo existir).
- [ ] Quantificação **separada** do trabalho original (horas, pacotes, CR isolado).
- [ ] Evidência do esforço de mitigação (o que se tentou antes de pleitear).

| ID | Evento | Data | Notificado em | Tipo | Impacto prazo | Impacto custo | Estado |
|---|---|---|---|---|---|---:|---|
| PL-01 | | | | Aditivo / Pleito | | | Registrado / Notificado / Em negociação / Acordado / Recusado |

> Descobrir isso no fim do contrato é tarde. Este é o principal instrumento de recuperação de
> margem em consultoria e o mais frequentemente perdido por registro intempestivo. Revise esta
> tabela **em todo G3**.

## 6. Riscos de aquisição

| ID | Causa → evento → efeito | P | I | Dono | Resposta |
|---|---|---:|---:|---|---|
| RAQ-01 | | | | | |

Riscos típicos: fornecedor único; lead time de contratação maior que a janela do projeto;
dependência de plataforma de terceiro; rotatividade na equipe alocada; incompatibilidade de
calendário (freeze de fim de ano).

## 7. Encerramento das aquisições (G4)

- [ ] Entregas do fornecedor aceitas formalmente.
- [ ] Pagamentos e retenções liquidados.
- [ ] Pleitos e disputas resolvidos ou com estado explícito no relatório final.
- [ ] Garantia, suporte e propriedade intelectual definidos.
- [ ] Acessos, credenciais e dados devolvidos ou revogados.
- [ ] Avaliação do fornecedor registrada (ativo organizacional para a próxima contratação).

---

### Nota de Tailoring

Projeto **sem contratação externa**: omita este artefato inteiro — mas registre no PGP que a
seção de aquisições foi omitida por não se aplicar (omissão declarada ≠ esquecimento).
Projeto com um único fornecedor: §2, §4 e §5 bastam. Contrato de preço fixo com o cliente:
§3 e §5 são obrigatórios mesmo que não haja subcontratação — o "fornecedor" é a sua própria
consultoria.
