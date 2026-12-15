#!/usr/bin/env sh
# Restore a dump (DESTROYS current data):  ./scripts/restore.sh backups/egs-20260101-020000.dump
set -eu
[ $# -eq 1 ] || { echo "usage: $0 <dump-file>" >&2; exit 2; }
cd "$(dirname "$0")/.."
C="docker compose -f docker-compose.prod.yml --env-file .env.prod"
$C stop backend celery_worker celery_beat
$C exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner' < "$1"
$C start backend celery_worker celery_beat
echo "Restored from $1"
