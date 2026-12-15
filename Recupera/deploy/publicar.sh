#!/usr/bin/env bash
# Publica o último commit no servidor: copia só o que o build precisa e sobe os contêineres.
#   DESTINO=root@servidor deploy/publicar.sh
# Primeira vez: ver README, seção "Servidor" (.env com os segredos, vhost do nginx e certificado).
# O .env do servidor nunca é lido, copiado nem sobrescrito por este script.
set -euo pipefail

: "${DESTINO:?informe DESTINO=usuario@servidor}"
PASTA="${PASTA:-/opt/recupera}"
ITENS=(backend/pom.xml backend/src backend/Dockerfile frontend scripts/base_ficticia docker-compose.prod.yml .dockerignore)

cd "$(git rev-parse --show-toplevel)"
if [ -n "$(git status --porcelain -- "${ITENS[@]}")" ]; then
  echo "Há mudanças sem commit nos arquivos que vão para o servidor. Faça o commit antes de publicar." >&2
  exit 1
fi

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
git archive HEAD "${ITENS[@]}" | tar -x -C "$tmp"
git rev-parse --short HEAD > "$tmp/VERSAO"

ssh "$DESTINO" "test -f '$PASTA/.env'" || { echo "Falta $PASTA/.env no servidor. Ver README, seção Servidor." >&2; exit 1; }
rsync -az --delete --exclude .env "$tmp/" "$DESTINO:$PASTA/"
ssh "$DESTINO" "cd '$PASTA' && docker compose -f docker-compose.prod.yml up -d --build --remove-orphans && docker compose -f docker-compose.prod.yml ps"
echo "Publicado: $(cat "$tmp/VERSAO")"
