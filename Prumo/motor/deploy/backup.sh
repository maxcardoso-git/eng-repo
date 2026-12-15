#!/bin/sh
# Backup do banco do Prumo: pg_dump (formato custom, todos os esquemas — biblioteca, ritos,
# auditoria e o estado do LangGraph) para fora do contêiner, com rotação.
#
#   ./backup.sh                 # um backup agora
#   ./backup.sh --testar        # e confere que ele se restaura num banco temporário
#
# Agendado em /etc/cron.d/prumo-backup (ver cron-prumo-backup). Restaurar: README, "Backup".
#
# PRUMO_BACKUP_DIR (padrão /srv/prumo-backups) e PRUMO_BACKUP_DIAS (padrão 14).

set -eu

DIR=${PRUMO_BACKUP_DIR:-/srv/prumo-backups}
DIAS=${PRUMO_BACKUP_DIAS:-14}
AQUI=$(cd "$(dirname "$0")" && pwd)

compose() {
    docker compose --project-directory "$AQUI" -f "$AQUI/docker-compose.yml" "$@"
}

umask 077
mkdir -p "$DIR"
chmod 700 "$DIR"

ARQ="$DIR/prumo-$(date -u +%Y%m%dT%H%M%SZ).dump"

# O dump vai para um arquivo parcial; só vira backup depois de conferido (o índice abre).
compose exec -T banco pg_dump -U prumo -d prumo --format=custom --no-owner \
    < /dev/null > "$ARQ.parcial"
compose exec -T banco pg_restore --list < "$ARQ.parcial" > /dev/null
mv "$ARQ.parcial" "$ARQ"

if [ "${1:-}" = "--testar" ]; then
    # Restaura num banco temporário, conta as tabelas e apaga o banco temporário.
    TESTE="prumo_teste_restauracao"
    compose exec -T banco dropdb -U prumo --if-exists "$TESTE" < /dev/null
    compose exec -T banco createdb -U prumo "$TESTE" < /dev/null
    if compose exec -T banco pg_restore -U prumo -d "$TESTE" --no-owner --exit-on-error \
        < "$ARQ" > /dev/null; then
        TABELAS=$(compose exec -T banco psql -U prumo -d "$TESTE" -Atc \
            "select count(*) from information_schema.tables where table_schema not in ('pg_catalog','information_schema')" \
            < /dev/null)
        echo "restauração testada: $TABELAS tabelas"
        compose exec -T banco dropdb -U prumo "$TESTE" < /dev/null
    else
        compose exec -T banco dropdb -U prumo --if-exists "$TESTE" < /dev/null
        echo "restauração FALHOU" >&2
        exit 1
    fi
fi

find "$DIR" -name 'prumo-*.dump' -mtime +"$DIAS" -delete
find "$DIR" -name 'prumo-*.dump.parcial' -mmin +60 -delete

echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $ARQ $(stat -c %s "$ARQ") bytes; $(find "$DIR" -name 'prumo-*.dump' | wc -l) backups guardados"
