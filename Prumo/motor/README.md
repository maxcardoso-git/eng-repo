# Motor do Prumo

O método do Prumo como grafos determinísticos: o fluxo é código, a IA só entra dentro dos nós.
Arquitetura, decisões e fases em `motor/ARQUITETURA.md`.

> **Em construção.** Prontos: o domínio (fase 1) — cálculos de custo e risco, limiares,
> roteamento, ritos e vereditos de gate —, a biblioteca (fase 2) — publicação transacional,
> versões imutáveis, linhagem, pendências, as nove verificações de saúde, Postgres e ida e volta
> com o Markdown dos templates do curador —, três ritos como grafo (fase 3): **Pedido fora da
> base**, **Abertura** (→ G0) e **Assunção** (→ GA), ponta a ponta, com IA só dentro dos nós,
> cada trecho citado conferido na fonte e decisão humana no portão —, a API REST (fase 4), com
> Entra ID ou token, auditoria e fonte enviada como arquivo (texto, PDF, DOCX) — e o web app
> (fase 5): pedido em texto livre, proposta conferida, rito, portão e decisão, com o painel do
> projeto. A homologação roda com dados fictícios até a decisão de LGPD.

## Rodar

Requer [uv](https://docs.astral.sh/uv/) e Python 3.12+. Os testes de banco sobem um Postgres
descartável e precisam de `initdb` e `pg_ctl` no `PATH` (macOS: `brew install postgresql@16`); para
usar um banco já existente e vazio, defina `PRUMO_TESTE_POSTGRES=postgresql+psycopg://...`. Sem
nenhum dos dois, os testes de Postgres são pulados e o resto roda.

```
cd motor
uv sync
uv run pytest
uv run ruff check .
```

Para criar o esquema num banco: `prumo_motor.biblioteca.postgres.migrar(engine)` (Alembic).

## Rodar o rito com a IA

A chave da API fica no ambiente do seu terminal, nunca em arquivo do repositório:

```
export ANTHROPIC_API_KEY=...          # a SDK da Anthropic lê daqui
export PRUMO_MODELO=claude-opus-5-5   # opcional; este já é o padrão
```

Com o Gemini no lugar da Anthropic (`ia/gemini.py`; a escolha fica em `ia/provedor.py`):

```
export PRUMO_IA_PROVEDOR=gemini
export GEMINI_API_KEY=...             # a SDK do Google (google-genai) lê daqui
export PRUMO_MODELO=gemini-4-carbon   # opcional; este já é o padrão do Gemini
```

Demonstração com os cenários de exemplo, biblioteca em memória exportada em Markdown no fim:

```
uv run python -m prumo_motor.demo                      # "só mais essa tela" (Pedido fora da base)
uv run python -m prumo_motor.demo --rito abertura      # Agenda Online: contrato assinado, início futuro → G0
uv run python -m prumo_motor.demo --rito assuncao      # Portal de Fornecedores: em produção → GA
uv run python -m prumo_motor.demo --rito assuncao --gravado   # respostas gravadas: sem chave, sem rede
```

Com a IA real, cada chamada ao modelo aparece enquanto roda (`→ levantar_evidencias … ok · 48 s`)
e pode levar de segundos a alguns minutos; resposta recusada pela validação aparece com o motivo,
antes da segunda tentativa. Se a IA não entregar ou a API falhar, o demo mostra o
motivo e pergunta se repete só o passo que falhou: as chamadas anteriores ficam no checkpoint e não
são pagas de novo.

Teste de fumaça contra a API real (fora da suíte padrão; confere o que o código garante, não o
texto da IA):

```
PRUMO_TESTE_IA_REAL=1 uv run pytest tests/ia/test_fumaca_claude.py -s
```

## Rodar a API

```
uv run python -m prumo_motor.api       # http://127.0.0.1:8000 — documentação interativa em /docs
```

Sem `PRUMO_BANCO_URL`, tudo fica em memória e some ao parar; a API imprime um token de
desenvolvimento, com todos os escopos, que vale até o processo parar. Com banco:

```
export PRUMO_BANCO_URL=postgresql+psycopg://usuario@host/prumo   # migra ao subir
uv run python -m prumo_motor.api.tokens criar --nome "Seu Nome" --tipo pessoa \
    --escopos ler,operar --por "Seu Nome"                        # o token aparece uma vez
uv run python -m prumo_motor.api.tokens listar
uv run python -m prumo_motor.api.tokens revogar prumo_AbCdEfGh
```

Depois do primeiro token com `administrar`, os acessos também se cuidam pela tela **Acessos** do
web app: criar (o token aparece uma vez, para copiar), listar e revogar — menos o token da própria
sessão. Criar e revogar ficam na auditoria com o prefixo, nunca com o token.

Para entrar com o Entra ID, defina `PRUMO_ENTRA_TENANT` e `PRUMO_ENTRA_CLIENTE` (id do tenant e do
aplicativo da API). O aplicativo precisa de `accessTokenAcceptedVersion: 2` no manifesto e dos
papéis `Prumo.Operar` (operar ritos) e `Prumo.Auditar` (ler a auditoria); quem só tem token
válido lê. `PRUMO_HOST` e `PRUMO_PORTA` mudam onde a API escuta.

Um rito pela API, do começo à decisão:

```
TOKEN=prumo_...
curl -H "Authorization: Bearer $TOKEN" -F arquivo=@contrato.pdf http://127.0.0.1:8000/fontes
#   → {"id": "...", "legivel": true, ...}; PDF digitalizado volta com "legivel": false e o motivo
curl -H "Authorization: Bearer $TOKEN" -H "content-type: application/json" \
     -d @entrada.json http://127.0.0.1:8000/ritos/entrada      # 202, ou 422 com os problemas
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/ritos/<id>
#   → "estado": executando | aguardando | parado_por_falha | concluido | encerrado
curl -H "Authorization: Bearer $TOKEN" -H "content-type: application/json" \
     -d @decisao.json http://127.0.0.1:8000/ritos/<id>/respostas
```

Em `entrada.json`, uma fonte pode vir pelo arquivo enviado: `{"arquivo_id": "...", "nome": "...",
"precedencia": "Contrato", "origem": "..."}`. Se o arquivo for ilegível, diga também o que ele
sustenta (`"sustenta": "..."`): ele entra como "encontrado, ilegível" e segura o portão. Na
decisão, quem registrou é quem está logado; a ata mostra quem decidiu e quem registrou.

Os caminhos acima são da API sozinha. Servida junto com o web app (o padrão quando existe
`web/dist`), a API fica em `/api`: `http://127.0.0.1:8000/api/ritos/...`.

## Rodar o web app

Requer Node 22+. O web app só fala com a API; em desenvolvimento, o Vite repassa `/api` para a API
em `127.0.0.1:8000`:

```
uv run python -m prumo_motor.api       # num terminal: a API (imprime o token de desenvolvimento)
cd web && npm install && npm run dev   # noutro: http://127.0.0.1:5173 — entre com o token
```

`npm run build` gera `web/dist`, que a própria API passa a servir em `/` (o caminho muda com
`PRUMO_WEB`). `npm run check` confere os tipos e `npm test` roda os testes do web app.

Dados fictícios para homologar (projeto `portal-cliente` no banco, documentos de Abertura e
Assunção para anexar no "Novo pedido" e, para o painel, mais dois projetos fictícios com medições
mensais citando o status de cada período):

```
uv run python -m prumo_motor.api.semente --fontes ./fontes-ficticias
```

## Homologação (Docker Compose)

Em `deploy/`: a imagem (API + web app num processo, sem root) e o Postgres. Sem domínio, o motor
escuta só em `127.0.0.1:8710` do servidor e nada fica exposto à internet; quem usa entra por túnel
SSH.

```
cd motor/deploy
cp env.exemplo .env          # preencha no servidor: senha do banco, chave da IA
chmod 600 .env
docker compose config --quiet   # --quiet: sem ele, o compose imprime o .env resolvido
docker compose up -d --build
docker compose exec motor python -m prumo_motor.api.semente
docker compose exec motor python -m prumo_motor.api.tokens criar --nome "Seu Nome" \
    --tipo pessoa --escopos ler,operar --por "Seu Nome"
```

Na sua máquina:

```
ssh -N -L 8710:127.0.0.1:8710 <usuário>@<servidor>
```

e abra `http://localhost:8710` — o navegador trata `localhost` como contexto seguro, então o login
funciona sem certificado. O token aparece uma vez, no terminal de quem o criou; guarde-o fora do git
e do chat.

Sem domínio mas para quem não tem SSH: `deploy/nginx-prumo-ip.conf` é um site para o nginx que já
roda no servidor — HTTPS na porta 8443 do IP, com certificado autoassinado (o navegador avisa na
primeira visita; confira a impressão digital SHA-256 do certificado), corpo limitado a 25 MB antes
do motor. Os passos estão no cabeçalho do arquivo; com ele, `PRUMO_PROXIES=*` no `.env`.

O `.env` não vai para o git e a chave da IA só existe nele. Com domínio e as portas 80/443 livres,
`docker compose --profile caddy up -d --build` põe o Caddy na frente com HTTPS automático
(`PRUMO_DOMINIO` e `PRUMO_PROXIES=*` no `.env`). Com outro proxy já em 80/443, aponte-o para
`127.0.0.1:8710` e limite o corpo a 25 MB nele.

### Ciclo de controle (G3)

O rito da cadência (`AGENTS.md` §3: `controle` → `custos` → `riscos` → `curador` → `gates`), aberto
no projeto em foco do painel, para quem tem `operar`. Fecha o ciclo do PMI: medir → comparar com a
linha de base → decidir → mudar a base só com decisão.

- **Retrato do período** — ao abrir, o motor tira do registro a medição da data de corte (com a
  fonte), a série do IDC, a linha de base vigente e os pedidos fora da base sem decisão, e grava
  no rito: o G3 cita exatamente os números que usou. Quem abre informa o que só quem acompanha
  sabe: riscos reavaliados (notas de P e I, dono, resposta, materializado), contingência consumida
  com fonte, se o atraso pega o caminho crítico, escopo e qualidade com evidência, revisor
  independente.
- **Avaliação** — faróis por dimensão pelos limiares do G3 (custo e risco 🔴 seguram a
  recomendação, Art. 5), checklist do G3 item a item e a varredura de saúde do acervo. Sem
  medição, o status é "sem medição" — e essa é a informação do período.
- **Parecer** — publicado no catálogo (`GOV`), no mesmo formato a cada ciclo: custo → risco →
  prazo → escopo, com fórmula e fonte de cada número.
- **Decisão** — nominal, de quem tem alçada: prosseguir, com ressalvas, ou segurar cortando
  escopo, replanejando ou aportando verba. Decisão contrária pede o risco aceito; plano pede prazo.
- **Encaminhamentos** — a ata (`GOV`) abre as pendências com dono e prazo: uma por ressalva, o
  corte, a nova versão da linha de base (citando a própria ata como decisão), os riscos
  materializados, a medição ausente.

### Encerramento (G4)

O rito do fim de fase ou de projeto (`AGENTS.md` §3: `gates` → `custos` → `curador`), aberto no
projeto em foco do painel. O retrato final sai do registro (entregas e aceites, custo real × linha
de base, marcos, riscos abertos, reserva); quem abre informa a revisão de benefício — o resultado,
ou **quem mede, quando e com qual métrica** —, as lições (com ação e dono), o dono operacional de
cada risco residual, o estado dos contratos, o destino do acervo. O checklist do G4 é conferido item
a item; sem revisão de benefício (ou, no fim do projeto, com entrega sem aceite) a recomendação é
não encerrar ainda. Relatório final em `ENC`, ata em `GOV`; a medição futura do benefício, as
lições e os riscos residuais viram pendências com dono e prazo, e o painel passa a mostrar a fase
"Encerrado (G4)".

### Avisos e conformidade

Em `/avisos`, para quem tem `ler`: o que pede ação agora em todo o portfólio, tirado do registro —
pendência vencida ou vencendo, decisão parada (mais de 7 dias), status do mês sem medição, IDC
sustentado abaixo do bloqueio (gatilho do G3), marco contratual vencido ou próximo, entrega
verificada sem aceite, riscos altos sem resposta, reserva à frente do avanço —, com gravidade em
ícone e rótulo e o link para onde se resolve. Abaixo, a conformidade com o método por projeto:
linha de base, status do mês, ciclo de controle na cadência, pendências em dia, varredura,
riscos reavaliados, marcos — e o percentual do portfólio em cada um. `GET /avisos` é o que o
conector de Teams ou Slack (F7) vai ler.

### Busca de projetos

Em `/busca`, para quem tem `ler`. Localiza projeto por qualquer combinação de:

- **texto** — nome, ID (`CTL-001`), título, texto e motivador dos documentos, pendências, o texto
  dos pedidos e o nome das pessoas. Sem acento e sem caixa; cada termo precisa aparecer em algum
  lugar do projeto, e frase entre aspas vale inteira. Cada achado diz onde: uma linha por
  documento, com o trecho e o termo marcado, e o link para o artefato;
- **pessoa** e **papel** — gerente, solicitante, quem decidiu ou aprovou, curador, autor de
  artefato, dono de pendência e os papéis registrados (patrocinador, CCB, PMO, aceitante, parte
  interessada);
- **farol** e **fase** — os mesmos do painel (decisão pendente, G0, GA, sem portão);
- **pendências** (abertas, vencidas, nenhuma), **tema de documento** (`CTL`, `GOV`…),
  **motivador**, **período** (com atividade ou criado) e **orçamento** (faixa de ONT).

Sem argumento, lista todos os projetos pela atividade mais recente. A busca fica no endereço
(`/busca?q=...&farol=vermelho`): o link leva o recorte. `/` leva ao campo de qualquer ponto da tela.

### Painel de indicadores

Em `/painel`, para quem tem `ler`. Valor agregado no padrão PMI, com os termos do glossário: VP, VA,
CR e ONT entram; IDC, IDP, ENT, EPT, VNT e IDPT o motor calcula — ninguém digita um índice.

- **Medição** — quem tem `operar` registra, por projeto e data de corte, os valores acumulados
  copiados do status do período. A fonte é obrigatória e precisa ser um artefato de controle e
  status (`CTL`) do catálogo do projeto; a fórmula do ENT (uma das quatro do método) vem com o
  porquê. Registrar de novo na mesma data retifica: a anterior continua no banco.
- **Linha de base** — o ONT tem fonte e só muda por decisão. A versão 1 sai do documento de
  custos (`CUS`) aprovado; mudar a base é registrar a versão seguinte, com a versão nova do
  documento de custos e a ata da decisão (`GOV`) que a aprovou. Com base registrada, a medição
  usa o ONT da versão vigente na data de corte; ONT diferente volta com o problema — ou o status
  está errado, ou houve mudança sem decisão, e isso é achado (`prumo-controle`, Frente 2).
- **Prazo por marcos e Earned Schedule** — o IDP converge a 1,0 no fim mesmo em atraso; por isso o
  painel mostra, com linha de base, o IDP(t) = ES / AT (ES: o instante em que o VP planejado valia
  o VA de hoje), e os marcos do cronograma: o marco entra pela linha de base de cronograma (`PLA`)
  aprovada, cada status registra a posição (previsto ou realizado) e mudar a data-base pede a ata.
  O gráfico de marcos mostra data-base × onde cada um está, o deslize em dias e a linha de hoje;
  marco contratual fora do prazo é vermelho (multa e pleito).
- **Entregas e aceite** — o VA reconhecido sai da regra de medição declarada no plano (0/100,
  50/50, percentual físico verificável), entrega a entrega: planejada (valor e regra, do plano
  aprovado), iniciada, físico, verificada (8.3) e aceita (5.5, com o termo e o nome de quem
  aceitou). Aceite sem verificação não passa. Quando as entregas cobrem o ONT inteiro (regra dos
  100%), o VA da medição é o que elas reconhecem — VA otimista volta com o problema — e o G3 lê o
  escopo por elas.
- **Riscos e reserva** — o registro de riscos como dado: cada reavaliação (notas de P e I, dono,
  resposta, situação) com a fonte, a última vale; resposta implementada tem dono; materializado
  vira questão (pendência aberta na hora). Cada uso de reserva é um movimento: contingência de um
  risco identificado, ou de gerenciamento com a decisão do patrocinador. O painel mostra a matriz
  P×I dos abertos com a zona alta, os altos sem resposta e a reserva consumida contra o avanço do
  VA; o G3 lê o registro e a reserva quando ninguém os informa no ciclo.
- **Assistente** — pergunta em linguagem natural sobre o portfólio e os projetos; a resposta sai
  em streaming, com texto, gráficos e links. O modelo consulta ferramentas só de leitura (painel,
  projeto, medições, riscos, avisos, busca, documento) e escolhe o gráfico, que é montado com os
  dados registrados — curva S, índices, VNT do portfólio, custo × prazo, marcos, matriz P×I,
  reserva. Todo valor em R$, % ou milhar da resposta é conferido contra o que as ferramentas
  trouxeram; o que não confere aparece `[A VALIDAR]`. A conversa fica só na aba; a pergunta vai
  para a auditoria (quem e quando, sem o texto). Usa a mesma chave e o mesmo `PRUMO_MODELO` dos
  ritos, com pensamento adaptativo, esforço médio e cache do contexto estável.
- **Importar o registro de riscos** — a partir de um documento `RIS` do catálogo: tabela no
  formato do registro é lida direto, sem IA; texto corrido, pela IA, com o trecho conferido.
  Probabilidade em % e impacto em R$ viram nota pelas faixas do método (impacto pela fração do `T`
  do projeto), e cada conversão aparece escrita. O resultado é um rascunho para revisar — notas,
  dono, estratégia, código definitivo dos IDs provisórios —, e importar grava tudo ou nada.
- **Calibração do G1** — os limiares do método são defaults; o que o G1 (ou a GA, em projeto
  assumido) calibra com o patrocinador é registrado por versão, com a fonte (a ata, ou o plano de
  custos ou de riscos aprovado) e a cadência de controle. Daí em diante, faróis, maturidade do IDC,
  riscos altos, G3, G4 e avisos usam os limiares do projeto — e todo veredito declara se são
  calibrados ou defaults.
- **Papéis e alçada** — patrocinador, CCB, gerente do projeto, PMO / revisor independente,
  aceitante do cliente e partes interessadas, registrados por projeto com a fonte aprovada (termo de
  abertura, plano ou ata) que nomeia a pessoa — ou que ela aprovou. Atribuir e retirar são
  registros novos. Com papéis registrados, a decisão de cada rito só é aceita de quem tem a alçada
  (G0/GA e G4: patrocinador; pedido fora da base: CCB ou patrocinador; G3: patrocinador ou CCB), e
  o aceite de entrega, do aceitante ou do patrocinador; sem papéis, a decisão passa e a ata diz
  `[SEM ALÇADA FORMALIZADA]`. O revisor independente não pode ser o GP.
- **Quórum do CCB** — cada projeto registra quantos membros do CCB a ata da reunião precisa nomear,
  com a fonte; sem registro, vale 1 e a ata diz que não está formalizado. Com quórum 2 ou mais, a
  decisão do CCB (pedido fora da base e G3) cita a ata da reunião, e o motor confere os nomes. Quem
  pediu a mudança (o solicitante; no G3, o GP) não a aprova sozinho.
- **Farol** — custo pelo IDC e prazo pelo IDP contra os limiares do método (atenção 0,95,
  bloqueio 0,90); IDC com VA abaixo de 15% do ONT é só indicativo. Governança pelas pendências
  abertas e vencidas. Cor sempre com ícone e rótulo.
- **Portfólio** — VNT somado, IDC e IDP do portfólio (ΣVA/ΣCR e ΣVA/ΣVP), projetos por farol,
  pendências; o quadrante custo × prazo e a VNT por projeto.
- **Projeto em foco** — curva S (VP, VA, CR contra o ONT), IDC e IDP no tempo com os limiares, ENT
  contra o ONT e a tabela das medições com a fonte de cada uma. Alerta quando o IDC fica abaixo do
  bloqueio pelo número de períodos que o método chama de sustentado.
- **Filtros** — período (3, 6, 12 meses ou datas), projetos, gerente, solicitante, farol e fase
  (decisão pendente, G0, GA, sem portão), numa linha só e guardados no endereço: o link leva o
  recorte junto.

Todo gráfico tem a tabela equivalente ("Ver tabela") e responde ao teclado.

### Admin do método

Em `/admin`, para quem tem o escopo `administrar` (token com `--escopos administrar`, ou o papel
`Prumo.Administrar` no Entra). Não inclui operar nem auditar.

- **Grafos dos ritos** — o grafo de cada rito tirado do próprio LangGraph (React Flow), com cada
  passo classificado pelo código do nó: IA (e o agente que ela "vira"), espera por alguém, ou regra
  em código. "Acompanhar um rito real" acende o caminho percorrido, o passo em que ele está e,
  por passo, duração, tentativas e recusas de IA.
- **Protocolo do agente** — o `SKILL.md` que o passo lê, a Constituição e `comum/` (onde estão os
  limiares padrão), para ler e propor mudança.
- **Propostas** — toda edição é proposta: texto novo, motivo de verdade ("atualização" não vale) e
  o arquivo que a pessoa leu (SHA-256). Quem aprova não é quem propôs; recusa pede motivo; proposta
  sobre arquivo que mudou depois não se aprova. O banco não deixa reescrever nem pular etapa.
- **Publicação** — aprovada, vira o ramo `metodo/proposta-NNNN` no repositório central
  (`PRUMO_GIT_REMOTO`, `PRUMO_GIT_CHAVE`); sem isso, baixa-se o patch. O ramo não entra sozinho no
  `motor`: quem mantém o repositório junta depois de sincronizar o Cursor, verificar a
  independência e rodar os testes.

O fluxo dos ritos (passos e ligações) não se edita pelo admin: é código, conferido com o método
pelos testes de conformidade.

### Backup

`deploy/backup.sh` faz o `pg_dump` do banco inteiro (biblioteca, ritos, auditoria e o estado do
LangGraph) para `/srv/prumo-backups`, fora do contêiner, e guarda 14 dias. O `cron` roda todo dia às
06:15 UTC (`deploy/cron-prumo-backup` vai para `/etc/cron.d/prumo-backup`); o resultado de cada
noite fica em `/var/log/prumo-backup.log`. `./backup.sh --testar` faz um backup e o restaura num
banco temporário, que apaga em seguida.

Restaurar (apaga o estado atual do banco; pare o motor antes):

```
cd /srv/prumo/motor/deploy
docker compose stop motor
docker compose exec -T banco pg_restore -U prumo -d prumo --clean --if-exists --no-owner \
    < /srv/prumo-backups/prumo-AAAAMMDDTHHMMSSZ.dump
docker compose start motor
```

Os backups ficam no mesmo servidor: protegem contra erro e contêiner perdido, não contra perder a
VPS. Para isso, copie-os para fora de tempos em tempos.

## Como os testes protegem o método

| Arquivo | Garante |
|---|---|
| `tests/test_exemplos_preenchidos.py` | O motor reproduz os números de `comum/exemplos-preenchidos.md`: reserva P80, veredito do G3, a "tela de exportação" |
| `tests/test_conformidade_markdown.py` | Ritos, limiares, escalas e os checklists do G0 e do GA no código são os mesmos do texto em `AGENTS.md`, no glossário e nas referências |
| `tests/test_regras.py` | Roteamento, Abertura × Assunção por evidência, e as travas dos Arts. 1, 6 e 9 |
| `tests/biblioteca/test_publicacao.py` | Cada "o que bloqueia" do curador e da biblioteca: ID, nome datado, motivador, documentos-base, derivados, Art. 3, fontes, pendências — em memória **e** no Postgres |
| `tests/biblioteca/test_saude.py` | As nove verificações acusam o que devem, e só isso |
| `tests/biblioteca/test_markdown.py` | Cabeçalho, prefixos, taxonomia, verificações, eventos e seções iguais ao texto do método; ida e volta sem perda; importação aponta órfão, link quebrado e solto; biblioteca escrita pelo plugin a partir dos templates entra sem quebrar e sem inventar |
| `tests/biblioteca/test_postgres.py` | Ninguém reescreve o passado nem pelo `psql`; publicações simultâneas não repetem ID; migrações chegam no esquema descrito |
| `tests/grafos/test_rito_pedido.py` | O rito Pedido fora da base reproduz o exemplo "só mais essa tela" (MUDANÇA, 🔴, segurar, R$ 56.400, alternativas A–D, D com B de continuidade) em memória **e** no Postgres; sem estimativa, entrega a moldura 🔴 e espera; solução embutida passa pela resolução; trecho inventado da EAP é descartado; decisão é nominal, nunca do escritório, e a contrária exige o risco aceito; falha de IA para o rito sem publicar e ele retoma do nó que falhou |
| `tests/grafos/test_rito_entrada.py` | Abertura e Assunção escolhidas por evidência, não por declaração: início futuro sem fato vai direto ao G0; entrega em produção e aditivo vão ao GA; sem fato, o rito pergunta com hipótese e fonte nova reabre a evidência; Abertura contra fato de execução é recusada. Trecho que não está na fonte e teto cujo número não confere com o trecho não contam. Fonte declarada e não localizada segura o GA; sem mandato vigente, o GA vai no máximo a "com ressalvas"; a declaração de corte sai no corpo da linha de base de partida. Fonte citada pelo ref do catálogo vale como o nome, sem segunda chamada. A leitura do pedido é feita contra as fontes; o que uma fonte declarada cobre não abre pendência em dobro. Fonte encontrada e ilegível tem `FON`, pendência e segura o portão sem ir para a IA. O patrocinador decide e, no GA, fixa o marco — nunca no passado; a ata separa quem decidiu de quem registrou; publicação que cai no meio retoma sem duplicar — em memória **e** no Postgres |
| `tests/api/test_api_admin.py` | O admin pede `administrar`; o grafo é o do LangGraph e cada passo se classifica pelo próprio código; o caminho de um rito vem dos checkpoints; só se lê o que é método; proposta pede motivo e texto novo, quem propõe não aprova, desatualizada não se aprova, aprovada vira ramo num repositório git sem tocar no `motor`, e o banco não deixa reescrever |
| `tests/grafos/test_nome_de_pessoa.py` | Quem decide, quem estima, o GP e o dono de pendência são nomes: pronome ("eu"), coletivo vago ("o time") e marca de teste voltam com o pedido do nome, nos dois ritos; área ou instância nomeada ("CCB do projeto") passa |
| `tests/test_portoes.py` | Checklist do G0 e do GA: item que bloqueia segura, item sem evidência não entra, sem revisor independente nunca é "prosseguir" limpo, custo ou risco 🔴 segura (Art. 5) |
| `tests/grafos/test_evidencia.py` | Datas e valores em pt-BR lidos do trecho citado (01/02/2027, "15 de março de 2026", R$ 1.200.000,00, "R$ 2,7 milhões"); no texto livre da IA, valor e data que não vieram do que ela leu são apontados |
| `tests/ia/test_camada_ia.py` | A chamada ao Claude (forma, cache, recusa, truncamento), a segunda chance de validação, o registro da chamada (com o motivo de cada tentativa recusada e o uso somado de todas), o contexto de cada agente lido do Markdown e a conferência de trecho |
| `tests/test_arquivos.py` | Texto, PDF digital e DOCX saem com o texto; PDF digitalizado, protegido por senha, imagem, Office antigo, planilha e binário voltam com o motivo; página sem texto fica marcada; o tipo vem dos bytes |
| `tests/api/test_api_acessos.py` | Criar mostra o token uma vez (sem cache) e ele vale com os escopos dados; quem cria é quem está logado; token de pessoa leva nome de pessoa; acesso incoerente volta com o problema; revogar tira o acesso e não se repete; ninguém revoga o próprio token; pede `administrar`; a auditoria guarda o prefixo, nunca o token |
| `tests/api/test_api_autenticacao.py` | Token da API e Entra ID (público, emissor, expiração, tenant, assinatura); escopos por papel; token guardado só como hash e revogável; 401 e 403 ficam na auditoria |
| `tests/api/test_api_ritos.py` | Critério da F4: rito iniciado, pausado no portão e decidido pela API, com "registrada por" na ata e as operações na auditoria (SHA-256 exato do corpo); 422 com os problemas, 409 fora de hora ou durante a execução, falha da IA e repetição do passo; fonte por arquivo legível entra e ilegível segura o portão |
| `tests/api/test_api_postgres.py` | O rito parado no portão sobrevive ao reinício da API; auditoria, ritos e arquivos não se reescrevem nem pelo banco; token só se revoga |
| `tests/api/test_api_triagem.py` | A triagem propõe e não começa nada; trecho que não confere volta à IA e o que não está escrito fica vazio; rito que o motor não roda é nomeado; triagem que não sai (validação, sem chave, IA fora do ar) aponta o formulário sem triagem; ilegível entra no rascunho pedindo o que sustenta; formulário e linha do tempo da pergunta aberta |
| `tests/api/test_api_servidor.py` | O web app em `/` com CSP e cabeçalhos de segurança, a API em `/api`, rota do app volta o `index.html` e caminho fora do build não escapa |
| `tests/api/test_api_painel.py` | Os indicadores saem das fórmulas do glossário (IDC, IDP, as quatro do ENT, EPT, VNT, IDPT) e o que não se define fica vazio, não zero; medição sem fonte `CTL` do catálogo, com data futura, VA ou VP acima do ONT, ou fórmula sem o porquê volta com o problema; registrar pede `operar`; retificar mantém a anterior; farol com IDC indicativo; gerente, solicitante e decisão pendente lidos dos ritos; o banco não deixa reescrever medição |
| `tests/api/test_api_busca.py` | Texto sem acento e sem caixa, frase entre aspas inteira e todo termo obrigatório; o trecho volta em partes marcadas, uma linha por documento, cortado em palavra; o texto do documento e o nome das pessoas contam; pessoa por papel (o GP do painel conta como gerente); fase e farol iguais aos do painel; tema, motivador, pendências, período e faixa de ONT; critério incoerente volta com o problema; pede `ler` |
| `tests/api/test_api_linha_de_base.py` | A versão 1 só sai de documento de custos aprovado do catálogo; mudar a base pede a ata da decisão, a versão nova do documento e vale daqui para a frente; o ONT da medição vem da base vigente e o divergente volta com o problema; o painel aponta medição antiga que não confere; versão repetida não entra; registrar pede `operar`; o banco não deixa reescrever |
| `tests/api/test_api_controle.py` | O veredito de G3 do exemplo preenchido sai do que foi registrado (IDC 0,861 sustentado com VA de 34%, R-07 e R-18 altos sem resposta, reserva 26 p.p. à frente do avanço: custo e risco 🔴, segurar); o parecer sai no formato fixo; replanejar abre a pendência da linha de base v2 e a ata do G3 é aceita como a decisão dela; decisão contrária pede o risco aceito e plano pede prazo; sem medição e sem riscos, o período é essa a informação e as ressalvas viram pendências; pedido fora da base sem decisão entra como mudança em aberto; entrada incoerente volta com o problema |
| `tests/api/test_api_marcos.py` | O marco entra pela linha de base de cronograma aprovada; cada status traz a posição; deslize de marco contratual é vermelho, vencido sem conclusão é vermelho; mudar a data-base pede a ata; posição não volta no tempo; o painel traz marcos e o IDP(t); no trecho final, o G3 lê o IDP(t) e os marcos como estavam na data de corte; o banco não deixa reescrever |
| `tests/dominio/test_earned_schedule.py` | ES interpolado na curva de VP planejado, IDP(t) = ES / AT, VA além do VP conhecido não se extrapola, sem tempo ou sem curva não há índice |
| `tests/api/test_api_entregas.py` | A regra de medição reconhece o VA (0/100 só aceita, 50/50 metade ao iniciar); com o ONT coberto, o VA da medição vem das entregas e o otimista volta com o problema; com cobertura parcial, o VA é o do status; aceite sem verificação não passa e é nominal; replanejar pede a ata; o G3 lê o escopo pelas entregas; o banco não deixa reescrever |
| `tests/api/test_api_riscos.py` | Registro de riscos como dado (matriz, altos sem resposta, a última reavaliação vale); resposta sem dono e reavaliação que volta no tempo não entram; materializado vira questão; contingência pede o risco, gerenciamento pede a decisão; reserva contra o avanço; o G3 lê o registro e a reserva, e contingência esgotada bloqueia; o banco não deixa reescrever |
| `tests/api/test_api_encerramento.py` | Sem revisão de benefício não encerra e o que falta vira pendência; com tudo, recomenda encerrar, publica o relatório final (`ENC`) e a medição do benefício fica com quem mede, na data; entrega sem aceite segura o projeto, não a fase; contrária pede o risco aceito; entrada incoerente volta com o problema; ciclo de controle não conta como pedido fora da base |
| `tests/api/test_api_avisos.py` | Status atrasado e gatilho do G3; marco contratual vencido, riscos altos sem resposta e reserva à frente do avanço, críticos primeiro; conformidade do portfólio e o ciclo G3 contando na cadência; pede `ler` |
| `tests/api/test_api_calibracao.py` | Sem calibração, defaults declarados; calibrado muda o farol e declara a fonte; calibração incoerente (bloqueio acima da atenção, limiar desconhecido, fora da faixa, fonte que não é ata nem plano, não aprovada) volta com o problema; o G3 usa os limiares do projeto na data de corte; o aviso de status segue a cadência calibrada; o banco não deixa reescrever |
| `tests/api/test_api_papeis.py` | Quórum do CCB: pede membros registrados e fonte aprovada; sem quórum, vale 1 e a ata diz; com quórum 2, sem ata, ata com um membro, decisor fora da ata ou ata não aprovada voltam com o problema, e a ata da reunião com os dois passa; o patrocinador decide sem o quórum; quem pediu não aprova sozinho (com e sem papéis) e aprova com outro membro na ata. O papel sai do documento aprovado que nomeia a pessoa (ou que ela aprovou); fonte fora do catálogo, de outro tema, não aprovada, data no futuro, nome que não nomeia pessoa, papel repetido e retirada do que não existe voltam com o problema; retirar é registro novo; sem papéis, a decisão passa e a ata diz `[SEM ALÇADA FORMALIZADA]`; com papéis, quem não tem a alçada é recusado e a ata diz de onde veio a alçada; o revisor independente não é o GP; o aceite é do aceitante ou do patrocinador; conformidade e busca leem os papéis; a semente registra os papéis da migração; o banco não deixa reescrever |
| `tests/api/test_api_importar_riscos.py` | Faixas de P (§5.1) e de I pela fração de T (§5.2); P como escrita (nota, %, decimal); o registro do exemplo convertido pelo T da linha de base, sem gravar; I em R$ sem linha de base fica em branco; template do método (maior impacto, linha de modelo ignorada, dono que não nomeia pessoa); RIS do rito de pedido com ID provisório; documento em prosa lido pela IA com trecho conferido, trecho inventado recusado, sem IA configurada 503; confirmar grava, e um problema impede tudo; materializado abre a questão; pede `operar` |
| `tests/api/test_api_assistente.py` | Consulta, gráfico e texto chegam em ordem pelo SSE, com as fontes; valor que não veio das ferramentas fica `[A VALIDAR]`, e o que a pessoa escreveu pode voltar; o modelo recebe resultado e erro das ferramentas (projeto desconhecido, gráfico sem projeto); contexto com data, quem pergunta e o projeto da tela, fora do cache; histórico como conversa; limite de voltas; pergunta inválida 422; pede `ler`; sem chave da IA, o erro vem no fluxo; ferramentas estáveis para o cache; o adaptador Claude pede streaming com pensamento adaptativo, esforço médio e cache |
| `tests/api/test_api_semente.py` | A semente cria o projeto fictício uma vez, em memória e no Postgres, e os documentos fictícios se deixam ler como na web; as medições fictícias citam o status de cada período e não se repetem |
| `web/src/teste/*.test.ts(x)` | Eixo em reais sem rótulo repetido nem arredondado. Linha de base: a versão vigente numa data. Busca: o endereço vira a consulta da API (listas repetidas, papel só com pessoa, orçamento em pt-BR). Painel: moeda e índice em pt-BR, escala dos eixos, período, farol do recorte, todos os filtros e o portfólio consolidado como o PMI soma (ΣVA/ΣCR, não a média dos IDC). Admin: diff de linhas e recorte, patch do servidor, disposição do grafo e o caminho aceso de um rito; número em pt-BR (milhar com ponto, vazio não é zero), corpo da resposta, da entrada e do pedido montados como a API espera, Markdown sem HTML cru e sem as marcas internas do motor, o carimbo da decisão e os estados do fio do rito |
| `tests/test_demo.py` | O demo roda os três ritos de ponta a ponta com IA gravada, mostra cada chamada, mostra a resposta recusada pela validação com o motivo, repete só o passo em que a IA falhou e, sem chave, sai com código 2 |

Mudou uma tabela normativa no Markdown? Rode os testes: se o motor divergiu, eles falham.
