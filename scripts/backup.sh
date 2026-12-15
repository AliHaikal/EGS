#!/usr/bin/env sh
# Nightly database backup:  ./scripts/backup.sh   (cron: 0 2 * * * cd /opt/egs && ./scripts/backup.sh)
# Keeps the last 14 dumps in ./backups. Uses pg_dump custom format (compressed, restorable with pg_restore).
set -eu
cd "$(dirname "$0")/.."
mkdir -p backups
STAMP=$(date +%Y%m%d-%H%M%S)
docker compose -f docker-compose.prod.yml --env-file .env.prod exec -T db \
  sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "backups/egs-$STAMP.dump"
[ -s "backups/egs-$STAMP.dump" ] || { echo "backup is empty - failed" >&2; rm -f "backups/egs-$STAMP.dump"; exit 1; }
ls -1t backups/egs-*.dump | tail -n +15 | xargs -r rm --
echo "OK backups/egs-$STAMP.dump"
