# Checklist de Documentação de Projeto

Use antes de entregar qualquer artefato (termo, plano, status, riscos, mudança, relatório final).
Este checklist também se aplica **ao próprio pacote da skill** — se ele não passar aqui, não pode
cobrar de ninguém.

## 0. Biblioteca, identidade e linhagem

- [ ] Está **dentro da biblioteca do projeto**, na pasta do tema correto (Art. 4 da `CONSTITUICAO.md`)?
- [ ] Nome no padrão `AAAA-MM-DD_<tipo>_v<N>.md`, com a data **de inclusão desta versão**?
- [ ] **Cabeçalho de proveniência** completo no topo (ID, tema, versão, data, motivador,
      documentos-base, substitui, gate, autor/aprovador, classificação)?
- [ ] **Motivador** diz o que aconteceu no mundo (gate, mudança, decisão, risco, cadência,
      exigência contratual) — e não "atualização"?
- [ ] **Documentos-base citam ID + versão**? (Base vazia só é legítima em termo/visão.)
- [ ] Já existia versão anterior? Nasceu como `v(N+1)`, com a anterior movida para "Versões
      superadas" — **sem sobrescrever o arquivo antigo**?
- [ ] **Linha no `CATALOGO.md`** criada no mesmo ato?
- [ ] **Linha no `HISTORICO.md`** com o evento correspondente?
- [ ] **Varredura de derivados** feita: quem se apoiava na versão anterior foi classificado em
      `continua válido` / `precisa de revisão` / `obsoleto`, e o que precisa de revisão virou
      pendência do acervo?
- [ ] **Classificação** preenchida (Interno / Confidencial — cliente / Restrito)?
- [ ] **Autor e aprovador nomeados — e nenhum deles é o Gerente de Projeto** nos artefatos
      funcionais, técnicos e de teste (Art. 3 da `CONSTITUICAO.md`)?

## 1. Rastreabilidade

- [ ] Toda seção aponta para fonte real (contrato, ata, plano, e-mail, dado de desempenho)?
- [ ] Suposição está marcada como "a validar", nunca como fato?
- [ ] Houve **contradição entre fontes**? Foi registrada e resolvida pela precedência
      (Art. 1 da `CONSTITUICAO.md`), não escolhida em silêncio?
- [ ] Gaps/drifts/creep conhecidos aparecem no documento (não foram "resolvidos" em silêncio)?
- [ ] Quando for qualificação: Visão → RF/RNF → RT → componente/time → teste → desenvolvimento?

### 1.1 Requisitos e entregas descritos

- [ ] **Claro, conciso, verificável, consistente, completo, rastreável.**

## 2. Custo (obrigatório)

- [ ] Impacto em ONT/CR/ENT declarado, ou "sem impacto" com base?
- [ ] **A fórmula de ENT usada está declarada** (das quatro possíveis)?
- [ ] IDC citado tem **VA acumulado ≥ 15–20%**, ou a ressalva de imaturidade está escrita?
- [ ] IDP citado no trecho final do projeto vem com a ressalva de degeneração (ou foi substituído
      por marcos / Earned Schedule)?
- [ ] Trabalho extra classificado (linha de base / contingência / mudança)?
- [ ] Reserva de gerenciamento não usada como verba de feature?
- [ ] Consumo de reserva comparado ao **avanço de VA**, não ao calendário?
- [ ] Evento passível de **aditivo ou pleito** foi registrado e notificado no prazo contratual?
- [ ] Gate G0–G4 correspondente considerado?

## 3. Risco (obrigatório)

- [ ] Causa → evento → efeito, com P e I (custo em eixo próprio)?
- [ ] **Probabilidade convertida pela tabela** (ou por histórico com fonte) — nunca chutada?
- [ ] Impacto em R$ ancorado no limite `T`, ou estimativa direta com fonte?
- [ ] Reserva apresentada com **nível de confiança declarado** (não soma simples de EMV)?
- [ ] Dono, gatilho observável e estratégia?
- [ ] Risco secundário e residual declarados?
- [ ] Premissas frágeis no registro de premissas ou de riscos?

## 4. Execução

- [ ] Viável no prazo e na capacidade, ou premissas explícitas?
- [ ] Dependências entre times/fornecedores explícitas, com data de compromisso?
- [ ] Times externos (plataforma/API, testes, segurança, operação) foram envolvidos ainda na
      qualificação?
- [ ] DoR e DoD derivam das especificações funcional/técnica e de testes?

## 5. Negócio e tom

- [ ] Liga a entrega ao objetivo autorizado no termo?
- [ ] Métrica de sucesso com meta, quando couber?
- [ ] No encerramento: **benefício revisado contra o business case**?
- [ ] Sem tom acusatório; causa operacional, não pessoa; uma versão da verdade para o patrocinador?

## 6. Autoridade e decisão

- [ ] O documento distingue **recomendação do GP** de **decisão de quem tem alçada**?
- [ ] Se há veredito, consta **quem decidiu** (nome e papel), não só o resultado?
- [ ] Se limiares numéricos foram usados, está dito se são **calibrados no G1 ou defaults**?
- [ ] Se o documento apresenta gates G0–G4 a um cliente, está declarado que são **padrão da casa**,
      não exigência do PMI?

## 7. Antes de enviar

- [ ] Decisão técnica citada foi confirmada com quem executa — o GP não inventa o "como"?
- [ ] Placeholders `[ ]` não usados e comentários `<!-- -->` removidos?
- [ ] Tailoring: seções vazias por formalismo foram omitidas (omissão declarada ≠ esquecimento)?
- [ ] Siglas PT-PMI expandidas na primeira ocorrência para audiência de negócio?
- [ ] Nada confidencial além do necessário para a audiência deste documento?
