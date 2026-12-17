# VM das POCs Vivo (branch `prod`)

Prumo e Recupera+ na mesma VM (`34.42.114.146`, Debian 13), atrás de **um nginx só**, que termina o
HTTPS e encaminha cada subdiretório para a sua aplicação.

| Endereço | Aplicação | Porta local | Compose |
|---|---|---|---|
| `https://pocs-vivo.br.engineering/Prumo/` | Prumo (API + web app, Postgres 17) | `127.0.0.1:8710` | `Prumo/motor/deploy/` |
| `https://pocs-vivo.br.engineering/Recupera/` | Recupera+ (interface, API Spring, Postgres 16) | `127.0.0.1:3500` | `Recupera/` |

Enquanto o DNS não sai, o mesmo vale pelo IP: `https://34.42.114.146/Prumo/` e `/Recupera/`
(certificado autoassinado: o navegador avisa na primeira visita).

```
internet ─ 443 ─▶ nginx da VM ─┬─ /Prumo/    ─▶ 127.0.0.1:8710 ─▶ motor ─▶ banco
           (80 → 443)          └─ /Recupera/ ─▶ 127.0.0.1:3500 ─▶ web (nginx) ─▶ api ─▶ db
```

Nenhuma aplicação publica porta fora do `127.0.0.1`: bancos e APIs ficam só na rede interna do
compose de cada uma. **Não usar** o perfil `caddy` do Prumo nem o `Recupera/docker-compose.yml`
(o de desenvolvimento, que abre Postgres e Ollama para fora).

## Branches

- `main`: onde o desenvolvedor sobe as atualizações.
- `prod`: a branch que fica na VM. Recebe a `main` por merge.

Em 17/12/2026 a `main` recebeu tudo o que a `prod` tinha: as duas apontaram para o mesmo commit.
Desde então o dev trabalha sobre estes ajustes, feitos para rodar aqui:

- frontends aceitam um subdiretório no build (`BASE_PATH`, padrão `/`, sem efeito em dev):
  `Recupera/frontend` e `Prumo/motor/web` (roteador, chamadas à API, logo, retorno do Entra ID) e os
  dois Dockerfiles;
- `Recupera/docker-compose.vm.yml` e `Prumo/motor/deploy/docker-compose.vm.yml`: passam o
  `BASE_PATH` de cada um e ligam o Gemini (`PRUMO_IA_PROVEDOR=gemini`, `RECUPERA_AGENTE_PROVEDOR=gemini`);
- Prumo com IA pelo Gemini: `Prumo/motor/src/prumo_motor/ia/gemini.py` e `ia/provedor.py`
  (escolha do provedor; sem a variável, continua a Anthropic) e a dependência `google-genai`;
- agente do Recupera+ com o Gemini no lugar do Ollama: `Recupera/backend/.../agente/` (`ProvedorModelo`,
  `GeminiModelo`, `OllamaModelo`); sem a variável, continua o modo por regra, e `ollama` segue valendo;
- esta pasta.

Trazer as novidades da `main` para a `prod` (numa máquina com acesso de escrita ao repositório):

```bash
git checkout prod && git pull
git merge origin/main          # conflito só se o dev mexeu nas mesmas linhas
git push origin prod
```

Um ajuste novo de VM pode ir primeiro para a `prod` e depois para a `main` (fast-forward, se o dev
não tiver subido nada no meio; senão, merge da `prod` na `main`).

## Atualizar uma aplicação

Na VM, em `/home/tiago/eng-repo`. Cada aplicação é um compose independente: atualizar uma não
reinicia a outra.

```bash
deploy-vm/atualizar.sh recupera     # git pull da prod + build e subida só do Recupera+
deploy-vm/atualizar.sh prumo        # idem, só o Prumo
```

Ou o compose direto, na pasta da aplicação (o `.env` de cada uma define `COMPOSE_FILE` com os dois
arquivos, então basta `docker compose`):

```bash
cd ~/eng-repo/Recupera            && docker compose up -d --build
cd ~/eng-repo/Prumo/motor/deploy  && docker compose up -d --build
docker compose ps                 # estado
docker compose logs -f api        # logs (Recupera: db, api, web; Prumo: banco, motor)
```

## Segredos

Cada aplicação tem o seu `.env` (fora do git, `chmod 600`), criado na VM:

- `Recupera/.env`: `RECUPERA_DB_SENHA`, usuário inicial (`RECUPERA_USUARIO_INICIAL`,
  `RECUPERA_SENHA_INICIAL`, que só valem na primeira subida, com a tabela `usuario` vazia),
  `RECUPERA_PORTA_WEB=3500`, `GEMINI_API_KEY` (a mesma do Prumo) e `COMPOSE_FILE`. Trocar a senha do `admin` depois da primeira
  subida não basta no `.env`: apagar o usuário (`delete from usuario where login='admin'`) e
  recriar a API (`docker compose up -d --force-recreate api`); senha com 12 caracteres ou mais.
- `Prumo/motor/deploy/.env`: `PRUMO_BANCO_SENHA`, `GEMINI_API_KEY` (chave do Google AI Studio;
  sem ela a API sobe, mas os passos de IA e o assistente param), `PRUMO_PORTA_LOCAL=8710`,
  `PRUMO_PROXIES=*` e `COMPOSE_FILE`. Modelo: `gemini-4-carbon`; para outro, `PRUMO_MODELO`.
  Depois de mudar o `.env`: `docker compose up -d` na pasta (sem `--build`).
- Recupera+: o agente usa o Gemini (`gemini-3.8-flash`, raciocínio `low`; para outro,
  `RECUPERA_GEMINI_MODELO`). O modelo só reescreve o texto que as consultas já montaram (agregados,
  datas, números de ordem), nunca o cadastro. Sem chave, ou se o Gemini falhar ou passar de 90 s,
  a resposta sai por regra e a tela continua funcionando.

Para o Prumo, quem entra precisa de token. Criar outro:

```bash
cd ~/eng-repo/Prumo/motor/deploy
docker compose exec motor python -m prumo_motor.api.tokens criar --nome "Nome" \
    --tipo pessoa --escopos ler,operar --por "Quem criou"
```

Depois do primeiro token com `administrar`, os acessos também se cuidam pela tela **Acessos**.

## nginx

A configuração vive aqui (`nginx/`) e é instalada na VM por script, que só recarrega se o
`nginx -t` passar:

```bash
sudo deploy-vm/nginx/instalar.sh
```

- `nginx/pocs-vivo.conf`: os servidores (80 → 443; 443 pelo domínio; 443 pelo IP).
- `nginx/pocs-vivo-apps.conf`: as rotas `/Prumo/` e `/Recupera/` (limite de upload, prazos,
  cabeçalhos de proxy, cookies do Recupera+ restritos a `/Recupera/`).
- `/etc/nginx/snippets/pocs-vivo-cert-dominio.conf`: só na VM, aponta o certificado do domínio.

## Certificado

Hoje: autoassinado para o IP e o domínio (`/etc/nginx/ssl/pocs-vivo.crt`, um ano).

O nginx já atende o domínio (bloco `server_name pocs-vivo.br.engineering`), a porta **80** já está
liberada (tag `allow-http-https`) e o certbot já está instalado. Falta só o DNS: um registro **A**
`pocs-vivo.br.engineering → 34.42.114.146` na zona `br.engineering` (Route53), sem proxy na frente.
Com ele no ar:

```bash
sudo deploy-vm/certificado-letsencrypt.sh [email]
```

O script confere o DNS, emite o certificado, troca o do domínio e recarrega o nginx. A renovação
é automática (timer do certbot, com reload do nginx). O acesso pelo IP continua autoassinado.

## Preparação da VM (já feita)

```bash
sudo deploy-vm/preparar-vm.sh     # Docker + compose, rotação de log, nginx, certbot, swap 4 GB, certificado
sudo deploy-vm/nginx/instalar.sh
# criar os dois .env (seção Segredos) e subir as duas aplicações (seção Atualizar)
```

## Firewall

A entrada é controlada pelo firewall do GCP (VPC). Na VM: sem `ufw`, e as aplicações só escutam em
`127.0.0.1`; de fora, só o SSH (22) e o nginx (80/443). Não use `ufw` para fechar porta de contêiner:
o Docker escreve as próprias regras e passa por cima dele.
