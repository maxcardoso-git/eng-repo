# 09 | Comandos para o Claude Code: integrar as bases Aura e Toolbox

Oito sessões, na ordem. Cada bloco entre as linhas `---` é um prompt completo para colar no Claude Code, na raiz do
repositório `recupera-poc`. Não pular a sessão 0: ela coloca o contexto no `CLAUDE.md`, e todas as outras dependem disso.
Ao fim de cada sessão, rodar o critério de aceite antes de seguir.

Antes de começar: copiar `docs/08-bases-aura-toolbox.md`, `scripts/amostra/aura.csv` e `scripts/amostra/cerca.csv` deste
adendo para o repositório, nas mesmas pastas. Os arquivos reais enviados pela Vivo ficam fora do repositório (dado pessoal).

## Sessão 0 | Contexto no CLAUDE.md

---
Leia `docs/08-bases-aura-toolbox.md`. Duas bases novas da Vivo chegaram: o relatório Cerca Eletrônica da Toolbox e o
Mailing Aura Log Reversa. Acrescente ao `CLAUDE.md`, na seção "Como rodar", os dois novos endpoints de importação
(`POST /api/importacao/aura` e `POST /api/importacao/cerca`, ambos CSV) e a ordem de carga BI → eventos → Aura → Cerca.
Acrescente em "Regras que não se negociam", regra 1, a frase: "Telefone e e-mail só existem no banco como HMAC
(`Normalizador.pseudonimo`); nome e endereço da base Aura não são carregados." Acrescente em "Convenções": "Catálogos de
texto que vêm da Vivo (ocorrência da Toolbox, status da Aura) são mapeados por tabela de-para no banco, nunca por `if`
no código." Não altere mais nada. Mostre o diff antes de gravar.

Aceite: `CLAUDE.md` tem as três adições, e nada além delas mudou.
---

## Sessão 1 | Migração V5: camada raw das duas bases

---
Leia `docs/08-bases-aura-toolbox.md` e `backend/src/main/resources/db/migration/V1__raw.sql`. Crie a migração
`V5__raw_aura_cerca.sql` com:

1. `raw_cerca`: uma coluna `text` por coluna do relatório Cerca Eletrônica (as 21 da seção 1 do doc 08, nomes exatamente
   como vieram, entre aspas), mais `carga_id` e `linha`, chave primária `(carga_id, linha)`, no mesmo padrão de `raw_bi`.
2. `raw_aura`: uma coluna `text` por coluna do Mailing Aura (as 45 da seção 2), exceto `nome`, `logradouro`, `numero`,
   `complemento`, `bairro`, `novo_logradouro`, `novo_numero`, `novo_complemento`, `novo_bairro`, `email`, `phone`,
   `telefone recebido` e `telefone válido`. No lugar das duas colunas de telefone, `telefone_hash text` e
   `telefone_valido text`. No lugar de `email`, `tem_email text`. Os campos `novo_*` restantes (`novo_cidade`,
   `novo_estado`, `novo_cep`) e `complemento` entram só como `endereco_alterado text` e `complemento_tipo text`
   (a extração acontece na leitura do CSV, antes de gravar; a raw nunca recebe o dado pessoal).
3. `alter table carga drop constraint` do check de `tipo` e recrie com `'AURA'` e `'CERCA'` incluídos, e acrescente
   `linhas_sem_ordem int not null default 0`.
4. Tabelas `de_para_ocorrencia (texto_origem text primary key, motivo_normalizado text not null, insucesso boolean)` e
   `de_para_status_aura (texto_origem text primary key, status_normalizado text not null)`, com os valores vistos nas
   seções 1.1 e 2.1 já inseridos. Para `de_para_ocorrencia`, `motivo_normalizado` usa o mesmo catálogo de `tentativa.motivo`
   quando houver correspondência; se não houver, use o texto em caixa alta sem acento e me liste os casos.

Nunca edite V1 a V4. Rode `mvn test` (os testes de integração com Testcontainers precisam aplicar a V5 sem erro).

Aceite: `mvn test` verde; `\d raw_aura` não tem nenhuma coluna de nome, endereço, e-mail ou telefone em claro.
---

## Sessão 2 | Migração V6: modelo (contato_aura, ocorrencia_toolbox)

---
Leia `docs/08-bases-aura-toolbox.md` (seções 1.2, 2.2, 3 e 4) e `V2__modelo.sql`. Crie `V6__modelo_aura_cerca.sql` com:

1. `contato_aura`: `id bigserial`, `carga_id`, `ordem_id bigint not null references ordem(id)`, `disparo_em timestamptz
   not null`, `telefone_hash text`, `telefone_valido boolean`, `status text`, `status_normalizado text`, `status_cliente
   text`, `parceiro_id bigint references parceiro(id)` (de `empresa`), `opcoes date[]`, `data_selecionada date`,
   `veio_silencio boolean`, `endereco_alterado boolean`, `tem_ponto_referencia boolean`, `inadimplente boolean`,
   `tem_email boolean`, `email_alterado boolean`, `cd_destino text`, `canal_correios boolean`, `erro_validacao text`,
   `duplicado_de bigint references contato_aura(id)`. Índice único em `(ordem_id, disparo_em, telefone_hash)` para
   dedup entre cargas.
2. `ocorrencia_toolbox`: `id bigserial`, `carga_id`, `ordem_id bigint not null references ordem(id)`, `parceiro_id bigint
   references parceiro(id)`, `ocorrencia text`, `motivo_normalizado text`, `ocorrido_em timestamptz not null`,
   `lat_ocorrencia numeric(10,7)`, `long_ocorrencia numeric(10,7)`, `lat_destino numeric(10,7)`, `long_destino
   numeric(10,7)`, `distancia_m numeric(10,2)`, `raio_m int`, `posicao text not null check (posicao in
   ('DENTRO','FORA','SEM_COORDENADAS'))`, `insucesso boolean`, `processado_em timestamptz`. Índice único em
   `(ordem_id, ocorrido_em, ocorrencia)`.
3. Em `ordem`, três colunas derivadas, preenchidas pela carga: `contatos_aura int not null default 0`,
   `ultima_posicao_toolbox text` (DENTRO/FORA/SEM_COORDENADAS/null) e `devolvido_segundo_aura boolean not null default false`.
4. Comentários SQL (`comment on column`) citando a coluna de origem de cada campo, como o doc 03 pede.

Atualize `docs/03-modelo-de-dados.md` com as duas tabelas e as três colunas novas. Rode `mvn test`.

Aceite: `mvn test` verde; `docs/03` descreve `contato_aura` e `ocorrencia_toolbox` com as colunas de origem.
---

## Sessão 3 | Normalizador: pseudonímia, vírgula decimal, datas da Aura

---
Leia `backend/.../importacao/Normalizador.java` e `NormalizadorTest.java`. Acrescente, com um teste JUnit para cada
caso (sem banco):

1. `pseudonimo(String valor)`: HMAC-SHA256 em hex (64 caracteres) com a chave de `RecuperaProperties.pseudonimo().chave()`,
   lida da variável de ambiente `RECUPERA_PSEUDONIMO_CHAVE`. Sem a variável a aplicação deve falhar ao subir com a
   mensagem "RECUPERA_PSEUDONIMO_CHAVE não definida". Valor nulo ou vazio devolve nulo. Teste: mesmo valor, mesmo hash;
   valores diferentes, hashes diferentes; o hash nunca contém o valor original.
2. `decimalVirgula(String v)`: "-23,4518464000" → -23.4518464; "1022,64" → 1022.64; "0,0000000000" → 0.0; nulo → nulo.
   Não confundir com `coordenada(String)`, que trata o inteiro /1e7 do BI. Documente a diferença no Javadoc.
3. `dataHoraSeparada(String data, String hora)`: "15/11/2026" + "06:49:10" → LocalDateTime. Hora ausente → meia-noite.
4. `dataAura(String v)`: aceita "2026-10-01 00:00:00", "2026-10-01", "qui 01/10/2026" (ignora o dia da semana) e "N/A"
   (→ nulo).
5. `naoAplicavel(String v)`: "N/A", "n/a", vazio e nulo → nulo; o resto, trim.
6. `simNao` deve aceitar "Nao" sem til, além de "Não" e "Sim".
7. `posicaoToolbox(String status)`: "Dentro do raio" → DENTRO, "Fora do raio" → FORA, "Sem coordenadas" →
   SEM_COORDENADAS; qualquer outro texto lança `IllegalArgumentException` com o texto recebido (nunca silencioso).
8. `tipoDomicilio` já existe: teste que "AP 5 COND RESIDENCIAL FLORA" → APARTAMENTO e "CS CASA2" → CASA.

Nos testes, use telefones claramente fictícios (5511900000001). Rode `mvn test`.

Aceite: `mvn test` verde, cobertura dos oito itens, nenhum valor real de telefone no código.
---

## Sessão 4 | Importadores e endpoints

---
Leia `ImportacaoEventoService.java`, `ImportacaoController.java`, `CsvRaw.java`, `ParceiroCache.java` e as seções 1.2,
2.2 e 4 do `docs/08-bases-aura-toolbox.md`. Implemente, seguindo exatamente o padrão do importador de eventos:

1. `ImportacaoCercaService`: lê o CSV (cabeçalho igual ao do relatório; `scripts/amostra/cerca.csv` é o exemplo), grava
   `raw_cerca`, depois `ocorrencia_toolbox` resolvendo `ordem_id` por `ordem.ordem_id_bi = "Número Pedido"` e
   `parceiro_id` por `ParceiroCache` (nome da transportadora, com `codigo_opl` = "ID Transportadora"). Linhas com
   `"Tipo Pedido" <> 'Pedido Reversa'` são rejeitadas e contadas. Linhas sem ordem correspondente ficam só na raw e
   contam em `carga.linhas_sem_ordem`. Dedup pelo índice único (`on conflict do nothing`, contando em `duplicados`).
   Ao fim, atualiza `ordem.ultima_posicao_toolbox` com a posição da ocorrência mais recente de cada ordem e chama
   `AgregacaoService.refresh()`.
2. `ImportacaoAuraService`: idem para o Mailing Aura (`scripts/amostra/aura.csv`). Antes de gravar a raw, aplica
   `pseudonimo` no telefone, descarta nome, endereço e e-mail (a raw nunca os recebe), calcula `telefone_valido`,
   `tem_email`, `endereco_alterado`, `complemento_tipo` via `tipoDomicilio`. Grava `contato_aura` com `opcoes` como
   array das seis datas não nulas. Ao fim, atualiza `ordem.contatos_aura`, `ordem.devolvido_segundo_aura`
   (`status_normalizado = 'JA_DEVOLVIDO'`) e, se `ordem.tipo_domicilio = 'INDEFINIDO'`, preenche com `complemento_tipo`.
3. Endpoints `POST /api/importacao/cerca` e `POST /api/importacao/aura` no `ImportacaoController`, mesma assinatura
   dos existentes (multipart `arquivo`, `dataCorte` opcional, `sintetica` opcional).
4. `GET /api/cargas/{id}` passa a devolver `linhasSemOrdem`.
5. Log: só contagens. Nenhuma linha de log pode conter o valor de uma coluna da Aura. Acrescente um teste que importa
   `aura.csv` com um appender de teste e verifica que o log não contém nenhum telefone nem nome da amostra.
6. Teste de integração (Testcontainers) para cada importador: importa `bi.csv` da amostra, depois a base nova, e
   verifica contagens, dedup na reimportação e `linhas_sem_ordem` para uma ordem inexistente.

Rode `mvn test`.

Aceite: `mvn test` verde; `curl -F arquivo=@scripts/amostra/cerca.csv localhost:8080/api/importacao/cerca` responde com
as contagens e a segunda chamada igual devolve `duplicados` = total de linhas.
---

## Sessão 5 | Indicadores: F2-B7, F2-B6 e os ajustes em F1-01, F1-04, F1-07, F2-B5

---
Leia `docs/04-indicadores.md`, `F1Ind01OrdensSemContato.java`, `V3__agregacoes.sql` e `docs/08-bases-aura-toolbox.md`.
Primeiro, escreva em `docs/04-indicadores.md` as especificações abaixo, no mesmo formato dos demais (nome, pergunta que
responde, campos, fórmula, chaves de pesquisa, fonte). Depois implemente, uma view materializada e um endpoint por
indicador, no padrão da fatia F1-01:

1. **F2-B7 | Visita dentro ou fora do raio.** Ocorrências da Toolbox por `posicao` (DENTRO, FORA, SEM_COORDENADAS), com
   taxa de insucesso em cada uma, por parceiro, cluster, UF, safra e motivo normalizado. Campos: Status, Distância,
   Raio Configurado, Foi Insucesso, Transportadora. Fonte: `ocorrencia_toolbox`. Endpoint `/api/f2/indicadores/b7`.
   Série para barra clicável (clicar em FORA vira chip `posicao=FORA`).
2. **F2-B6 | Insucesso seguido de coleta.** Ordens com ocorrência de insucesso na Toolbox e `data_coleta` posterior,
   por número de dias entre o insucesso e a coleta e por motivo normalizado do insucesso. Fonte: `ocorrencia_toolbox`
   + `ordem`. Endpoint `/api/f2/indicadores/b6`.
3. **F1-01**: "sem contato" passa a exigir também `ordem.contatos_aura = 0`. Atualize a view `agg_f1_01_sem_contato`
   em uma migração nova (`V7__agg_aura_cerca.sql`, com `drop materialized view` e recriação; nunca edite V3) e o campo
   `campos` da resposta, acrescentando "Mailing Aura: ordem, Data de envio".
4. **F1-04**: quando houver `contato_aura`, o primeiro contato é `min(disparo_em)`; senão, mantém o evento JORNADA.
   A resposta diz qual fonte foi usada por ordem (`fonteContato`: AURA ou EVENTO).
5. **F1-07**: canal CORREIOS passa a contar também `contato_aura.canal_correios = true`.
6. **F2-B5** scorecard: nova dimensão "Registro de posição" = 1 - (SEM_COORDENADAS fora de "Entregue no CD") /
   ocorrências do parceiro. Até a Vivo responder a pergunta T2, a dimensão aparece marcada "preliminar".
7. **F3 lista "Devolvido segundo a Aura, sem coleta"**: `ordem.devolvido_segundo_aura and not coletado`, exportável,
   marcada preliminar. Endpoint `/api/f3/listas/devolvido-sem-coleta`.

Registre as views novas em `agregacao` com a ordem de dependência. Teste de cada indicador com fixture sintética que
contenha o defeito que ele trata (ordem com ocorrência sem coordenadas; ordem com Aura e sem evento; coleta anterior ao
insucesso, que não pode contar em B6). Rode `mvn test`.

Aceite: os sete endpoints respondem com `campos` e `fonte`; `mvn test` verde; `docs/04` tem B6 e B7.
---

## Sessão 6 | Frontend: Painel F2, tela Parceiro, tela de ordem

---
Leia `docs/05-telas-e-navegacao.md`, `docs/telas/f2/Painel.png`, `docs/telas/f2/Parceiro.png`, `src/pages/f1/Painel.tsx`
e `src/hooks/useFiltros.ts`. Implemente:

1. No Painel F2, um bloco "Visita dentro ou fora do raio" (F2-B7) com `BarraClicavel` por posição; clicar filtra
   (`setFiltro('posicao', ...)`) e vira chip. Ao lado, o Kpi "Insucesso seguido de coleta" (F2-B6) com "Ver ordens"
   levando à lista `/f2/lista/insucesso-coleta` com os filtros na URL.
2. `useFiltros` e `BarraFiltros` ganham o filtro `posicao` (DENTRO, FORA, SEM_COORDENADAS) e `FiltroParams` no
   backend o aceita em todos os indicadores que leem `ocorrencia_toolbox`.
3. Na tela Parceiro, a dimensão "Registro de posição" no scorecard, com a etiqueta "preliminar" (pergunta T2).
4. Na tela de ordem (`/ordem/:id`), a linha do tempo passa a intercalar os disparos da Aura (ícone de contato, status
   normalizado, "telefone válido" sim/não, nunca o hash) e as ocorrências da Toolbox (ícone de visita, posição,
   distância em metros). Nada de telefone, nome ou endereço na tela.
5. Teste Vitest para o filtro `posicao` no `useFiltros` e para a renderização da linha do tempo com os dois tipos.

Rode `npm test` e `npm run build`.

Aceite: build limpo; clicar em "Fora do raio" no Painel F2 refaz as consultas com `?posicao=FORA` e o chip aparece.
---

## Sessão 7 | Amostra sintética e relatório de qualidade

---
Leia `scripts/gerar_amostra.py` e `docs/08-bases-aura-toolbox.md`. Acrescente ao gerador as opções `--aura` e `--cerca`,
que produzem `scripts/amostra/aura.csv` e `scripts/amostra/cerca.csv` com os cabeçalhos exatos dos arquivos da Vivo
(os dois CSVs que já estão na pasta são o modelo: mantenha as colunas e a ordem). Regras do gerador:

- Nomes, telefones, endereços e e-mails sempre fictícios e reconhecíveis como tal (telefones 55119000000NN, nomes
  "CLIENTE FICTICIO NN", logradouro "RUA FICTICIA"). Nunca copiar valores de arquivo real.
- As ordens referenciadas existem em `bi.csv` (80%) ou não (20%, para testar `linhas_sem_ordem`).
- Cerca: 10% "Sem coordenadas", metade delas em "Entregue no CD"; distâncias coerentes com a posição e o raio de 300 m;
  vírgula decimal nas coordenadas e na distância; formatos de data e hora iguais aos do relatório.
- Aura: 15% com `data_selecionada`; 5% "Cliente já devolveu" em ordens não coletadas no BI; `N/A` nos campos vazios;
  "Nao" sem til em `inadimplente`.
- `--estresse` continua funcionando e passa a gerar também as duas bases.

Depois, no `GET /api/cargas/{id}`, acrescente para AURA e CERCA os contadores `linhasSemOrdem`, `semCoordenadas`,
`foraDoCatalogo` (textos de ocorrência ou status que não estão nas tabelas de-para). Textos fora do catálogo nunca
param a carga: entram com `motivo_normalizado` nulo e aparecem no relatório para a Vivo responder.

Aceite: `python scripts/gerar_amostra.py --aura --cerca` regenera as duas amostras; importá-las devolve os contadores
novos; `grep -ri "telefonica\|@gmail\|@hotmail" scripts/amostra/` não encontra nada.
---

## Sessão 8 | Documentação e fechamento

---
Atualize, sem inventar nada que a Vivo não tenha dito:

1. `docs/06-aguardando-definicao.md`: crie a seção "Bases de 17/11" com as seis perguntas enviadas ao Rodrigo
   (A1 granularidade e histórico da Aura; A2 catálogo de status, veio_silencio e TRANSFERIDO HO; A3 se data_selecionada
   vira agendamento; T1 relatório diário ou histórico completo; T2 "Sem coordenadas" como falha de registro; T3 catálogo
   de ocorrência igual ao do BI). Mova para "resolvido em 17/11" o que as bases responderam: dentro/fora do raio (B7),
   insucesso com hora e geo (B6), regra voluntário = adimplente, canal Correios. Em F1-A2, troque "excluído em 16/11" por
   "excluído em 16/11; a base Aura mostra data escolhida pelo cliente, aguardando pergunta A3".
2. `docs/02-dicionario-campos.md`: inclua as duas bases apontando para o doc 08, e na seção "Problemas de qualidade" os
   casos novos (vírgula decimal, N/A, "Nao" sem til, coordenadas 0,0, dia da semana na data).
3. `docs/07-backlog.md`: marque as sessões 1 a 7 deste doc como concluídas com a data, e acrescente os itens que
   ficaram preliminares (B5 registro de posição, F3 devolvido sem coleta, F1-A2) como dependentes das perguntas A3 e T2.
4. `README.md`: ordem de carga e a variável `RECUPERA_PSEUDONIMO_CHAVE` no "Como rodar".

Por fim, rode `mvn test`, `npm test`, `npm run build`, suba tudo com `docker compose up -d` e importe as quatro amostras
na ordem (bi, eventos, aura, cerca). Me mostre a resposta de `GET /api/cargas/ultima` e do endpoint `/api/f2/indicadores/b7`.

Aceite: tudo verde; os dois documentos citam as perguntas pelo código (A1..A3, T1..T3); nenhuma resposta da Vivo foi
presumida.
---

## Se algo travar

- Maven sem acesso ao repositório central: configurar o proxy ou o espelho da Eng no `~/.m2/settings.xml` antes da sessão 1.
- Testcontainers precisa de Docker rodando. Sem Docker, rodar só os testes de unidade: `mvn test -Dgroups=unidade`.
- Se uma ordem da Aura ou da Cerca não existir no BI, isso é esperado na amostra e no real: fica na raw, conta em
  `linhasSemOrdem`, e a Vivo responde a pergunta 15 (mapeamento de identificadores). Não "consertar" a chave no código.
