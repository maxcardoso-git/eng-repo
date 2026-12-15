# Fase de Qualificação e gate G1Q

> Entrada: kickoff aprovado (`prumo-iniciacao`). Saída: pacote qualificado e recomendação G1Q.

## Fluxo

```text
VISÃO
  ↓
KICKOFF.md — autoriza e alinha a qualificação
  ↓
FASE DE QUALIFICAÇÃO
  ├─ requisitos e especificação funcional
  ├─ arquitetura e especificação técnica
  ├─ mapa de impactos e dependências multi-time
  ├─ estratégia + desenhos preliminares de teste
  ├─ estimativa, custo, prazo e riscos
  └─ rastreabilidade ponta a ponta
  ↓
G1Q — recomendação: GO / GO COM RESSALVAS / NO-GO (decisão: patrocinador/CCB)
  ↓
FASE DE DESENVOLVIMENTO
  └─ aplicações impactadas + testes unitários + testes automatizados integrados
```

## 2. Executar a qualificação

### 2.1 Funcional

**Coordene a produção de** `templates/especificacao-funcional.md` — autor: negócio/PO; aprovador: negócio. O GP estrutura o formulário e cobra; não escreve o conteúdo (Art. 3 da `CONSTITUICAO.md`). Cobre:
- atores, jornadas, regras e cenários;
- requisitos funcionais e não funcionais;
- dados de entrada/saída, exceções e aceite;
- origem de cada requisito e prioridade;
- exclusões e premissas.

### 2.2 Arquitetura e técnica

A equipe técnica decide o “como”; o GP assegura entrega, dependências e aprovação. **Coordene a produção de** `templates/especificacao-tecnica.md` — autor: arquitetura/tech lead; aprovador: responsável técnico da aplicação impactada. Cobre:
- contexto e diagramas/referências arquiteturais;
- componentes atuais e propostos;
- APIs, contratos, dados, segurança, observabilidade e operação;
- decisões, alternativas, restrições e medidas de desempenho técnico;
- alterações por aplicação/componente;
- rastreabilidade para requisitos funcionais.

Spikes, protótipos e provas de conceito são válidos para reduzir ambiguidade, desde que tenham hipótese, teto de custo, prazo e critério de conclusão.

### 2.3 Impactos e dependências

**Consolide** `templates/matriz-impactos-dependencias.md` (este é do GP, alimentado pelos times) e cubra:
- aplicações e serviços;
- APIs/gateways (ex.: APIGEE), integrações e contratos;
- dados, migrações e relatórios;
- infraestrutura/cloud/rede;
- segurança, privacidade, compliance;
- operação, suporte, monitoramento e documentação;
- fornecedores e aquisições;
- times responsáveis, lead time, janela e aprovação;
- custo, prazo e risco.

Dependência sem responsável e data de compromisso é risco ativo.

### 2.4 Testes desde o início

**Coordene a produção de** `templates/estrategia-testes.md` — autor: fábrica/equipe de testes; o GP não desenha cenário. A fábrica participa da qualificação para:
- revisar testabilidade dos requisitos;
- definir níveis de teste, ambientes, dados e ferramentas;
- criar desenhos/cenários preliminares de teste;
- definir automação e testes integrados ponta a ponta;
- estimar esforço e reservar capacidade;
- identificar dependências e riscos de homologação.

### 2.5 DoR e DoD derivados

**DoR para desenvolvimento** deriva do pacote:
- requisito funcional aprovado;
- requisito técnico correspondente;
- componente/time responsável;
- critérios e cenário de teste;
- dependências com compromisso;
- estimativa e orçamento;
- riscos acima do limite tratados;
- ambientes/dados viáveis.

**DoD da entrega** deriva do mesmo encadeamento:
- alteração implementada em todas as aplicações impactadas;
- testes unitários aprovados;
- testes automatizados integrados aprovados;
- critérios funcionais e técnicos atendidos;
- observabilidade, segurança, documentação e aceite conforme aplicável;
- custo real e riscos residuais atualizados.

## 3. Rastreabilidade obrigatória

| Visão/objetivo | RF/RNF | RT | Componente/time | Cenário de teste | Item de desenvolvimento | Evidência |
|---|---|---|---|---|---|---|

Orfandades impedem o G1Q:
- RF sem RT quando exige alteração técnica;
- RT sem RF/necessidade;
- componente sem time;
- requisito sem teste;
- desenvolvimento sem requisito autorizado.

## 4. Gate G1Q

### Evidências

- [ ] Visão e objetivos aprovados.
- [ ] Especificação funcional revisada pelo negócio.
- [ ] Definição arquitetural e especificação técnica revisadas.
- [ ] Impactos ponta a ponta e legado mapeados.
- [ ] Times internos/externos identificados, engajados e com compromisso.
- [ ] Fábrica de testes engajada; estratégia e desenhos preliminares disponíveis.
- [ ] Rastreabilidade ponta a ponta sem órfãos críticos.
- [ ] Estimativa, cronograma, capacidade e linha de base/teto de custo.
- [ ] Riscos P×I com respostas e donos.
- [ ] DoR e DoD derivados e aprovados.

### Veredito — recomendação do GP; a decisão é do patrocinador/CCB (Art. 2 da `CONSTITUICAO.md`)

- **GO:** todas as evidências críticas estão prontas.
- **GO COM RESSALVAS:** somente lacunas não críticas, com dono/prazo, sem romper custo ou risco.
- **NO-GO:** impacto desconhecido, time crítico não comprometido, testes inviáveis, especificações
  sem rastreabilidade ou sem autor/aprovador externo, custo sem aprovação ou risco acima do limite.

Registre **quem decidiu**, não só a recomendação. Decisão contrária ao NO-GO é legítima: registre o
risco aceito e a reserva afetada em `prumo-riscos/templates/registro-questoes.md` e siga.

