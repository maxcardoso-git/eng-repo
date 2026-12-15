# Template — Registro de Premissas e Restrições

> Registra todas as premissas (fatores considerados verdadeiros sem necessidade de prova) e restrições (fatores limitadores que afetam a execução) durante o projeto (citado no Domínio de Desempenho de Trabalho do Projeto e em [P7] §4.6.2 — Logs e registros).

<!-- Não confunda as duas categorias: uma premissa que se revela falsa é um RISCO a ser monitorado (deveria ter uma entrada correspondente em registro-riscos.md); uma restrição não cumprida é um BLOQUEIO a ser escalado imediatamente. -->

## Premissas

| **ID** | **Premissa** | **Área Impactada** | **O que acontece se for falsa** | **Como/quando será validada** |
| --- | --- | --- | --- | --- |
| P-01 | [Fator assumido como verdadeiro para o planejamento funcionar — ex. "a equipe X estará disponível a partir de [data]"] | [Cronograma/Escopo/Custo/Qualidade] | [Impacto se a premissa não se confirmar] | [Ponto no tempo em que a premissa deixa de ser assumida e passa a ser verificada] |

## Restrições

| **ID** | **Restrição** | **Origem** | **Impacto no Projeto** |
| --- | --- | --- | --- |
| C-01 | [Fator limitador concreto — ex. "orçamento máximo de X", "uso obrigatório da tecnologia Y", "data de lançamento fixa por exigência regulatória"] | [Organizacional/Contratual/Regulatório/Técnico] | [Como essa restrição molda as decisões do projeto] |

## Revisão de Premissas Críticas

<!-- Use esta seção para as poucas premissas cuja falsidade comprometeria significativamente o projeto — não é necessário repetir todas as premissas da tabela acima, apenas as mais sensíveis. -->

| **Premissa Crítica** | **Nível de Confiança Atual** | **Próxima Revisão** | **Plano de Contingência se Falsa** |
| --- | --- | --- | --- |
| [Premissa] | [Alto/Médio/Baixo] | [Data] | [O que fazer se a premissa cair] |

---

### Nota de Tailoring

Este registro tende a ser mais valioso em projetos com muitas dependências externas (outras equipes, fornecedores, aprovações regulatórias) do que em projetos pequenos e autocontidos. Em projetos autocontidos com equipe pequena, uma lista curta e informal de premissas mencionada no Termo de Abertura pode ser suficiente, sem necessidade de um documento separado.
