# COMECE AQUI | Recupera+ POC, partida do zero (kit v2.0, 10/12/2026)

Este arquivo é a passagem de bastão. Quem assume o desenvolvimento lê este arquivo inteiro uma vez e depois cola os
prompts, na ordem, no Claude Code aberto na raiz desta pasta.

## 0. Atualização de 11/12/2026 (kit v3.0): leia antes de tudo

A Vivo respondeu em 11/12 aos quinze pontos. O que muda para quem desenvolve:

- **`docs/12-especificacao-tela-a-tela.md` é o documento de trabalho.** Diz, tela por tela, o que precisa funcionar.
  Onde ele divergir dos docs 04, 05, 07 e 11 e das fases abaixo, vale o doc 12.
- Os "gatilhos" G1.1 a G3.5 do doc 11 viraram **pontos 1 a 15**. Cada ponto começa por uma análise (o que os dados
  mostram) e só depois lista, recomenda e registra.
- **Base fictícia nova** em `scripts/base_ficticia/`, com as 97 colunas da base por ordem, eventos de todas as ordens,
  Aura e cerca. Gerador: `scripts/gerar_base_ficticia.py`. Substitui `scripts/amostra/`, que fica só como histórico.
  `docs/13-base-ficticia-e-cobertura.md` explica a base e o que a base recebida da Vivo cobre em cada ponto.
- **Requisitos novos:** a Vivo precisa conseguir apagar toda a base e subir a dela pela própria ferramenta (tela T2);
  as integrações com Torre, Aura, motor, SAP e gestão de parceiros são simuladas dentro da aplicação (doc 12, seção 6);
  o agente precisa funcionar também sem modelo configurado (doc 12, seção 7).
- A ordem de construção passa a ser a da seção 10 do doc 12. As Fases 0 a 3 abaixo continuam valendo como onda 0;
  as Fases 4 a 10 servem de referência para os prompts, com o conteúdo do doc 12.
- O material que será apresentado à Vivo está em `docs/Proposta refinada - v3.3.pdf`. Serve de referência do que a
  Vivo vai esperar ver. Onde o PDF e o doc 12 divergirem, pergunte ao Rafael.
- Decidido em 11/12: telefone e e-mail em claro, sem hash (doc 10, seção 5); agente com modelo local, hospedado junto
  com a POC, sem SDK Violeta (doc 12, seção 7).
- Não verificado: o importador do kit ainda não foi executado contra a base fictícia nova (o backend nunca foi
  compilado). É o primeiro teste da onda 0.

## 1. Situação

- A POC Recupera+ é da Engineering do Brasil para a Vivo (Logística Reversa). Três frentes sobre a mesma base de ordens
  de desconexão: auditoria das comunicações, perfis de ordem e régua reversa com funeral das ordens.
- O código que estava em desenvolvimento **não está disponível**. O trabalho recomeça deste kit.
- O kit traz documentação completa, migrações V1 a V4, importadores da base por ordem e dos eventos, um indicador
  ponta a ponta (F1-01) e os componentes base do frontend. O backend **nunca foi compilado** (foi escrito em ambiente
  sem acesso ao Maven Central). A Fase 0 existe para isso.
- Em 16/11 a Frente 1 foi demonstrada à Vivo rodando localmente. A Vivo espera ver, na próxima agenda, um caminho por
  frente: painel, gatilho aceso, lista, agente, disparo simulado, registro.

## 2. O que você precisa antes de abrir o Claude Code

| Item | Como obter |
|---|---|
| Java 21, Maven 3.9+, Node 20+, Docker, Python 3.10+ | Instalar localmente |
| Claude Code | Aberto na raiz de `recupera-poc/` |
| Repositório git novo | `git init` nesta pasta, primeiro commit com o kit como veio. Definir com o Rafael onde o remoto fica |
| Bases reais da Vivo (03/11 e 17/11) | Pedir ao Rafael Berlezi. Ficam **fora** do repositório. Para desenvolver, use `scripts/amostra/` |
| Ambiente de hospedagem da POC | Alinhar com o Tiago Cardoso (deploy) |

## 3. Ordem de leitura (uma hora)

1. `CLAUDE.md`: regras que não se negociam e convenções.
2. `docs/01-contexto-poc.md`: o problema e as três frentes.
3. `docs/10-decisoes-posteriores-ao-kit.md`: o que mudou depois de 05/11. **Prevalece sobre os docs 01 a 07.**
4. `docs/11-gatilhos-e-acoes.md`: a camada que a Vivo pediu em 30/11.
5. `docs/Da analise a acao - gatilhos, agentes e pilotos - v2.21.pdf`: o material que vai à Vivo; o anexo mostra o
   caminho de telas de cada gatilho.
6. `docs/telas/`: as 15 telas de referência (HTML e PNG).

## 4. Perguntas ao Rafael (não travam o início)

| # | Pergunta | Precisa estar respondida antes de |
|---|---|---|
| 1 | Telefone e e-mail da Aura ficam só como hash (doc 08) ou são carregados em claro? | Fase 3 |
| 2 | Onde fica o repositório remoto e quem tem acesso? | Fase 0 |
| 3 | Qual o ambiente de publicação e a data da próxima agenda com a Vivo? | Fase 7 |
| 4 | A base completa chegou? E as respostas da Vivo sobre os gatilhos? | Fase 8 |

## 5. Como trabalhar com o Claude Code

- Uma sessão por prompt. Ao terminar, rode o critério de aceite, faça commit e só então passe ao próximo.
- Todo prompt abaixo manda **listar antes de alterar**. Leia a lista; se algo não bater com os documentos, corrija o
  documento ou peça ajuste, não deixe o agente decidir sozinho.
- Especificação ambígua não se deduz: registra-se em `docs/06-aguardando-definicao.md` e implementa-se o que der,
  marcado como preliminar (CLAUDE.md, último parágrafo).
- Dado real da Vivo nunca entra em teste, log, commit ou prompt.

## 6. Fases e prompts

### Fase 0 | Colocar o kit de pé

```
Leia CLAUDE.md, README.md e docs/07-backlog.md. O backend deste kit nunca foi compilado.
1. Rode `docker compose up -d` e `cd backend && mvn test`. Liste todos os erros de compilação e de teste, agrupados
   por causa, antes de corrigir qualquer um.
2. Corrija só o necessário para compilar e passar os testes existentes. Não mude regra de negócio, não renomeie
   classe, não edite migração V1 a V4. Se um teste estiver errado em relação aos docs 02 a 04, me mostre antes.
3. Rode `cd frontend && npm install && npm test && npm run build`.
4. Suba backend e frontend, carregue `scripts/amostra/bi.csv` e `scripts/amostra/eventos.csv` pelos endpoints do
   README e confirme que o indicador F1-01 aparece no Painel F1 e que o clique em uma barra vira chip e filtra.
5. Escreva em docs/07-backlog.md, no topo, uma linha com a data e o que precisou ser corrigido.
Aceite: `mvn test` verde, `npm test` verde, F1-01 na tela com a amostra sintética.
```

### Fase 1 | Trazer o contexto para o estado atual

```
Leia docs/10-decisoes-posteriores-ao-kit.md e docs/11-gatilhos-e-acoes.md. Compare com docs/01 a 07, com as
migrações e com o código. Liste, sem alterar nada:
1. Cada ponto em que docs 01 a 07 contradizem o doc 10 (arquivo e linha).
2. Cada ponto do código que implementa algo que o doc 10 retirou (F1-A2, destino do equipamento) ou que usa nome que
   mudou ("BI" em texto de interface, tipo de material no corte micro).
Depois da minha aprovação: aplique as correções nos documentos e no código, crie a migração da coluna derivada
`ordem.tipo_cancelamento` (doc 10, seção 1) e ajuste o importador e o gerador de amostra. Rode os testes.
Aceite: nenhuma referência a F1-A2 como indicador ativo; filtro de tipo de material com dois valores; testes verdes.
```

### Fase 2 | Fundação que falta

```
Leia docs/07-backlog.md, seção "Fundação", e docs/02 e 03. Implemente os itens ainda abertos, um por vez, cada um com
teste: importador da aba de coletas, importador da aba RESULTADO_QUERY, tabela ordem_mapeamento com carga por CSV,
relatório de qualidade da carga (GET /api/cargas/{id}), AgregacaoService.refresh() com todas as views agg_* na ordem
de dependência, testes de ingestão com cada defeito da seção D do dicionário, e a tela de ordem compartilhada
(/ordem/:id) conforme docs/05 e docs/telas. Antes de cada item, diga o que vai criar e em que arquivos.
Aceite: backlog da Fundação todo marcado; `mvn test` e `npm test` verdes; tela de ordem abrindo a partir da lista F1.
```

### Fase 3 | Bases Aura e Toolbox

Antes: pergunta 1 da seção 4 respondida. Se a resposta for "em claro", peça ao Rafael a revisão do doc 08, seção 3,
antes de começar.

```
Siga docs/09-comandos-claude-code-aura-toolbox.md, da Sessão 0 à Sessão 8, uma sessão por vez, rodando o critério de
aceite de cada uma antes da seguinte. Não pule a Sessão 0.
```

### Fase 4 | Frente 1 completa

```
Leia docs/04-indicadores.md (Frente 1), docs/05-telas-e-navegacao.md e docs/telas/f1. Implemente, no padrão de
F1Ind01OrdensSemContato e de pages/f1/Painel.tsx: F1-02 a F1-08, F1-A1, F1-A3, F1-A4 (F1-A2 foi retirado; F1-A5 é
opcional e fica para depois). Depois as telas: Painel F1 completo, Lista de abertura, Rupturas e a visão de ordem.
Um indicador por vez: endpoint, teste com fixture que tenha o defeito de dado que ele trata, bloco na tela.
Indicador que depende de campo não recebido vira bloco "Aguardando definição", com o número da pergunta do doc 06.
Aceite: as cinco telas de docs/telas/f1 reproduzidas sobre a amostra sintética; todo número cita campos e fonte.
```

### Fase 5 | Frente 2 completa

```
Leia docs/04-indicadores.md (Frente 2), docs/05 e docs/telas/f2. Implemente F2-01 a F2-08 e F2-B1 a F2-B5 (B6 e B7 já
vieram na Fase 3). F2-08 é a versão por regras e usa os motivos de insucesso como variável de perfil (doc 10, seção
1); grave ordem.perfil no refresh. Telas: Painel F2, Lista, Perfil, Parceiro (scorecard) e a visão de ordem.
Não implemente k-means: fica para depois da base completa.
Aceite: as cinco telas de docs/telas/f2 reproduzidas; clique no parceiro filtra o painel; testes verdes.
```

### Fase 6 | Frente 3 completa

```
Leia docs/04-indicadores.md (Frente 3), docs/05 e docs/telas/f3. Implemente F3-01 a F3-08 e F3-C1 a F3-C5, a edição
da tabela parametro na interface (com registro de quem alterou), a régua reversa com lista nominal e exportação, a
curva de retorno marginal, a lista de 25 meses ou mais exportável (doc 10) e as listas para o comitê (apta e
reentrada). Onde depender de SAP, de custo ou das regras do motor, bloco "Aguardando definição".
Aceite: as cinco telas de docs/telas/f3 reproduzidas; alterar X ou N na tela muda a régua e fica registrado.
```

### Fase 7 | Portal, upload e login

```
Leia docs/10-decisoes-posteriores-ao-kit.md, seção 6. Implemente:
1. Página inicial com três cartões (uma frente cada), data e estado da última carga e atalho para o upload.
2. Tela de upload: base por ordem, eventos, Aura e Cerca, em CSV; ao terminar, mostra o relatório de qualidade da
   carga. Arquivo .xlsb ou .xlsx é recusado com a instrução de converter (scripts/converter_xlsb.py).
3. Login com usuário e senha: Spring Security, tabela de usuários, senha com BCrypt, sessão por cookie. Sem perfis.
   Usuário inicial criado por variável de ambiente, nunca em migração nem em código.
Antes de começar, liste os arquivos que vai criar e as dependências novas.
Aceite: sem login nada abre; upload da amostra sintética pela tela atualiza os três painéis; testes verdes.
```

### Fase 8 | Gatilhos e disparo simulado

```
Leia docs/11-gatilhos-e-acoes.md inteiro e as páginas do anexo no PDF de docs/. Implemente na ordem:
1. A migração da seção 2 (tabela gatilho com as quinze linhas, parâmetros da seção 5, colunas novas em acao_lote e
   acao_lote_ordem, evento_despacho.tem_email).
2. As quinze consultas, reaproveitando a consulta do indicador indicado em "Conferir". Uma por vez, cada uma com
   teste sobre a amostra sintética. Gatilho que depende de dado não recebido nasce com estado AGUARDANDO.
3. A API da seção 3.
4. No painel de cada frente, o bloco "Gatilhos"; a lista com "Por que acendeu", a recomendação e os botões
   "Preparar com o agente" e "Disparar (simulado)"; o histórico de lotes.
5. O disparo com `piloto: true`, a exportação com ACAO e CONTROLE e a tela de medida.
Todo gatilho aparece com o rótulo "preliminar" e o valor do parâmetro que usa. Nada é enviado a sistema nenhum.
Comece pelos três do caminho de demonstração: G1.5, G2.1 e G3.1. Mostre-os funcionando antes dos outros doze.
Aceite: para G1.5, G2.1 e G3.1, o caminho painel, lista, disparo simulado e registro funciona de ponta a ponta.
```

### Fase 9 | Score e agentes

```
Leia docs/11-gatilhos-e-acoes.md, seção 6. Implemente:
1. IA1: score por regras, com os pesos em parametro e editáveis; coluna ordem.score calculada no refresh; a tela mostra
   as variáveis que pesaram em cada ordem. Use o score para ordenar as listas de G2.5, G3.1 e G3.4.
2. IA2: o agente de cada frente, com Spring AI, uma ferramenta por indicador e uma por gatilho. Ele responde citando
   campos e fonte, respeita os filtros da URL, explica por que a ordem acendeu e prepara relato, lote e rascunho.
   Nunca recebe telefone, e-mail, nome, endereço ou CPF. Texto gerado é sempre apresentado como "rascunho".
3. IA5: curva de devolução por safra e painel de previsibilidade, se a base tiver mais de uma safra; senão, bloco
   "Aguardando definição".
4. IA6: dossiê por ordem para o comitê, sobre a amostra sintética, marcado como dependente do log de eventos completo.
Não implemente modelo treinado nem nada da lista "não implementar" do doc 10, seção 4.
Aceite: o agente de cada frente responde a três perguntas de teste sem erro de fato e sem dado pessoal na resposta.
```

### Fase 10 | Validação e publicação

```
Leia docs/07-backlog.md, seções "Validação" e "Entrega". Implemente o teste cego, a verificação com a base de
estresse e a revisão automática de dado pessoal em logs, testes e prompts. Depois prepare a publicação: Dockerfile do
backend e do frontend, compose de produção com variáveis de ambiente para banco, usuário inicial e chave de
pseudonimização, e um roteiro de demonstração das três frentes em docs/. Não publique nada: só prepare e me mostre.
Aceite: `docker compose -f docker-compose.prod.yml up` sobe o ambiente completo em máquina limpa.
```

## 7. Se o prazo apertar

O que a Vivo precisa ver primeiro é um caminho por frente. A sequência mínima é: Fase 0; Fase 1; da Fase 2, o
relatório de qualidade e a tela de ordem; da Fase 4, o Painel F1 com F1-01, F1-06 e F1-07; da Fase 5, o Painel F2 com
F2-03, F2-04 e F2-08; da Fase 6, o Painel F3 com F3-01, F3-05 e F3-07; a Fase 7; e da Fase 8, os gatilhos G1.5, G2.1
e G3.1 com disparo simulado. O restante entra depois, na ordem das fases.

## 8. O que não fazer

- Não escrever em sistema da Vivo, nem simular que escreve.
- Não inventar número, regra ou campo que os documentos não trazem.
- Não implementar o que o doc 10 retirou ou marcou como "não implementar".
- Não colocar base real da Vivo no repositório.
