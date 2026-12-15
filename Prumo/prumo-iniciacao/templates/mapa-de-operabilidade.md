# Template — Mapa de Operabilidade

> Declara, agente a agente, **o que o escritório consegue gerenciar com as fontes que existem hoje** — e o
> que destrava cada bloqueio. Produzido no rito de Assunção e revisto sempre que uma fonte nova entra no
> acervo. É o artefato que substitui a pergunta "dá para gerenciar este projeto?" por uma resposta datada.

<!-- Este documento NÃO estima nada. Cada linha aponta a fonte verificada que a sustenta, ou o item do
inventário do não-sabido que falta. Se uma linha não tem nem uma coisa nem outra, ela não entra. -->

| **Projeto** | [Nome] |
| --- | --- |
| **Marco de assunção** | [AAAA-MM-DD — ou "proposto, a decidir"] |
| **Data deste mapa** | [AAAA-MM-DD] |
| **Versão** | [N.0] |
| **Verificação de fonte** | [Arquivos conferidos em disco / `[DECLARADO — NÃO VERIFICADO]` — sem acesso a arquivo] |

## 1. Fontes — o que foi conferido

<!-- Fonte é arquivo localizado E lido. Afirmação de que existe não é fonte. -->

| ID | Fonte | Estado | O que dela foi extraído |
| --- | --- | --- | --- |
| `FON-001` | [nome do arquivo, com caminho] | Verificado — lido em [data] | [valor, vigência, partes, o que for] |
| `FON-002` | [nome do arquivo] | **Encontrado, ilegível** — [razão: imagem sem texto, protegido, vazio] | — |
| — | [o que foi declarado e não localizado] | **Declarado, não encontrado** — procurei em [onde] | — → item [n] do inventário |

## 2. O que dá para operar

<!-- A coluna "Mínimo" é a regra que já vale, em `comum/contrato-de-resposta.md`. Não a reescreva. -->

| Agente | Mínimo exigido | Estado | Fonte, ou o que destrava |
| --- | --- | --- | --- |
| `prumo-curador` | O diretório de trabalho | 🟢 | — |
| `prumo-iniciacao` | Visão/problema, patrocinador, ordem de grandeza | [🟢🟡🔴] | [`FON-xxx`, ou o que falta] |
| `prumo-qualificacao` | Kickoff e os responsáveis técnico, de negócio e de testes | [🟢🟡🔴] | [ ] |
| `prumo-planejamento` | Escopo macro e capacidade | [🟢🟡🔴] | [ ] |
| `prumo-custos` | Linha de base ou teto, e a estimativa do incremento | [🟢🟡🔴] | [ ] |
| `prumo-riscos` | Apetite e limite de custo `T` | [🟢🟡🔴] | [ ] |
| `prumo-controle` | Dado de desempenho real | [🔴 até o primeiro período fechado pós-marco] | [ ] |
| `prumo-gates` | Qual gate, e evidência real | [🟢 para GA] | [ ] |
| `prumo-resolucao` | O problema descrito por quem sente a dor | [🟢🟡🔴] | [ ] |

**Legenda.** 🟢 opera · 🟡 opera com premissa marcada `[A VALIDAR]` · 🔴 entrega a moldura com a lacuna
nomeada — **nunca recusa de trabalho**.

## 3. O que só uma decisão destrava

<!-- Distinga dado de decisão. Dado se busca; decisão se pede a quem tem alçada. Não confunda os dois:
pedir dado a quem decide, ou decidir no lugar de quem tem alçada, quebra o Art. 2. -->

| O que falta | Quem decide | Sem isso |
| --- | --- | --- |
| Data do marco de assunção | [Patrocinador] | Nenhum índice tem âncora, e nada pode ser medido |
| Apetite ao risco e limite `T` | [Patrocinador] | As escalas de impacto não existem |
| [Outra decisão] | [Papel] | [Consequência] |

## 4. O que este mapa não afirma

- Não afirma que as fontes conferidas estão **corretas** — afirma que foram localizadas e lidas.
- Não afirma que o contrato lido é o **vigente**, salvo quando há confirmação registrada. Sem aditivo
  localizado, a frase é *"é o vigente, não localizei aditivo em [caminho]"*, marcada `[A VALIDAR]`.
- Não afirma nada sobre o período `[ANTERIOR AO MARCO DE ASSUNÇÃO]`.

## 5. Revisão

<!-- O mapa é vivo: fonte nova muda cor de linha. Cada revisão vira versão nova no catálogo, com linhagem. -->

| Versão | Data | O que mudou | Fonte que entrou |
| --- | --- | --- | --- |
| 1.0 | [data] | Emissão inicial no rito de Assunção | — |

---

**Rodapé de conformidade:**
`Fontes: <n> verificadas · <n> declaradas não encontradas · Limiares: calibrados | defaults`
