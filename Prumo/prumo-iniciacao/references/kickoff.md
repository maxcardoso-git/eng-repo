# Kickoff — da visão ao documento que autoriza a qualificação

## Base PMI

| Necessidade | Traço do PMBOK 7 |
|---|---|
| Partir da visão e alinhar várias áreas | Visão compartilhada, engajamento das partes interessadas e ambiente colaborativo |
| Mapear aplicações, APIs, dados e times | Pensamento sistêmico: reconhecer interações, interfaces, dependências e efeitos em custo, prazo e desempenho |
| Detalhar progressivamente | Planejamento em ondas sucessivas e elaboração progressiva |
| Converter necessidade de negócio em solução | Voz do Cliente: transformar requisitos do cliente em requisitos técnicos adequados |
| Produzir especificações funcional e técnica | Requisitos claros/rastreáveis; especificações e medidas de desempenho técnico |
| Envolver testes na qualificação | Qualidade incorporada aos processos e entregas; planos de teste alinhados a qualidade e entrega |
| Escolher preditivo, híbrido ou adaptativo | Domínio Abordagem de Desenvolvimento e Ciclo de Vida + tailoring |
| Tratar incerteza antes de build | Domínio Incerteza, protótipos, provas de conceito e respostas a riscos |
| Engajar times externos cedo | Domínios Partes Interessadas, Equipe e Trabalho; planejamento inicial de aquisições/fornecedores |
| Gate antes do desenvolvimento | Fases com critérios de saída e revisões; medição por resultados, não por produção de documentos |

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

## 1. Preparar e gerar o kickoff

O kickoff é um **documento Markdown**, não apenas a reunião. Gere com `templates/kickoff-projeto.md`.

Entradas:
- visão do projeto;
- justificativa/business case, se houver;
- patrocinador e objetivos;
- restrições conhecidas;
- mapa inicial de sistemas e times;
- teto de custo ou ordem de grandeza da qualificação.

Se faltarem dados, gere o documento e marque `[A VALIDAR — responsável — prazo]`. Não invente.

O kickoff deve:
- alinhar visão, valor, sucesso e exclusões;
- definir que a próxima etapa é qualificação, não desenvolvimento;
- convocar desde o início arquitetura, segurança, dados, plataforma/API, operações e testes;
- estabelecer governança, RACI inicial, cadência e repositório da verdade;
- explicitar custo-teto, riscos iniciais, decisões e pendências;
- listar entregáveis e critérios do G1Q.


## Projeto multi-time ou programa?


Vários times não bastam para classificar programa. Use **projeto multi-time** se há um único resultado e uma governança integrada. Considere **programa** quando houver projetos/componentes relacionados, benefícios próprios e interdependentes, e a coordenação conjunta gerar benefícios ou controle que não existiriam se gerenciados separadamente. Registre a decisão no kickoff.
