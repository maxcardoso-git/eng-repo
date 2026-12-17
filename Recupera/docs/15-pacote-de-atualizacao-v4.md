# Recupera+ | Pacote de atualização do portal | v4.8 | Dez 2026

Este documento descreve o que muda no portal publicado. Ele vale sobre os docs 05 e 12 em tudo o que for navegação,
nome de tela, texto de tela e organização. Os cálculos de cada situação continuam os do doc 12 (seção 5), com as
correções da seção 11 deste documento. O agente continua descrito no doc 14, com os acréscimos da seção 9.

Os desenhos estão na pasta `telas/`. São esboços: mandam na organização, nos textos e na hierarquia; o
desenvolvedor resolve os detalhes de implementação.

Todos os números citados aqui são da base fictícia (semente 11, corte 30/11/2026) e servem de conferência.

## 1. O que muda, em uma página

1. Menu com cinco telas, na ordem dos temas da Vivo: **Visão geral, Auditoria das comunicações, Clusterização,
   Funeral das ordens, Ações registradas**.
2. Topo igual em todas as telas: menu, **Buscar ordem**, botão **Agente**, menu do usuário. Logo abaixo, a
   **barra de filtros**, com período pela data da desconexão.
3. Três telas compartilhadas: **Lista de ordens**, **Ordem** e **Confirmar envio**.
4. **Gatilhos** visíveis em cada tema, com situação, quantidade, ação sugerida, destino e botão de envio.
5. **Destinos (simulado):** caixa de entrada de cada área, onde alguém dá baixa na tarefa recebida.
6. **Histórico de cargas:** cada base carregada fica guardada com a sua data. As ações registradas sobrevivem
   às cargas e são medidas a cada carga nova.
7. **Base fictícia em sequência:** o gerador passa a produzir a mesma base em várias datas, para demonstrar a
   evolução.
8. **IA:** agente ligado a modelo e ciente da tela, leitura da ordem, resumo da carga e sugestão de gatilhos.
9. A palavra "perfil" e a numeração "ponto N" saem de todas as telas. O que era perfil vira
   **comportamento do cliente**, com outra definição (seção 5.3). O **potencial observado** continua, agora
   calculado pelo comportamento (seção 5.9).
10. Visual no padrão Eng (seção 12).
11. **Nada do que o site já tem de análise se perde.** A análise de cada situação, o scorecard dos parceiros,
    a régua, a curva e os 40 indicadores continuam, com lugar definido na seção 5.10.

## 2. Regras que valem para o portal inteiro

- Nenhuma tela mostra "ponto 1", "ponto 10" ou qualquer código do material de apresentação. Cada situação tem
  um nome em frase (seção 6).
- Um agente só. Ele abre pelo botão do topo, em painel lateral, sem trocar de tela.
- A ferramenta analisa e prepara listas. Nunca escreve em sistema da Vivo. Todo envio é simulado e marcado
  como simulado na tela e nos arquivos.
- A ferramenta não promete ganho, não fala em retorno e não decide nem sugere baixa. Mostra o que a base
  registra e o que foi medido.
- Telefone, e-mail e endereço não aparecem nas telas. Só cidade, UF e tipo de domicílio.
- Todo bloco com número tem o atalho "De onde vem", com os campos de origem e a regra do cálculo.
- Todo parâmetro ainda não confirmado pela Vivo aparece na tela com o valor e a marca "preliminar", e pode ser
  editado em Administração.
- Com base fictícia, a etiqueta "BASE FICTÍCIA" fica visível na barra de filtros. Com base real, ela some.
- Rodapé de todas as telas: "A ferramenta analisa e prepara listas. Quem executa é a operação, pelo canal de
  hoje."

## 3. Topo, filtros e menu do usuário

### 3.1 Barra do topo
Logo Eng, "Recupera+", os cinco itens de menu, campo "Buscar ordem", botão "Agente", círculo do usuário.

- **Buscar ordem:** o usuário digita o número da ordem e vai direto para a tela da ordem (seção 5.7). Ordem
  inexistente: "Não encontrei esta ordem na base carregada."
- **Agente:** abre o painel lateral (seção 9.1).
- **Menu do usuário:** Administração; Mapa do portal; Sair.

### 3.2 Barra de filtros
Fica logo abaixo do topo, em todas as telas, e vale para tudo o que a tela mostra, inclusive listas, gatilhos e
respostas do agente.

| Filtro | Campo | Comportamento |
|---|---|---|
| Desconexão (período) | `DATA_DESCONEXAO` | Data inicial e final. Atalhos: Mês, 3 meses, 12 meses, ano corrente, Tudo. Padrão: Tudo |
| Região | `CLUSTER` (agrupado por `REGIONAL`) | Seleção múltipla. Padrão: Todas |
| Parceiro | `PARCEIRO_FINAL` | Seleção múltipla. Padrão: Todos |
| Tipo | `SITUACAO_CLIENTE` | Voluntária (ADIMPLENTE), Involuntária (INADIMPLENTE). Padrão: Todos |

- À direita: "Dados até DD/MM/AAAA" (data de referência da carga em uso) e a etiqueta de base fictícia.
- Os filtros ficam na URL, para o link poder ser compartilhado, e se mantêm ao trocar de tela.
- Por enquanto, a única data filtrável é a da desconexão.
- Os atalhos de período contam para trás a partir da data de referência da carga, não da data de hoje.

### 3.3 Administração (menu do usuário) (`telas/14-administracao.png`)
Tela inicial com seis blocos, cada um com uma linha de situação e o atalho para a tela: Carregar base (última
carga), Cargas da base (quantas e de quando a quando), Regras e parâmetros (quantas regras, quantas
preliminares, quantas aguardam a Vivo), Destinos (simulado) (tarefas aguardando baixa), Cobertura dos dados
(situações que aguardam definição) e Apagar a base.

Acesso: pelo círculo do usuário, em qualquer tela. Hoje há um usuário só; perfis de acesso não fazem parte
desta versão.

Reúne o que hoje está espalhado: carregar base, cargas (seção 7), apagar a base, regras e parâmetros
(seção 3.5), cobertura dos dados, e Destinos (simulado) (seção 8). Não aparece no menu principal.

Continuam como estão hoje: a conferência do layout no envio dos arquivos, o relatório de qualidade de cada
carga (datas invertidas, duplicidades, texto fora de catálogo, ordem sem correspondência, proposta de de-para)
e a tela de cobertura dos dados, agora organizada por situação, com os nomes da seção 6.

### 3.4 Mapa do portal (menu do usuário)
Página HTML do próprio portal com o mapa das telas (`telas/00-mapa-do-portal.png`) e o fluxo de navegação
(`telas/00-fluxo-de-navegacao.png`). Tem de ser página do portal, não imagem solta, para mudar junto com ele.

### 3.5 Regras e parâmetros (`telas/13-regras-e-parametros.png`)
Substitui a tela "Parâmetros e de-para" (T17 do doc 12). É o lugar único das decisões que hoje estão fixas ou
espalhadas. Fica em Administração.

- **Organizada por tema e por gatilho, em frase,** com o valor editável dentro da frase. Sem nome técnico de
  parâmetro na tela.
- **Cada regra mostra:** a situação do valor (Preliminar, Informado pela Vivo, Aguarda a Vivo), onde é usada e
  o botão Editar.
- **Efeito antes de salvar:** ao mudar um valor, a tela calcula e mostra quantas ordens entram e saem do que a
  regra alimenta, com o valor atual e o novo lado a lado. Só grava depois de "Salvar e recalcular".
- **Motivo obrigatório** em toda mudança.
- **Histórico de alterações:** regra, valor anterior, valor novo, motivo, quem mudou e quando. Exportável.
  Nunca se apaga, nem ao apagar a base.
- **Classificação dos parceiros** (regular ou especializado) e os demais de-para do doc 12 ficam nesta tela. A
  ferramenta não classifica pelo nome; enquanto a Vivo não informar, o valor é "a classificar".
- A situação do valor aparece também onde ele é usado: uma regra preliminar leva a marca "preliminar" no bloco
  que a usa. **A marca é um atalho:** clicar nela abre Regras e parâmetros já na regra correspondente, e ao
  salvar ou cancelar o usuário volta para a tela de onde veio. Exemplo no checklist de
  `telas/04-funeral-das-ordens.png`.

Regras da primeira versão. As que já existem no doc 12 mantêm o valor de hoje.

| Tema | Regra (texto da tela) | Valor | Situação | Parâmetro |
|---|---|---|---|---|
| Auditoria | Loja sem devolução: considerar depois de N dias da escolha | 10 | Informado pela Vivo | `P5_X_DIAS` |
| Auditoria | Tempo até a primeira abordagem, em faixas de dias | 0 a 3; 4 a 9; 10 ou mais | Preliminar | `P3_FAIXAS_DIAS` |
| Clusterização | Ausência recorrente: a partir de N ausências seguidas | 2 | Preliminar | `P6_N_AUSENCIAS` |
| Clusterização | Insucesso seguido de coleta: coleta em até N dias depois do insucesso | 2 | Preliminar | `P9_DIAS_ISC` |
| Clusterização | Parceiro fora do padrão: N pontos acima da mediana da região | 10 | Preliminar | `P9_LIMIAR_PP` |
| Clusterização | Troca de parceiro: sugerir depois de N visitas sem sucesso com o mesmo parceiro | 2 | Preliminar | `TROCA_N_FALHAS` (novo) |
| Clusterização | Parceiro sugerido na troca: o de mais coleta por visita na região | fixo nesta versão | Preliminar | `TROCA_CRITERIO` (novo) |
| Clusterização | Parceiros especializados ficam fora da comparação | depende da classificação | Aguarda a Vivo | |
| Funeral | Recuperação interna até N meses | 6 | Informado pela Vivo | `JANELA_REGULAR_MESES` |
| Funeral | Baixa definitiva a partir de N meses | 25 | Informado pela Vivo | `IDADE_ENCERRAMENTO_MESES` |
| Funeral | Histórico completo exige N visitas ou mais | 3 | Preliminar | `REGUA_N_VISITAS` |
| Funeral | Histórico completo exige N parceiros ou mais | 2 | Preliminar | `REGUA_N_PARCEIROS` |
| Funeral | Menos tentativas que ordens parecidas: olhar a partir de N meses | 5 | Preliminar | `REGUA_X_MESES` |
| Geral | Só comparar grupos com pelo menos N ordens | 30 | Preliminar | `AMOSTRA_MINIMA` |
| Geral | Envio em piloto: divisão entre ação e controle | metade e metade | Preliminar | `PILOTO_DIVISAO` (novo) |

Os nomes e as regras dos comportamentos (seção 5.3) e a lista de situações de baixa dos destinos (seção 8)
também são editáveis aqui.

Conferência do efeito: mudar "Histórico completo exige N visitas" de 3 para 2 leva o grupo de histórico
completo de 188 para 207 ordens e o de histórico incompleto de 205 para 186.

## 4. Como se navega

Três níveis, mais o ciclo da ação. Ver `telas/00-fluxo-de-navegacao.png`.

1. **Tela do tema** (as cinco do menu).
2. **Lista de ordens:** qualquer número ou linha de tabela clicada abre a mesma tela de lista, com o recorte
   correspondente. Nos gatilhos, o nome abre antes a **análise da situação** (seção 5.10), que leva à lista.
3. **Ordem:** clique numa ordem da lista, ou Buscar ordem.

De um gatilho, de uma lista ou de uma ordem sai o botão de envio, que abre **Confirmar envio**. Depois de
confirmar, a tarefa aparece em **Destinos (simulado)** e a ação aparece em **Ações registradas**.

## 5. Telas

### 5.1 Visão geral (`telas/01-visao-geral.png`)
Pergunta: quantas ordens estão em aberto e como se distribuem.

- **Faixa de topo:** ordens em aberto (`COLETADO` = NÃO), ordens na base e coletadas com o percentual.
  Conferência: 3.349; 12.000; 8.651 (72,1%).
- **Fases do fluxo de baixa:** barra proporcional com as quatro fases. A fase vem dos meses completos entre
  `DATA_DESCONEXAO` e a data de referência da carga.

| Fase | Meses completos | Conferência |
|---|---|---|
| Recuperação interna | 0 a 6 | 984 |
| Backlog com parceiros especializados | 7 a 12 | 618 |
| Bloqueio e controle | 13 a 24 | 1.311 |
| Baixa definitiva | 25 ou mais | 436 |

  Clicar numa fase filtra a tela inteira por ela (filtro extra, visível e removível).
- **Como as ordens em aberto se distribuem:** sete quadros lado a lado, todos com as mesmas colunas: grupo,
  ordens na base, percentual já coletado, ordens em aberto com barra dividida por fase. Clicar numa linha abre
  a lista de ordens em aberto daquele grupo.

| Quadro | Campo | Linhas |
|---|---|---|
| Tipo de desconexão | `SITUACAO_CLIENTE` | Involuntária (inadimplente), Voluntária (adimplente) |
| Agendada ou surpresa | `SITUACAO_AGENDAMENTO` | Visita surpresa, Visita agendada |
| Parceiro | `PARCEIRO_FINAL` | um por parceiro |
| Região | `CLUSTER`, com `UF` e `REGIONAL` no subtítulo | um por cluster |
| Último resultado da visita | `STATUS_ULTIMA_VISITA` | só em aberto; sem as colunas de base e coletadas |
| Ano da desconexão | ano de `DATA_DESCONEXAO` | um por ano |
| Equipamento | `QTDE_IPTV` | Só HGU (0), HGU e IPTV (1 ou mais) |

  Conferência: involuntária 4.930 na base, 60,5% coletadas, 1.949 em aberto; voluntária 7.070, 80,2%, 1.400;
  surpresa 5.418, 62,9%, 2.010; agendada 6.582, 79,7%, 1.339; ausente 1.771; endereço 644; recusa 514; não
  visitada 420.
- **O que pede ação agora:** as cinco situações (seção 6) com mais ordens, em frase, com a quantidade. Clicar
  abre a lista. Link "Ver todas as situações" abre a relação completa, agrupada por tema.
- **Resumo da carga** (seção 9.3): bloco de texto curto no alto, abaixo da faixa de topo, quando houver mais
  de uma carga. Conferência entre as cargas de 21/11 e 30/11/2026: 54 ordens novas; 90 coletadas; em aberto de
  3.385 para 3.349; baixa definitiva de 400 para 436; recuperação interna de 1.043 para 984.
- Saiu desta tela o campo grande de pergunta. Ficam só Buscar ordem e Agente, no topo.

### 5.2 Auditoria das comunicações (`telas/02-auditoria-das-comunicacoes.png`)
Pergunta: a comunicação aconteceu como previsto?

- **Por onde as ordens passaram:** cinco etapas, cada uma com quantas ordens passaram e quantas ficaram para
  trás. Não é funil: uma ordem pode ter visita sem ter agendado.

| Etapa | Regra | Conferência | Ficaram para trás |
|---|---|---|---|
| Desconexão | ordens na base | 12.000 | |
| Contato | ordem com ao menos um registro na Aura | 10.911 | 1.089 sem nenhum contato |
| Agendamento | ordem com ao menos um registro `status_cliente` = AGENDADO | 4.829 | 6.082 contatadas que não agendaram |
| Visita | `DATA_VIS1` preenchida | 10.959 | 1.041 ainda sem visita |
| Coleta | `COLETADO` = SIM | 8.651 | 3.349 em aberto |

- **O contato chegou antes da visita?** Quadro de duas linhas por duas colunas, só com as ordens que têm
  visita. Linhas: `SITUACAO_AGENDAMENTO` (agendada, surpresa). Colunas: com contato antes, sem contato antes.
  "Com contato antes" = o dia do primeiro registro da Aura é anterior ao dia da primeira visita. Em cada casa:
  ordens, percentual coletado na primeira visita (`STATUS_COLETA_VIS1` de coleta) e percentual coletado até
  hoje.

| | Com contato antes | Sem contato antes |
|---|---|---|
| Agendada | 4.378 · 58,0% · 83,3% | 1.753 · 40,7% · 76,0% |
| Surpresa | 2.601 · 32,4% · 63,9% | 2.227 · 27,8% · 62,4% |

  A casa "surpresa sem contato" fica destacada, com as ordens em aberto (838) e o texto: "Visita surpresa é
  prevista; sem nenhum contato antes, é candidata a ruptura." Clicar numa casa abre a lista.
- **Gatilhos:** tabela da seção 6, tema Auditoria.
- **Sugestão de enriquecimento:** registro de envio de e-mail; log completo dos disparos; jornada prevista
  para cada tipo de ordem; canal da desconexão (URA, App, call center ou loja).

### 5.3 Clusterização (`telas/03-clusterizacao.png`)
Pergunta: como o cliente se comportou e o que funcionou depois? O título da tela é "Como o cliente se comportou
na primeira tentativa". A palavra "perfil" não aparece.

**Comportamento.** Cada ordem entra em um só, pela primeira resposta à Aura e pelo resultado da primeira
visita. Substitui o cruzamento de cinco campos do doc 12 (78 combinações).

| Comportamento | Regra | Na base | Coletadas | Em aberto |
|---|---|---|---|---|
| Entregou na primeira visita | `STATUS_COLETA_VIS1` de coleta | 4.718 | 100% | 0 |
| Não respondeu e não estava em casa | primeira visita ausente; primeiro registro da Aura diferente de AGENDADO, ou sem registro | 2.822 | 51,1% | 1.381 |
| Agendou e não estava em casa | primeira visita ausente; primeiro registro da Aura = AGENDADO | 925 | 61,0% | 361 |
| Endereço não localizado | primeira visita com endereço insuficiente ou incorreto | 1.390 | 52,5% | 660 |
| Recusou entregar | primeira visita com recusa | 1.104 | 52,3% | 527 |
| Escolheu loja ou Correios | sem visita; `CANAL_RETENCAO` = LOJA ou CORREIOS | 901 | 68,9% | 280 |
| Ainda sem visita | sem visita; `CANAL_RETENCAO` = PAP | 140 | 0% | 140 |

Os nomes e as regras ficam em tabela de parâmetros, não fixos no código. Com base real, os grupos serão
revistos.

**O que foi feito depois.** Ao clicar num dos quatro comportamentos com insucesso na primeira visita, o quadro
abre e mostra o passo seguinte e quantas ordens acabaram coletadas:

| Passo seguinte | Regra |
|---|---|
| Loja ou Correios | `CANAL_RETENCAO` = LOJA ou CORREIOS |
| Nova visita, outro parceiro | tem `DATA_VIS2` e `EMPRESA_VIS2` diferente de `EMPRESA_VIS1` |
| Nova visita, mesmo parceiro | tem `DATA_VIS2` e mesmo parceiro |
| Sem nova tentativa até agora | sem `DATA_VIS2` e canal PAP. Mostra só a quantidade, como lista de ação |

Para cada passo, três medidas: percentual coletado, **visitas por coleta** (soma de `QTDE_TOT_VISITA` das
ordens do passo dividida pelas coletadas) e **contatos por coleta** (soma de `QTDE_CONTATO_CLIENTE` dividida
pelas coletadas). São as medidas de esforço. Abaixo da tabela, uma linha: "Nesta base, o passo com mais coleta e
menos visitas por coleta foi: X."

Conferência, "Não respondeu e não estava em casa":

| Passo seguinte | Ordens | Coletadas | Visitas por coleta | Contatos por coleta |
|---|---|---|---|---|
| Loja ou Correios | 170 | 64,7% | 3,3 | 3,9 |
| Nova visita, outro parceiro | 819 | 59,7% | 5,0 | 2,4 |
| Nova visita, mesmo parceiro | 1.504 | 56,0% | 6,1 | 3,3 |
| Sem nova tentativa até agora | 329 | | | |

**Quem está neste comportamento.** No mesmo quadro, a composição do grupo por tipo de desconexão, visita
agendada ou surpresa, tipo de domicílio (derivado de `COMPLEMENTO`) e região. Conferência do mesmo exemplo:
57,5% involuntária; 68,9% surpresa; 46,5% apartamento, 33,6% casa, 19,9% não informado.

Texto fixo abaixo do quadro: "É o que a base mostra sobre o passado. Não prova que um passo causa mais coleta
que outro. Para confirmar, a ação sai em piloto."

No mesmo quadro, mostrar o **potencial observado** do comportamento, por tentativa (seção 5.9).

Botões do quadro: "Enviar em piloto" (abre Confirmar envio com as ordens em aberto do comportamento), "Abrir as
N ordens em aberto", "Perguntar ao agente".

- **Gatilhos:** tabela da seção 6, tema Clusterização.
- **Parceiros:** segunda aba da tela, com o scorecard por parceiro e mês e a análise de realocação
  (seção 5.10).
- **Sugestão de enriquecimento:** plano e tempo de casa do cliente e outros produtos ativos (cadastro, pelo
  CPF); contatos alternativos (Golden Record); custo por visita e por parceiro; lista de lojas, para medir
  proximidade.

### 5.4 Funeral das ordens (`telas/04-funeral-das-ordens.png`)
Pergunta: a ordem passou por tudo antes da baixa?

- **Fases:** as mesmas da Visão geral. Sob cada uma, quantas ordens mudam de fase nos próximos 30 dias: ordens
  em aberto com exatamente 6, 12 ou 24 meses completos. Conferência: 127, 104, 105.
- **Baixa definitiva:** as ordens em aberto com 25 meses ou mais (436).
  - À esquerda, o checklist, item a item, com quantas ordens comprovam cada um:

| Item | Regra | Conferência |
|---|---|---|
| Teve contato com o cliente | ao menos um registro na Aura | 413 |
| Sem erro de despacho pendente | o último evento de despacho da ordem não é erro | 420 |
| Sem divergência com a Aura | não tem registro `status_cliente` = JA DEVOLVIDO | 393 |
| Três visitas ou mais | `QTDE_TOT_VISITA` maior ou igual a `REGUA_N_VISITAS` | 265 |
| Dois parceiros ou mais | despachos aceitos para `REGUA_N_PARCEIROS` parceiros distintos ou mais | 250 |

  - À direita, os três grupos, cada ordem em um só:

| Grupo | Regra | Conferência | Botões |
|---|---|---|---|
| Histórico completo | sem divergência e com os outros quatro itens atendidos | 188 | Registrar evidência no SAP (simulado); Exportar lista |
| Histórico incompleto | sem divergência e ao menos um item não atendido | 205 | Enviar à Torre (simulado); Ver o que falta, ordem a ordem |
| Com divergência | tem registro JA DEVOLVIDO | 43 | Ver ordens; Exportar lista |

  No grupo incompleto, mostrar o que falta: 170 sem segundo parceiro, 153 com menos de três visitas, 23 sem
  contato, 14 com erro pendente (uma ordem pode ter mais de uma falta).
  - Textos fixos: "O número de visitas e de parceiros é parâmetro preliminar. Quem define é a Vivo, e a tela
    recalcula." e "A ferramenta reúne a evidência. A decisão de baixa é da Vivo, com a Contabilidade."
- **Gatilhos, antes de a ordem chegar à baixa:** tabela da seção 6, tema Funeral.
- **Sugestão de enriquecimento:** situação do ativo no SAP; itens e quantidades exigidos antes da baixa;
  classificação dos parceiros entre regulares e especializados; log de eventos de todas as ordens.

### 5.5 Ações registradas (`telas/05-acoes-registradas.png`)
Pergunta: o que foi enviado e o que aconteceu depois? Junta as telas atuais de Medida e de lotes.

- **Faixa de topo:** ações enviadas; ordens em piloto; ordens em controle; cargas desde o primeiro envio.
- **Ações:** uma linha por envio: nome da situação, tema, protocolo, data do envio, destino, ordens em piloto
  e controle, situação (Enviada, Recebida, Baixada, Em medição, Encerrada).
- **Ação aberta:**
  - Gráfico de linhas: percentual de ordens coletadas desde o envio, piloto contra controle, um ponto por
    carga posterior ao envio.
  - Ao lado: o que foi sugerido, destino, como se mede, situação da tarefa no destino (seção 8), coletadas no
    piloto e no controle na última carga.
  - Sem carga posterior: "Aguardando a próxima carga." Não desenhar curva.
  - Botões: Ver ordens do piloto; Ver ordens do controle; Exportar; Encerrar medição; Perguntar ao agente.
- **Cargas da base:** a tabela da seção 7.
- Nenhum texto de ganho. A tela mostra os dois números e a diferença em pontos percentuais, sem adjetivo.
- Sai o botão "Simular a próxima carga". A evolução vem das cargas (seção 10).

### 5.6 Lista de ordens (`telas/06-lista-de-ordens.png`)
Uma tela só, usada por todos os cliques.

- **Cabeçalho:** caminho de onde veio (tema, bloco); título com o nome do recorte; quantidade; filtros ativos.
- **Botões:** o botão de envio do gatilho quando a lista vem de um gatilho (seção 6); Exportar (CSV);
  Perguntar ao agente.
- **Resumo:** dois ou três números que descrevem a lista.
- **Tabela:** ordem, desconexão, cidade e UF, parceiro atual, tipo, fase, colunas próprias do recorte (as do
  doc 12 para cada situação), **potencial** (seção 5.9) e a coluna **"Por que está aqui"**, em frase.
- Ordenação por qualquer coluna, paginação, e clique na linha abre a ordem.
- A coluna "Potencial" entra em todas as listas, com a definição da seção 5.9, e a lista pode ser ordenada por
  ela. Nas listas dos gatilhos "Desconectadas no mês e ainda abertas" e "Indo para o especializado com poucas
  tentativas no regular", é a ordenação padrão.

### 5.7 Ordem (`telas/07-ordem.png`)
- **Cabeçalho:** número; etiquetas: em aberto ou coletada, fase com os meses, data da desconexão, tipo,
  cidade e UF, tipo de domicílio, parceiro atual, equipamento.
- **O que aconteceu, em ordem:** linha do tempo única, juntando as três bases: desconexão, despachos
  (eventos), contatos (Aura), visitas (eventos e cerca eletrônica, com a distância ao endereço e dentro ou
  fora do raio). Destacar visita fora do raio. Última linha: dias sem registro desde o último evento, quando
  a ordem está em aberto.
- **Leitura da ordem:** comportamento; potencial observado, com a conta por extenso (seção 5.9); contatos; visitas; parceiros; visitas fora do raio; e-mail disponível
  (sim ou não, sem mostrar o e-mail). O texto de leitura é escrito pela IA (seção 9.2).
- **Ação sugerida para esta ordem:** vem do gatilho em que a ordem está. Mostra a ação por extenso, o porquê e
  o gatilho de origem. Botão com verbo e destino: "Enviar esta ordem à Aura (simulado)". Ordem em mais de um
  gatilho: listar todos. Ordem em nenhum: "Esta ordem não está em nenhum gatilho."
- **Outras opções:** Baixar o histórico desta ordem (PDF ou CSV com a linha do tempo); Perguntar ao agente.
- Se a ordem já está em alguma ação registrada, mostrar qual, o grupo (piloto ou controle) e a situação.

### 5.8 Confirmar envio (`telas/12-confirmar-envio.png`)
Janela sobre a tela de origem (gatilho, lista ou ordem). Substitui "Preparar lote". Cinco blocos:

1. **O que vai:** quantidade de ordens e o que acompanha cada uma.
2. **Para onde:** o destino, com "Envio simulado nesta fase. Nada é gravado em sistema da Vivo."
3. **Como piloto:** quantas recebem a ação e quantas ficam como controle (sorteio, metade e metade; pode ser
   desligado). Ordem avulsa vai sem grupo de controle.
4. **Como se mede:** a medida da situação.
5. **Texto que acompanha** (opcional): o agente prepara o texto que vai junto, conforme o destino, e o usuário
   edita antes de confirmar. Torre: relato de onde a situação se concentra, por região e parceiro. Aura:
   rascunho da mensagem, com os canais alternativos. Erro de despacho: texto do chamado, por tipo de erro.
   Gestão de parceiros: scorecard do mês com as ocorrências. SAP e alçadas: evidências por ordem. O texto fica
   gravado com a ação e aparece na tarefa do destino simulado.

Botão "Confirmar envio (simulado)". Ao confirmar: grava a ação, cria a tarefa no destino simulado e mostra o
protocolo com atalho para Ações registradas.

Ordem que já está em ação aberta para a mesma situação não entra de novo; a janela avisa quantas ficaram de
fora.

### 5.9 Potencial observado
Responde ao pedido de segmentação por potencial de recuperação. Substitui o potencial por perfil do doc 12.

- **O que é:** para uma ordem em aberto, a taxa de coleta que a base mostra na tentativa seguinte de visita,
  entre as ordens do mesmo comportamento. É frequência observada, com a conta à vista.
- **Cálculo:** seja n o número de visitas da ordem (`QTDE_TOT_VISITA`).
  - Próxima tentativa = segunda (n = 1): entre as ordens do comportamento com duas visitas ou mais, a parcela
    com `STATUS_COLETA_VIS2` de coleta.
  - Próxima = terceira (n = 2): o mesmo com três visitas ou mais e `STATUS_COLETA_VIS3`.
  - Próxima = quarta em diante (n maior ou igual a 3): entre as ordens do comportamento com quatro visitas ou
    mais, a parcela com `STATUS_COLETA_VIS_M3` de coleta. A base só traz a última visita depois da terceira.
- **Sem visita:** os comportamentos "Escolheu loja ou Correios" e "Ainda sem visita" não têm potencial
  calculado. Mostrar "sem visita" no lugar do número.
- **Amostra mínima:** com menos de `AMOSTRA_MINIMA` ordens no denominador, mostrar "amostra pequena".
- **Recalcular a cada carga** e respeitar os filtros da barra.

Conferência (carga de 30/11/2026, filtros em Tudo). Em cada casa: ordens que chegaram à tentativa, coletadas
nela e o potencial. A última coluna é quantas ordens em aberto estão aguardando essa tentativa.

| Comportamento | Próxima tentativa | Chegaram | Coletadas | Potencial | Em aberto aguardando |
|---|---|---|---|---|---|
| Não respondeu e não estava em casa | segunda | 2.430 | 801 | 33,0% | 349 |
| Não respondeu e não estava em casa | terceira | 1.353 | 291 | 21,5% | 236 |
| Não respondeu e não estava em casa | quarta em diante | 753 | 239 | 31,7% | 796 |
| Agendou e não estava em casa | segunda | 741 | 316 | 42,6% | 112 |
| Agendou e não estava em casa | terceira | 355 | 96 | 27,0% | 61 |
| Agendou e não estava em casa | quarta em diante | 186 | 67 | 36,0% | 188 |
| Endereço não localizado | segunda | 1.147 | 382 | 33,3% | 197 |
| Endereço não localizado | terceira | 624 | 168 | 26,9% | 119 |
| Endereço não localizado | quarta em diante | 334 | 102 | 30,5% | 344 |
| Recusou entregar | segunda | 940 | 303 | 32,2% | 147 |
| Recusou entregar | terceira | 536 | 142 | 26,5% | 85 |
| Recusou entregar | quarta em diante | 284 | 88 | 31,0% | 295 |

Onde aparece:
- **Clusterização:** no quadro aberto de cada comportamento, as três linhas da tabela acima.
- **Lista de ordens:** coluna "Potencial", ordenável.
- **Ordem:** na leitura da ordem, com a frase da conta. Exemplo: "De 753 ordens com este comportamento que
  chegaram à quarta visita, 239 foram coletadas."

Regras de texto:
- Chama-se "potencial observado". Nunca "probabilidade", "score", "previsão" nem "chance".
- O potencial ordena listas. Nunca exclui ordem nem reduz esforço sobre quem devolve menos.
- A linha "quarta em diante" não é comparável às outras duas: junta várias tentativas. A tela avisa isso.

### 5.10 Onde ficam as análises que o site já tem (`telas/10-analise-da-situacao.png`, `telas/11-parceiros.png`)
O material apresentado à Vivo promete, para cada situação, o padrão que os dados mostram antes da lista. O site
já tem isso. Nada disso é removido; muda o lugar e somem os códigos.

**Análise da situação** (hoje `/ponto/:n`, T13 do doc 12). É a tela que responde ao insight esperado pela área.
- Abre ao clicar no **nome** do gatilho. A quantidade abre a lista; o botão abre Confirmar envio.
- Título: o nome da situação (seção 6). Sem "ponto N" na tela nem na URL visível.
- Blocos, como no doc 12: a pergunta da área, entre aspas; o que os dados mostram (quadro comparativo e
  gráfico, clique filtra); o que isso sugere; como medimos, com as ações já registradas para a situação; o que
  falta, com os itens que não vieram na base e os parâmetros preliminares.
- Aviso fixo: "Comparação observada na base. Indica onde olhar; não prova causa."
- Botões: Ver ordens; o botão de envio do gatilho; Perguntar ao agente.

| Análise que o site já tem | Onde fica agora |
|---|---|
| Tipo de jornada percorrida e coleta por tipo, por região e parceiro, mês a mês (T4) | Análise de "Visitadas sem agendamento e sem contato antes da visita" e de "Agendadas, mas visitadas antes do primeiro contato" |
| Qualidade do contato e conversão das jornadas registradas | Análise de "Sem resposta na Aura, mas com e-mail disponível" |
| Dias até a primeira abordagem e coleta por faixa de dias | Análise de "Sem agendamento e sem nenhum contato até agora" |
| Devolução em loja ao longo dos dias, com o marco de 10 dias | Análise de "Escolheram a loja e não devolveram em 10 dias" |
| Coleta por tentativa depois de cada ausência | Análise de "Cliente ausente duas vezes seguidas ou mais" |
| Conversão por modalidade e tipo de domicílio | Análise de "Apartamento com insucesso na visita" |
| Scorecard por parceiro e mês: visitas, coleta, insucesso seguido de coleta, fora do raio, sem coordenadas (T10) | Clusterização, aba "Parceiros". É também a análise de "Parceiros fora do padrão" |
| Realocação: coleta e visitas até a coleta pela tentativa em que o parceiro mudou (T10) | Clusterização, aba "Parceiros". É também a análise de "Mesmo parceiro sem sucesso" |
| Fechamento do mês: ordens que fecharam contra as que viraram backlog, por safra (T11) | Análise de "Desconectadas no mês e ainda abertas" |
| Régua: tentativas por ordem e coleta por número da tentativa (T11) | Análise de "Com 5 a 6 meses e menos tentativas que ordens parecidas" |
| Erro de despacho: tempo até o redespacho e coleta comparada | Análise de "Travadas por erro de despacho, sem redespacho" |
| Curva: coleta por tentativa no regular e depois da transição (T11) | Análise de "Indo para o especializado com poucas tentativas no regular" |

As correções da seção 11 valem para essas análises. Onde a análise usava "perfil", passa a usar comportamento
(seção 5.3).

**Indicadores** (doc 04). Os 40 indicadores continuam, com campo de origem e chave de pesquisa. Em cada tela de
tema, uma aba "Indicadores" traz os da frente correspondente, como estão hoje: Auditoria das comunicações com os
da Frente 1, Clusterização com os da Frente 2, Funeral das ordens com os da Frente 3. A aba principal de cada
tema é a descrita nas seções 5.2 a 5.4.

### 5.11 Sugestão de parceiro na troca
Complementa o gatilho "Mesmo parceiro sem sucesso e abaixo do desempenho típico da região" e a aba Parceiros.

- **O que é:** para a ordem em aberto com N visitas sem sucesso pelo mesmo parceiro (N na regra "Troca de
  parceiro", seção 3.5), o parceiro com mais coleta por visita na mesma região.
- **Cálculo:** por região (`CLUSTER`) e parceiro, visitas com coleta divididas pelo total de visitas, pelo
  relatório da cerca eletrônica. Entram só parceiros com a amostra mínima na região. O parceiro atual da ordem
  não é sugerido.
- **Onde aparece:** coluna "Parceiro com mais coleta na região" na lista do gatilho; uma linha na leitura da
  tela da ordem; na aba Parceiros, um quadro por região com a taxa de cada parceiro.
- **O que acompanha a sugestão, sempre:** a taxa do parceiro sugerido e a do atual, o número de visitas de cada
  um na região, e os alertas do parceiro sugerido naquela região (fora do raio, sem coordenadas, insucesso
  seguido de coleta). Um parceiro com mais coleta pode ter outro problema.
- **Fora da comparação:** parceiros classificados como especializados. Enquanto a classificação não vier, a
  tela avisa: "Comparação sem a classificação dos parceiros; pode misturar regulares e especializados."
- **Texto fixo:** "Desempenho observado na base. A alocação considera capacidade, cobertura e contrato, que não
  estão nas bases recebidas. A decisão é de quem opera o motor."
- **Destino do envio:** motor de alocação, como hoje. O portal não troca parceiro.
- Custo por visita não entra: não está na base.

Conferência (carga de 30/11/2026), coleta por visita em Fortaleza: Mottu 39,7% (615 visitas); Eu Entrego 36,9%
(637); Correios PAP 33,3% (738); Reintegra 28,1% (780); CSS 28,0% (696). No Rio de Janeiro: Correios PAP 39,5%
(612); Mottu 38,7% (731); CSS 35,4% (689); Reintegra 32,7% (697); Eu Entrego 32,2% (730).

## 6. Gatilhos: nomes, ações, destinos e botões

Em todas as telas o gatilho aparece com as mesmas cinco colunas: situação encontrada, ordens, ação sugerida,
destino e botão. O nome abre a análise da situação (seção 5.10), a quantidade abre a lista, e o botão leva o
verbo e o destino ("Enviar à Aura", "Enviar à Torre") e abre Confirmar envio.
A lista de cada gatilho é a do doc 12, com as correções da seção 11.

| Tema | Situação encontrada (texto da tela) | Doc 12 | Ordens | Ação sugerida | Destino |
|---|---|---|---|---|---|
| Auditoria | Escolheram a loja e não devolveram em 10 dias | ponto 5 | 307 | Conferir as ordens sem novo disparo e oferecer outro canal | Aura |
| Auditoria | Sem resposta na Aura, mas com e-mail disponível | ponto 2 | 755 | Usar o e-mail como canal de contingência | Aura |
| Auditoria | Sem agendamento e sem nenhum contato até agora | ponto 3 | 130 | Abordar o cliente enquanto a coleta ainda se sustenta | Aura |
| Auditoria | Visitadas sem agendamento e sem contato antes da visita | ponto 1 | 838 | Levar à Torre onde isso se concentra, por região e parceiro | Torre |
| Auditoria | Agendadas, mas visitadas antes do primeiro contato | ponto 4 | 344 | Contatar antes da visita | Torre |
| Clusterização | Cliente ausente duas vezes seguidas ou mais | ponto 6 | 778 | Sugerir loja ou Correios na nova jornada, em vez de repetir a visita | Aura |
| Clusterização | Apartamento com insucesso na visita | ponto 7 | 1.338 | Priorizar loja ou Correios onde eles convertem mais | Aura |
| Clusterização | Mesmo parceiro sem sucesso e abaixo do desempenho típico da região | ponto 8 | 62 | Levar ao motor a tentativa a partir da qual realocar rende mais | Motor de alocação |
| Clusterização | Parceiros fora do padrão nos últimos 3 meses | ponto 9 | 3 destaques | Tratar com o parceiro o ponto em destaque, com as ocorrências | Gestão de parceiros |
| Funeral | Desconectadas no mês e ainda abertas | ponto 11 | 188 | Agir nestas ordens antes do fechamento do mês | Torre |
| Funeral | Travadas por erro de despacho, sem redespacho | ponto 13 | 120 | Redespachar, por tipo de erro | Torre |
| Funeral | Com 5 a 6 meses e menos tentativas que ordens parecidas | ponto 12 | 82 | Completar as tentativas enquanto a ordem está na recuperação interna | Torre |
| Funeral | Indo para o especializado com poucas tentativas no regular | ponto 14 | aguarda a classificação dos parceiros | Completar o regular antes da transição | Torre |
| Funeral | Baixa definitiva: histórico completo, incompleto e com divergência | ponto 15 | 436 | Entregar as evidências a quem decide a baixa | SAP |

O ponto 10 do doc 12 deixa de ser situação: virou a tela de Clusterização (seção 5.3) e o potencial observado
(seção 5.9).

"Ordens parecidas", no gatilho de tentativas, passa a ser: ordens do mesmo comportamento (seção 5.3).

## 7. Cargas e histórico

Hoje o portal guarda uma base só. Passa a guardar todas.

- **Carga:** conjunto dos quatro arquivos, com data de referência ("Dados até"), data e usuário do envio, tipo
  (fictícia ou real) e contagens. A data de referência é informada no envio; sugestão automática: a maior data
  encontrada nos arquivos.
- **A tela sempre mostra a última carga.** As anteriores ficam guardadas para a evolução.
- **O que guardar de cada carga:** no mínimo, por ordem, a situação de coleta, a data da coleta, a fase, o
  comportamento e os gatilhos em que a ordem estava. Com isso se montam a evolução e a medição. Guardar a base
  inteira de cada carga é opção do desenvolvedor.
- **Cargas da base** (tabela em Ações registradas e em Administração): dados até, ordens na base, em aberto,
  coletadas, ações medidas. Conferência com as cinco cargas fictícias da seção 10:

| Dados até | Ordens na base | Em aberto | Coletadas |
|---|---|---|---|
| 31/10/2026 | 11.652 | 3.309 | 8.343 |
| 07/11/2026 | 11.752 | 3.334 | 8.418 |
| 14/11/2026 | 11.842 | 3.350 | 8.492 |
| 21/11/2026 | 11.946 | 3.385 | 8.561 |
| 30/11/2026 | 12.000 | 3.349 | 8.651 |

- **Ações sobrevivem às cargas.** A ação guarda os números das ordens do piloto e do controle. A cada carga
  nova, a ferramenta procura essas ordens e registra quantas de cada grupo estão coletadas.
- **Ordem do lote que some numa carga nova:** conta como "não encontrada" e aparece à parte. Não entra como
  coletada.
- **Apagar a base:** continua existindo, com a confirmação de hoje. Passa a ter duas opções: "Apagar só as
  cargas fictícias" e "Apagar tudo, inclusive ações registradas". É o caminho para a Vivo trocar a base
  fictícia pela real. Antes de apagar ações, oferecer exportação.
- **Não misturar fictícia e real.** Se já existe carga fictícia, o envio de base real exige apagar as
  fictícias antes, e o contrário também.
- **Duplicatas:** linhas idênticas nos arquivos de eventos e da Aura são descartadas na carga, com a contagem
  mostrada no resultado.

## 8. Destinos (simulado) (`telas/09-destinos-simulado.png`)

Tela nova, em Administração, com uma aba por destino: Aura, Torre, SAP, Motor de alocação, Gestão de parceiros.
É a caixa de entrada de cada área, dentro do próprio portal. Não há ligação com sistema nenhum.

- Cada envio confirmado vira uma **tarefa** na aba do destino: protocolo, data, situação de origem, ação
  sugerida, quantidade de ordens, quem enviou.
- Abrir a tarefa mostra as ordens (as do grupo piloto; o controle não vai para o destino).
- **Dar baixa:** quem demonstra faz o papel da área. Campos:
  - Recebido: sim (automático no envio).
  - Aceito: sim ou não.
  - Executado: sim ou não.
  - Complemento: texto livre.
- **Situação da tarefa:** Enviada, Recebida, Aceita, Recusada, Executada. Para a primeira versão, o caminho
  padrão é um clique: "Recebido e executado". A lista de situações fica em tabela, para poder crescer sem
  mexer no código.
- A baixa aparece em Ações registradas, na ação correspondente, e na tela da ordem.
- **A baixa não altera a base.** Ela registra que a área recebeu e fez. Se a ordem foi coletada ou não, quem
  diz é a carga seguinte. O portal não inventa resposta do cliente, visita nem devolução.
- Funciona igual com base fictícia e com base real.
- Em toda a tela e em todo arquivo exportado: "Integração simulada".

## 9. IA

Tudo usa a mesma ligação com o modelo descrita no doc 14 e as mesmas regras: o modelo só afirma número que a
ferramenta calculou, mostra a origem, não inventa regra, não promete ganho, não decide baixa, não recebe
telefone, e-mail nem endereço, e avisa quando a base é fictícia. Se o modelo estiver fora do ar, cada função
mostra "Leitura automática indisponível agora" e a tela continua funcionando.

### 9.1 Agente ciente da tela (`telas/08-agente-aberto.png`)
- Botão "Agente" no topo de todas as telas. Abre painel lateral, sem trocar de tela.
- A tela informa ao agente, a cada pergunta: qual tela, qual bloco aberto, quais filtros ativos e a carga em
  uso. O painel mostra isso no quadro "O agente está vendo".
- A resposta pode trazer tabela nova, calculada pelas ferramentas do doc 14, com três botões: Mostrar na tela,
  Abrir as ordens, Exportar.
- Toda resposta termina com a origem: base, filtro e quantidade de ordens.
- Sugestões de pergunta abaixo, próprias de cada tela.
- Com mais de uma carga, o agente pode comparar cargas. Com uma só, responde que não há carga anterior.

### 9.2 Leitura da ordem
Na tela da ordem, o modelo recebe a linha do tempo e os campos calculados e escreve, em até quatro frases, o que
aconteceu e por que a ação sugerida é aquela. Não cria ação: a ação vem do gatilho. Guardar o texto por ordem e
por carga, para não chamar o modelo a cada abertura.

### 9.3 Resumo da carga
A cada carga nova, a ferramenta calcula as diferenças em relação à anterior (ordens novas, coletadas no
período, variação por fase, por parceiro e por região, entradas e saídas de cada gatilho, andamento das ações) e
o modelo escreve um resumo de até seis linhas, que aparece na Visão geral. Cada linha leva o número e um
atalho para a lista. Com uma carga só, o bloco não aparece.

### 9.4 Sugestão de gatilhos
Usa a tabela `hipotese_gatilho` do doc 14.

- A ferramenta calcula, para os cruzamentos de dois campos entre comportamento, região, parceiro, tipo,
  agendamento, domicílio e fase, a quantidade de ordens e o percentual coletado, e separa os grupos que mais
  se afastam do conjunto, com amostra mínima (`AMOSTRA_MINIMA`).
- O modelo recebe só esses grupos, já calculados, e descreve cada um em uma frase, com uma ação possível e um
  destino dentre os cinco existentes.
- A sugestão aparece na tela do tema, abaixo dos gatilhos, no bloco "Sugestões da IA para avaliar", com os
  números e os botões Aprovar como gatilho, Descartar, Ver ordens.
- Só vira gatilho depois que uma pessoa aprova. Gatilho aprovado entra na tabela da seção 6 com a marca
  "sugerido pela IA".
- Texto fixo do bloco: "São diferenças observadas na base. Não provam causa."
- Exemplo no esboço da Clusterização, com números da base fictícia: em Fortaleza, o comportamento "Não
  respondeu e não estava em casa" tem 460 ordens e 47,0% coletadas, contra 51,1% do mesmo comportamento na
  base inteira.

## 10. Base fictícia em sequência

O gerador ganhou a opção `--posicoes`. Ele produz a mesma base fictícia como ela estaria em datas anteriores
ao corte. A base do corte sai idêntica à atual, byte a byte; nenhum número conferido antes muda.

```
python scripts/gerar_base_ficticia.py --posicoes 2026-10-31,2026-11-07,2026-11-14,2026-11-21
```

Saída: `scripts/base_ficticia/` (corte de 30/11/2026, como hoje) e `scripts/base_ficticia/cargas/AAAA-MM-DD/`,
uma pasta por data, com os quatro arquivos no mesmo layout.

Como funciona: a história de cada ordem é gerada uma vez só. Para cada data, entram as ordens desconectadas até
ali, os eventos, contatos e visitas até ali, e a linha da base por ordem é recalculada com o que tinha
acontecido até aquela data. O gerador confere, ordem a ordem, que o recálculo na data de corte reproduz a base
atual.

Roteiro de demonstração:
1. Apagar tudo e carregar a carga de 31/10/2026.
2. Enviar um ou dois gatilhos, com piloto e controle.
3. Em Destinos (simulado), dar baixa nas tarefas.
4. Carregar 07/11, 14/11, 21/11 e 30/11, uma a uma. A cada carga, mostrar o resumo da carga, a Visão geral e
   Ações registradas.

Aviso para quem demonstra: na base fictícia, o envio não muda o futuro das ordens. Piloto e controle evoluem
parecido, e em listas de ordens antigas quase nada se move (das 302 ordens do gatilho da loja em 31/10, uma é
coletada até 30/11). Para a curva ter movimento, usar um gatilho da recuperação interna. O que a demonstração
prova é o mecanismo de envio, baixa e medição, não o efeito da ação.

## 11. Correções da validação de 15/12

| Onde | Problema | Correção |
|---|---|---|
| Recomendação por perfil | recomendava "nenhum contato" por usar contatos até a data de corte | sai; entra "O que foi feito depois" (seção 5.3) |
| Visita antes do contato, quadro "por perfil" | comparação circular (100% contra 0%) | sai; entra o quadro de duas por duas (seção 5.2) |
| Backlog no fechamento, quadro de contatos | faixa de três ou mais contatos com 0% | sai o quadro por faixa de contatos |
| Ausência recorrente, texto | texto fala em "ausências seguidas" sem dizer quantas | "Cliente ausente duas vezes seguidas ou mais" |
| Transição para o especializado | lista calculada sem a classificação dos parceiros | mostrar "aguarda a classificação dos parceiros"; RL e TOTAL EXPRESS não são classificados pelo código |
| Cobertura dos dados | marca os quinze itens como completos | a transição para o especializado aparece como "aguarda definição da Vivo" |
| Medida | texto "+16,6 p.p." com tom de ganho | mostrar os dois percentuais e a diferença, sem adjetivo |
| Agente | chama o prazo de 10 dias da loja de "preliminar" | o prazo de 10 dias foi informado pela Vivo |
| Rótulo "sem visita" | ambíguo | "Ainda sem visita" e "Escolheu loja ou Correios" (seção 5.3) |
| Eventos e Aura | 30 linhas duplicadas | descartar na carga (seção 7) |
| Loja sem devolução, "sem novo disparo" | o site mostra 212; recalculando com "registro da Aura mais de 10 dias depois da escolha da loja" dá 188 | conferir a regra e deixar uma só; a lista total (307) confere |
| Certificado | certificado autoassinado no endereço publicado | publicar com certificado válido |
| Lote e apagar base | o lote some quando a base é apagada ou recarregada | seção 7 |

## 12. Visual

Padrão da marca Eng.

- **Cores:** Eng Dark `#090909`, Eng Light `#FCFCFC`, Tech Pink `#C51B88`. Cinzas de apoio: `#191919`,
  `#2B2B2B`, `#5E5E5E`, `#9B9B9B`, `#D9D9D9`, `#EDEDED`, `#F3F3F3`. Rosa só como acento: seleção, setas,
  destaque de alerta. Nunca como fundo de área nem como texto corrido.
- **Fases:** quatro cinzas em ordem, do claro ao escuro: `#D9D9D9`, `#9B9B9B`, `#5E5E5E`, `#090909`.
- **Fonte:** CocoEng. Light para números grandes; Regular para texto; Bold para títulos e rótulos.
- **Forma:** sem cantos arredondados e sem sombra. Linhas finas de 1 px. Rótulos estruturais em maiúsculas
  pequenas com espaçamento.
- **Sem emoji e sem ícone desenhado à mão.** Se precisar de ícone: Material Symbols Outlined, peso 100.
- **Texto:** frases curtas, primeira letra maiúscula só no início. Números no formato brasileiro.
- Largura de referência dos desenhos: 1.440 px, margem lateral de 64 px.

## 13. Ordem de construção e aceite

Ordem sugerida, para que cada etapa já feche um caminho completo:

1. Topo, filtros, cargas com histórico e apagar (seções 3 e 7).
2. Visão geral, Lista de ordens e Ordem (seções 5.1, 5.6, 5.7).
3. Confirmar envio, Destinos (simulado) e Ações registradas (seções 5.8, 8, 5.5).
4. Auditoria das comunicações, Clusterização e Funeral das ordens, com os gatilhos, a análise de cada situação
   e a aba de indicadores (seções 5.2 a 5.4, 5.10 e 6).
5. Agente ciente da tela, leitura da ordem, resumo da carga e sugestão de gatilhos (seção 9).
6. Mapa do portal e correções restantes (seções 3.4 e 11).

Aceite:

- Os números de conferência deste documento aparecem na tela com a carga de 30/11/2026 e filtros em "Tudo".
- Mudar qualquer filtro muda todos os blocos da tela e a lista aberta a partir dela.
- Todo número clicável abre a Lista de ordens com a mesma quantidade mostrada.
- Um envio confirmado aparece em Destinos (simulado) e em Ações registradas, e continua lá depois de uma
  carga nova.
- Com as cinco cargas fictícias, Cargas da base mostra a tabela da seção 7.
- Apagar as cargas fictícias e carregar outra base funciona sem resto da anterior.
- O potencial observado de cada ordem bate com a tabela da seção 5.9.
- Nenhuma tela mostra "ponto N", "perfil", "score", "probabilidade", valor em reais, texto de ganho, telefone, e-mail ou endereço.
- Mudar uma regra em Regras e parâmetros mostra o efeito antes de salvar, recalcula as telas e deixa a mudança
  no histórico.
- Cada gatilho abre a sua análise, e os 40 indicadores continuam acessíveis pela aba de cada tema.
- Com o modelo desligado, todas as telas continuam funcionando.

## 14. O que não fazer

- Não ligar o portal a nenhum sistema da Vivo.
- Não simular resposta de cliente, visita ou devolução. A evolução vem só das cargas.
- Não classificar parceiro como regular ou especializado pelo nome.
- Não criar campo novo no layout das bases.
- Não usar dado real da Vivo em repositório, teste, log ou instrução de modelo.
- Não remover análise, indicador, relatório de carga ou tela de cobertura que o site já tem.
- Não acrescentar tela, filtro ou função que não esteja neste documento sem combinar antes.

## 15. Em aberto, para decisão posterior

- Se os gatilhos continuam também na Visão geral ("O que pede ação agora") ou ficam só nas telas de tema.
- Outras datas no filtro de período, se a Vivo pedir.
- Outras situações de baixa nos destinos simulados, se a Vivo pedir.
