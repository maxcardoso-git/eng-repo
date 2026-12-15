# 05 | Telas e navegação

Quinze telas de referência, cinco por frente, em `docs/telas/` (HTML standalone com a fonte embutida e PNG).
São a referência visual e de comportamento. Dados ilustrativos, marcados "Base fictícia".

| Frente | Tela | Arquivo | Rota sugerida |
|---|---|---|---|
| 1 | Painel da auditoria | `f1/Painel` | `/f1` |
| 1 | Rupturas | `f1/Rupturas` | `/f1/rupturas` |
| 1 | Lista de ordens (abertura) | `f1/Lista` | `/f1/lista/:tipo` (ex.: `agendaveis-sem-agendamento`) |
| 1 | Ordem | `f1/Ordem` | `/ordem/:id` (compartilhada pelas três frentes) |
| 1 | Agente | `f1/Agente` | `/f1/agente` |
| 2 | Painel de efetividade e perfis | `f2/Painel` | `/f2` |
| 2 | Perfil | `f2/Perfil` | `/f2/perfil/:codigo` |
| 2 | Ordens do perfil (abertura) | `f2/Lista` | `/f2/perfil/:codigo/ordens` |
| 2 | Scorecard do parceiro | `f2/Parceiro` | `/f2/parceiros` |
| 2 | Agente | `f2/Agente` | `/f2/agente` |
| 3 | Painel do funeral | `f3/Painel` | `/f3` |
| 3 | Régua reversa | `f3/Regua` | `/f3/regua` |
| 3 | Lista para o comitê (abertura) | `f3/Lista` | `/f3/comite` (abas `apta` e `reentrada`) |
| 3 | Curva de retorno marginal | `f3/Curva` | `/f3/curva` |
| 3 | Checklist por ordem | `f3/Ordem` | `/ordem/:id?visao=checklist` |

## Anatomia comum

1. **Topo** (fundo escuro): logo Eng, nome da frente, navegação entre as telas da frente, etiqueta "Base fictícia" quando
   a carga for sintética.
2. **Aviso** de versão: texto fixo com a data da carga e a nota sobre blocos cinza.
3. **Barra de filtros** (fundo cinza claro): `Safra` sempre ativa, uma caixa por chave de pesquisa, chips dos filtros ativos
   à direita com X, link "Limpar". Na F3, os parâmetros X e N da régua ficam ao lado dos filtros.
4. **Dica** de uma linha: o que o clique faz nesta tela.
5. **Breadcrumb** nas telas de detalhe e lista: caminho e filtro de origem, posição na lista ("1 de 2.310").
6. **Cabeçalho**: traço rosa, título, parágrafo, meta à direita (safra, contagem, última carga).
7. **Linha de KPIs** (quatro): rótulo, valor grande, nota com os campos. KPI que depende de campo pendente é cinza.
8. **Seções** em grade de 2 ou 3 colunas, separadas por hairline. Barras horizontais com rótulo, barra, valor e nota.
9. **Blocos cinza "Aguardando definição (n)"** no lugar da seção que entraria, com o número da pergunta.
10. **Nota de rodapé** com "+": a leitura do que a tela mostra.

## Comportamento dos filtros

- Estado dos filtros vive na URL. `useFiltros()` lê e escreve `URLSearchParams`; nenhum componente guarda filtro em estado
  local.
- Clique em barra, faixa, linha de tabela de corte ou célula de gráfico chama `setFiltro(chave, valor)`. Não navega.
- Chips mostram tudo o que está na URL além da safra. X remove a chave. "Limpar" deixa só a safra.
- Navegação (botão "Abrir", "Ver lista", "Ver ordens", link do breadcrumb) preserva a query string.
- Listas: ordenação e colunas escolhidas em `localStorage` por usuário e por lista. Seleção em estado local da página.
- "Anterior" e "Próxima" na tela de ordem percorrem a lista de origem: a lista passa `?lista=<id-da-consulta>&pos=n`.
- Agente: recebe os filtros da URL em cada pergunta. A frase "em toda a base" na pergunta remove os filtros daquela
  consulta, e a resposta diz isso.

## Regra dos botões

- **Abrir**: detalhe do item da linha (ordem, perfil, parceiro). Nunca abre lista.
- **Ver lista** / **Ver ordens**: tela de abertura (lista com seleção, ação em lote, exportação).
- **Exportar**: CSV com os filtros e a seleção, nome do arquivo com a data e a frente.
- **Ação em lote** ("Marcar para nova jornada", "Direcionar para visita agendada", "Gerar lista para o comitê",
  "Mover para reentrada"): grava em `acao_lote` (quem, quando, filtros, ordens, ação) e gera CSV. Não escreve em sistema
  da Vivo.

## Mapa de navegação

Frente 1: Painel → (Ver lista) Lista → (Abrir) Ordem → (Próxima) ordem seguinte. Painel → (clique) Rupturas → (linha) Ordem.
Qualquer tela → Agente, com os filtros; a resposta pode citar uma lista, que abre a tela de abertura.

Frente 2: Painel → (Abrir) Perfil → (Ver ordens) Lista → (Abrir) Ordem (a mesma tela da frente 1). Painel → (clique)
Painel filtrado. Parceiro → (clique) Painel filtrado por parceiro.

Frente 3: Painel → (faixa 25+) Lista para o comitê → (Abrir) Ordem com checklist → (Mover para reentrada) volta à lista,
aba reentrada. Painel → (faixa 0 a 6 ou 7 a 12) Régua reversa → (Abrir) Ordem → (Próxima) ordem seguinte da régua.
Régua → (clique no parceiro) Curva → (N por parceiro) Régua.

## Perfis de ordem (F2-08), primeira versão por regras

Aplicar na ordem; a primeira regra que casar define o perfil.

| Código | Nome | Regra |
|---|---|---|
| P5 | Coleta rápida | coletado e qtde_tot_visita <= 2 |
| P4 | Retido em loja sem visita | status_retencao = RETIDO e qtde_tot_visita = 0 |
| P6 | Parceiro trocado sem efeito | status_realocacao = REALOCADA e não coletado |
| P3 | Agendado e não cumprido | situacao_agendamento = AGENDADO e agenda_cumprida = NÃO e não coletado |
| P2 | Endereço incorreto ou insuficiente | status_ultima_visita contém ENDERECO e não coletado |
| P1 | Ausência recorrente em capital | duas ou mais tentativas com resultado CLIENTE AUSENTE, cluster de capital, não coletado |
| P0 | Demais | o restante |

## Tokens visuais (ver `frontend/src/styles/eng.css`)

Eng Dark `#090909`, Eng Light `#FCFCFC`, Tech Pink `#C51B88` (rosa claro `#DB4EA6` em fundo escuro), cinzas `#D9D9D9`,
`#9B9B9B`, `#5E5E5E`, `#2B2B2B`, fundo de filtro `#F1F1F1`. Fonte CocoEng (300, 400, 700, 800). Sem cantos
arredondados, sem sombra. Hairline de 1.33px para separar seções, 1px para linhas de tabela. Rótulos em caixa alta
com espaçamento 0.08em a 0.12em. "+" como marcador de nota. Nunca traço longo.
