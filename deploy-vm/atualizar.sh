#!/usr/bin/env bash
# Atualiza UMA aplicação na VM sem tocar na outra: traz o último commit da branch prod e
# reconstrói só os contêineres da aplicação escolhida.
#   deploy-vm/atualizar.sh prumo
#   deploy-vm/atualizar.sh recupera
#   deploy-vm/atualizar.sh recupera --sem-pull    # reconstrói com o código que já está na VM
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"

case "${1:-}" in
  prumo)    DIR="$RAIZ/Prumo/motor/deploy"; ARQUIVOS=(-f docker-compose.yml -f docker-compose.vm.yml) ;;
  recupera) DIR="$RAIZ/Recupera";           ARQUIVOS=(-f docker-compose.prod.yml -f docker-compose.vm.yml) ;;
  *) echo "uso: $0 prumo|recupera [--sem-pull]" >&2; exit 2 ;;
esac
test -f "$DIR/.env" || { echo "Falta $DIR/.env (ver deploy-vm/README.md)." >&2; exit 1; }

if [ "${2:-}" != "--sem-pull" ]; then
  ramo="$(git -C "$RAIZ" branch --show-current)"
  [ "$ramo" = prod ] || { echo "A VM deve estar na branch prod (está em '$ramo')." >&2; exit 1; }
  git -C "$RAIZ" pull --ff-only origin prod
fi
echo "Versão: $(git -C "$RAIZ" log -1 --format='%h %s')"

cd "$DIR"
docker compose "${ARQUIVOS[@]}" up -d --build --remove-orphans
docker compose "${ARQUIVOS[@]}" ps
