# Recupera+ POC

Prova de conceito Engineering do Brasil para a Vivo, Logística Reversa. Três frentes sobre a mesma base de ordens.
**Comece por `COMECE-AQUI.md`**: situação, pré-requisitos e os prompts de cada fase para o Claude Code.
Depois `CLAUDE.md` (regras e convenções) e `docs/01-contexto-poc.md`.

```
recupera-poc/
├── COMECE-AQUI.md             passagem de bastão: situação, pré-requisitos e prompts por fase
├── CLAUDE.md                  contexto, regras que não se negociam, convenções, ordem de trabalho
├── docker-compose.yml         Postgres 16 e Ollama (desenvolvimento)
├── docker-compose.prod.yml    servidor: Postgres, API e interface (ver "Servidor")
├── deploy/                    publicar.sh e o vhost do nginx do servidor
├── docs/
│   ├── 01-contexto-poc.md     o problema, o fluxo de baixa, as três frentes, pessoas, cronograma
│   ├── 02-dicionario-campos.md   97 colunas da BI + 3 abas do log, com os problemas de qualidade
│   ├── 03-modelo-de-dados.md  raw_*, ordem, evento, tentativa, parceiro, views agg_*, contrato de filtros
│   ├── 04-indicadores.md      especificações dos indicadores (40 depois das decisões do doc 10)
│   ├── 05-telas-e-navegacao.md   15 telas, anatomia, filtros, regra dos botões, mapa de navegação
│   ├── 06-aguardando-definicao.md   17 perguntas à Vivo e o que depende delas
│   ├── 07-backlog.md          ordem de trabalho nas 13 semanas
│   ├── 08-bases-aura-toolbox.md   layout e regras das bases de 17/11
│   ├── 09-comandos-claude-code-aura-toolbox.md   prompts prontos para integrar as duas bases
│   ├── 10-decisoes-posteriores-ao-kit.md   o que mudou depois de 05/11 (prevalece sobre 01 a 07)
│   ├── 11-gatilhos-e-acoes.md     gatilhos, disparo simulado, score e agentes
│   ├── telas/f1 f2 f3/        referência visual: HTML standalone e PNG de cada tela
│   └── Frente N - *.pdf       os documentos apresentados à Vivo
├── backend/                   Spring Boot 3.3, Java 21, Flyway, JdbcTemplate
│   └── src/main/java/br/com/eng/recupera/
│       ├── importacao/        CSV → raw_* → modelo (BI e eventos), Normalizador, JsonDespacho
│       ├── agregacao/         refresh das views agg_* e fase derivada
│       ├── filtro/            FiltroParams (contrato) e FiltroSql (WHERE sobre as views)
│       ├── indicador/f1/      F1Ind01OrdensSemContato: o padrão a replicar
│       ├── exportacao/        listas de abertura e CSV
│       ├── acao/              ações em lote (gravam e exportam, nunca escrevem na Vivo)
│       └── agente/            agente (T7): respostas por regra sobre as consultas das telas; Ollama opcional
├── frontend/                  React 18, TypeScript, Vite, React Router, TanStack Table, Recharts
│   └── src/
│       ├── hooks/useFiltros.ts   filtros na URL: a única porta de entrada e saída
│       ├── contexto/          sessão (login) e estado da base, lidos uma vez e compartilhados
│       ├── components/        Shell, BarraFiltros, Kpi, BarraClicavel, Regua, Estados, Janela, TabelaLista
│       ├── styles/eng.css     sistema visual Eng (tinta, papel, rosa; CocoEng e DM Mono)
│       └── pages/             Entrar, Inicio, Dados, Cobertura e f1/ (Painel, Lista)
└── scripts/
    ├── converter_xlsb.py      .xlsb/.xlsx → CSV UTF-8 ';' (o backend não lê xlsb)
    ├── gerar_amostra.py       CSVs sintéticos; --estresse injeta os defeitos conhecidos
    └── amostra/               bi.csv e eventos.csv gerados (2.000 ordens, modo estresse)
```

## Subir

```bash
docker-compose up -d                                     # Postgres em 5432 e Ollama em 11434
cd backend
export RECUPERA_USUARIO_INICIAL=operacao                 # só na primeira subida, com a tabela usuario vazia
export RECUPERA_SENHA_INICIAL='<12 caracteres ou mais>'  # nunca no repositório; não aparece em log
mvn spring-boot:run                                      # http://localhost:8080 (Java 21)
cd ../frontend && npm install && npm run dev             # http://localhost:5173, /api encaminhado ao 8080
```

Entre em `http://localhost:5173` com o usuário inicial. Em **Dados**, "Carregar a base fictícia" importa os quatro
arquivos de `scripts/base_ficticia/` (empacotados no jar). Para a base da Vivo, carregue os arquivos na ordem da tela.

Variáveis do backend (todas opcionais em desenvolvimento):

| Variável | Para quê | Padrão |
|---|---|---|
| `RECUPERA_DB_URL`, `RECUPERA_DB_USUARIO`, `RECUPERA_DB_SENHA` | banco | Postgres local, `recupera`/`recupera` |
| `RECUPERA_USUARIO_INICIAL`, `RECUPERA_SENHA_INICIAL`, `RECUPERA_NOME_INICIAL` | primeiro usuário, criado se não houver nenhum | sem usuário |
| `RECUPERA_COOKIE_SEGURO` | cookie de sessão só em HTTPS (ligar em servidor) | `false` |
| `RECUPERA_PORTA` | porta HTTP | `8080` |
| `RECUPERA_AGENTE_PROVEDOR` | `ollama` liga o modelo local; vazio, o agente responde por regra | vazio |
| `RECUPERA_AGENTE_LIMITE_SEGUNDOS` | espera pelo modelo antes de voltar à resposta por regra | `90` |
| `RECUPERA_OLLAMA_URL`, `RECUPERA_OLLAMA_MODELO` | agente, com `RECUPERA_AGENTE_PROVEDOR=ollama` | Ollama local |

Testes:

```bash
cd backend && mvn test                                   # unidade, sem banco
TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE=/var/run/docker.sock \
  mvn test -Dtest='*IT,*Test' -Dsurefire.failIfNoSpecifiedTests=false   # unidade e integração (Docker)
cd frontend && npm test && npm run build
```

API principal: `POST/GET/DELETE /api/sessao` (entrar, quem sou, sair); `GET /api/base`, `POST /api/base/carga/{tipo}`
(multipart `arquivo`, `sintetica`), `POST /api/base/ficticia`, `GET /api/base/tarefa/{id}`, `GET /api/base/apagar` e
`DELETE /api/base?confirmacao=APAGAR`; `GET /api/inicio`; `GET /api/cobertura`; `GET /api/f1/indicadores/{codigo}`.
Pedido que altera algo leva o token CSRF do cookie `XSRF-TOKEN` no cabeçalho `X-XSRF-TOKEN`.

## Servidor

Três contêineres (`docker-compose.prod.yml`): Postgres sem porta publicada, API sem porta publicada e a interface
(nginx com o build do Vite, que encaminha `/api`) em `127.0.0.1:3500`. O nginx do servidor termina o HTTPS e encaminha
para a interface (`deploy/nginx-servidor.conf`). Cookie de sessão só em HTTPS. Sem Ollama por enquanto: o agente
responde por regra ("Resposta montada por regra").

Só base fictícia neste ambiente. A base real da Vivo depende das conferências da Fase B (doc 12, seção 12).

Primeira vez, no servidor (os segredos nascem lá e não saem de lá):

```bash
umask 077 && mkdir -p /opt/recupera && cat > /opt/recupera/.env <<EOF
RECUPERA_DB_SENHA=$(openssl rand -hex 24)
RECUPERA_USUARIO_INICIAL=admin
RECUPERA_SENHA_INICIAL=$(openssl rand -base64 30 | tr -d '/+=\n' | cut -c1-20)
RECUPERA_NOME_INICIAL=Administrador
RECUPERA_PORTA_WEB=3500
EOF
# vhost: copiar deploy/nginx-servidor.conf para /etc/nginx/sites-available/recupera, trocar __DOMINIO__,
# ligar em sites-enabled, nginx -t, systemctl reload nginx, certbot --nginx -d <domínio> --cert-name recupera
```

Publicar (de qualquer máquina com acesso SSH; envia o último commit, nunca o `.env`):

```bash
DESTINO=root@<servidor> deploy/publicar.sh
```

A senha do usuário inicial fica em `/opt/recupera/.env` (`RECUPERA_SENHA_INICIAL`), legível só pelo root. Ela só vale
na primeira subida, com a tabela `usuario` vazia. Logs: `docker compose -f docker-compose.prod.yml logs -f api`.

## Estado em 14/12/2026 (branch `onda-0`)

- Ondas 0 e 1 do doc 12: cargas das quatro bases (com Aura e cerca), conferência de cabeçalho, relatório de qualidade,
  data de corte da base, limpeza total, login, cobertura por ponto. Telas T0, T1, T2 e T16, mais o Painel e a Lista da
  Frente 1 no novo sistema visual.
- Onda 2: perfis e potencial, pontos 9, 10, 11 e 15 com análise e lista, tela da ordem, Painel F2, Perfil, Parceiros e
  Painel F3. A migração V9 cria as colunas e views, que o recálculo do fim de cada carga preenche:
  numa base carregada antes da V9, carregar de novo pela tela Dados depois de subir a versão.
- Onda 3: preparar lote com piloto e "Disparar (simulado)", cinco sistemas simulados com protocolo, caixa de saída
  (Integrações), Parâmetros e de-para com histórico e recálculo. A migração V10 só acrescenta a tabela `recalculo` e
  índices: não precisa recarregar a base.
- Rupturas e agente: tela Rupturas (pontos 1 e 4), pontos 5 e 6, e o agente nas três frentes, com respostas montadas
  por regra sobre as mesmas consultas das telas. Sem migração nova.
- Régua, curva e medida: Régua reversa (ponto 12) e Curva (ponto 14) da Frente 3, e a Medida (T15) com grupo de
  controle e "Simular a próxima carga" só com a base fictícia. A migração V11 só acrescenta campos e parâmetros dos dois
  pontos e a marca da simulação no lote: não precisa recarregar a base.
- Resto da onda 5: pontos 2, 3, 7, 8 e 13 com análise e lista, aba Realocação em Parceiros e o painel da Frente 1 com
  os cartões dos pontos 1 a 5. Os quinze pontos estão prontos. A migração V12 só acrescenta campos e parâmetros.
- Indicadores F1-02 a F1-07 no painel da Frente 1, cada um com endpoint próprio, campos, regra e fonte. Sem migração nova.
- Testes: 66 no backend (`mvn test` com os `*IT`, ver acima), 10 no frontend (`npm test`).
- Decisões tomadas sem especificação estão em `docs/06`, "Dúvidas abertas pelo desenvolvimento".

## Estado do kit base (05/11/2026; o kit v2.0 só acrescentou documentação)

- Migrações V1 a V4 aplicadas e testadas em Postgres 16. Consultas do F1-01, da lista e das ações em lote testadas em SQL.
- Frontend compila (`tsc`), testa (`vitest`) e gera build (`vite build`).
- Backend escrito sem compilar (o ambiente de geração não alcança o Maven Central). Primeira tarefa: `mvn test`.
  Os testes de unidade (Normalizador, JsonDespacho) não precisam de banco; `ImportacaoIT` precisa de Docker.
- A base real ainda não chegou. Tudo o que está em `docs/06` é cinza na tela até a Vivo responder.
