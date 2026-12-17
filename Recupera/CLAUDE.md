# Recupera+ POC | Vivo Logística Reversa

Prova de conceito da Engineering do Brasil (Eng) para a Telefônica Brasil (Vivo), área de Logística Reversa.
Três frentes sobre a mesma base de ordens de desconexão e coleta de equipamentos (HGU, decodificador):

1. **Auditoria das comunicações**: o que a Vivo fez para falar com o cliente antes de cada visita.
2. **Clusterização do churn**: quem não devolve o equipamento, agrupado por comportamento, com ação por grupo.
3. **Funeral das ordens e baixa de ativos**: provar que tudo foi tentado antes de baixar, e avisar a tempo quando não foi (régua reversa).

**Pacote v4.8 (17/12/2026).** O documento de trabalho é `docs/15-pacote-de-atualizacao-v4.md`, com os esboços em
`docs/telas/v4/`. Ele vale sobre os docs 05 e 12 em navegação, nome de tela, texto e organização; os cálculos seguem o
doc 12 com as correções da seção 11 do doc 15. Nenhuma tela mostra "ponto N" nem "perfil": cada situação tem nome em
frase (seção 6) e o que era perfil é o comportamento do cliente. Cada carga fica guardada com a sua data
(`carga_base`, `carga_ordem`); as ações registradas guardam o número da ordem e sobrevivem às cargas. A lista de ordens é
uma só (`/ordens`, `GET /api/ordens`): o recorte vem na URL (`situacao`, `quadro` e `linha`, `aberto`), separado dos filtros.

**Kit v3.0 (11/12/2026).** O documento de trabalho é `docs/12-especificacao-tela-a-tela.md`; a base de desenvolvimento é `scripts/base_ficticia/` (doc 13). Onde o doc 12 divergir dos docs 04, 05, 07 e 11, vale o doc 12.

**Kit v2.0 (10/12/2026).** O kit base é de 05/11; `docs/10-decisoes-posteriores-ao-kit.md` reúne o que mudou depois e
prevalece sobre os docs 01 a 07. A ordem de trabalho está em `COMECE-AQUI.md`.

Leia `docs/01-contexto-poc.md` e `docs/10-decisoes-posteriores-ao-kit.md` antes de qualquer tarefa. As especificações de cada indicador estão em `docs/04-indicadores.md`
e são a fonte da verdade: o nome, os campos, a fórmula e as chaves de pesquisa de cada um.

## Stack

- Backend: Java 21, Spring Boot 3.3, Flyway, PostgreSQL 16, acesso a dados com JdbcTemplate (cargas e agregações são SQL
  set-based; JPA fica disponível para entidades de apoio se o desenvolvedor preferir). Maven.
- Frontend: React 18, TypeScript, Vite, React Router, TanStack Table, Recharts.
- Agente: Spring AI com Ollama (modelo local). Provedor trocável por configuração.
- Infra local: `docker-compose.yml` sobe Postgres e Ollama. Backend e frontend rodam fora do Docker em desenvolvimento.

## Como rodar

```bash
docker compose up -d                      # postgres em 5432, ollama em 11434 (ou docker-compose, conforme a instalação)
cd backend && mvn spring-boot:run         # API em http://localhost:8080 (Maven 3.9+, Java 21)
cd frontend && npm install && npm run dev # UI em http://localhost:5173
```

Toda rota da API exige sessão. O primeiro usuário nasce de `RECUPERA_USUARIO_INICIAL` e `RECUPERA_SENHA_INICIAL`
(só com a tabela `usuario` vazia; ver README). Carregar dados: **Administração, Carregar base**
(`POST /api/base/carga/{ordem|eventos|aura|cerca}` com `dadosAte` opcional na base por ordem, e `POST /api/base/ficticia`
com `{data}` ou `{todas: true}`), que confere o cabeçalho contra o layout antes de gravar (ver `docs/02-dicionario-campos.md`).
A base fictícia em sequência (31/10 a 21/11) é gerada no build da imagem; a de 30/11 fica em `scripts/base_ficticia/`.
Testes de integração (`*IT`) não rodam no `mvn test` padrão: ver README.
Arquivos `.xlsb` não são lidos pelo backend: converter antes com `scripts/converter_xlsb.py`.
Para desenvolver sem a base real: `python scripts/gerar_amostra.py` gera CSVs sintéticos em `scripts/amostra/`.

## Regras que não se negociam

1. **Dado pessoal não sai do ambiente.** Nome, telefone, e-mail e endereço existem na base (há NDA). Nunca aparecem em log,
   em mensagem de erro, em teste, em commit ou em prompt enviado a um provedor externo. O agente recebe agregados e
   identificadores de ordem, nunca o cadastro.
2. **A POC não escreve em sistema da Vivo.** Nenhuma integração de saída. Ações em lote geram listas (CSV) para a operação
   da Vivo executar. Não há disparo de comunicação, não há alteração de cadastro, não há baixa de ativo.
3. **Todo filtro aplicado está visível.** Filtros vivem na URL (`?safra=...&cluster=...`). Cada tela lê a URL, mostra os
   chips e refaz as consultas. Não existe filtro escondido em estado interno. Abrir detalhe, lista ou agente leva a URL junto.
4. **"Aguardando definição" é um estado de primeira classe.** Indicadores e seções que dependem de campo ainda não recebido
   (ver `docs/06-aguardando-definicao.md`) são renderizados como bloco cinza com o número da pergunta, no lugar onde
   entrariam. Nunca inventar o dado, nunca esconder a seção. A coluna já existe no modelo, vazia.
5. **Números ilustrativos nunca vão para a tela com cara de achado.** Dados sintéticos só com a etiqueta "Base fictícia".
6. **Cada indicador cita seus campos.** A resposta da API traz `campos` (nomes das colunas de origem) e `fonte` (tabela).
   O agente repete isso na resposta. É assim que a Vivo audita o que a POC diz.
7. **Sem traço longo (em-dash) em texto de interface.** Vírgula ou ponto.
8. **Envio é sempre simulado.** O botão se chama "Confirmar envio (simulado)" e só grava `acao_lote` e a tarefa em
   `destino_tarefa` (Destinos (simulado), docs/15 seção 8). A baixa da tarefa não altera a base.
9. **O agente produz rascunho, nunca mensagem final.** A Aura usa templates da Vivo.
10. **Gatilhos e parâmetros são preliminares** até a Vivo validar: a tela mostra o rótulo "preliminar" e o valor do parâmetro.
11. **Texto de interface não fala do contrato.** Sem "não oneroso", sem prazo da POC, sem data final. A base principal se
    chama "Base por ordem", não "BI".

## Convenções

- Linguagem do código: inglês nos identificadores Java e TS; português nos textos de interface, nos nomes de indicador
  e nos comentários de regra de negócio. Nomes de coluna do layout da Vivo ficam como vieram (`QTDE_CONTATO_CLIENTE`).
- Cada indicador é um endpoint `GET /api/f{frente}/indicadores/{codigo}` (ex.: `/api/f1/indicadores/01`), recebe os
  filtros como query params e devolve `{codigo, nome, valor|series|linhas, campos, fonte, filtros, cargaEm}`.
- Agregações pesadas vivem em views materializadas no Postgres, atualizadas no fim de cada importação
  (`AgregacaoService.refresh()`). Consulta ao vivo só sobre tabelas pequenas ou já agregadas.
- Frontend: uma pasta por tela em `src/pages/f{n}/`, componentes compartilhados em `src/components/`.
  Todo componente clicável que filtra chama `setFiltro` de `useFiltros()`. Nunca navega.
- Botão "Abrir" vai para o detalhe do item. Botão "Ver lista" ou "Ver ordens" vai para a tela de abertura (lista).
  Clique em barra, faixa ou gráfico filtra e vira chip.
- Migrações Flyway em `backend/src/main/resources/db/migration`, uma por mudança, nunca editar migração aplicada.
- Testes: JUnit 5 (unidade, sem banco) e Testcontainers (integração, precisa de Docker) no backend; Vitest no frontend.
  O kit foi escrito sem compilar o backend (ambiente sem acesso ao Maven Central): a primeira sessão começa por `mvn test`. Teste de indicador usa fixture sintética com o defeito
  de dado que ele precisa tratar (ver `docs/02-dicionario-campos.md`, seção "Problemas de qualidade").

## Ordem de trabalho

Siga `COMECE-AQUI.md` (fases) e, dentro de cada fase, `docs/07-backlog.md`. A fatia vertical já implementada (indicador F1-01, do CSV à tela, com clique filtrando) é o
padrão a replicar. Antes de criar um indicador novo, leia a especificação dele em `docs/04-indicadores.md` e o exemplo
`backend/.../indicador/f1/F1Ind01OrdensSemContato.java` + `frontend/src/pages/f1/Painel.tsx`.

Quando uma especificação estiver ambígua, não deduza: registre a dúvida em `docs/06-aguardando-definicao.md` na seção
"Dúvidas abertas pelo desenvolvimento" e implemente o que der com o que existe, marcando como preliminar.
