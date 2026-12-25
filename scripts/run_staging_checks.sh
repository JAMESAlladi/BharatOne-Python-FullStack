#!/usr/bin/env bash

set -euo pipefail
umask 077

cd "$(dirname "$0")/.."

compose=(
    docker compose
    --env-file .env.staging
    -f compose.staging.yaml
)

"${compose[@]}" config --quiet

"${compose[@]}" exec -T backend \
    python manage.py check --deploy --fail-level ERROR

python3 scripts/smoke_staging.py

python3 scripts/monitor_staging.py

"${compose[@]}" exec -T backend \
    python manage.py shell -c '
from config.celery import system_health_task

result = system_health_task.apply_async(
    queue="staging-smoke"
).get(timeout=30)

assert result["status"] == "healthy"
print("CELERY CHECK PASSED")
'

mkdir -p database_backups/staging

BACKUP=$(mktemp --suffix=.dump database_backups/staging/check-XXXXXX)

trap 'rm -f "$BACKUP"' EXIT

"${compose[@]}" exec -T db sh -c '
PGPASSWORD="$POSTGRES_PASSWORD" \
PGSSLMODE=verify-full \
PGSSLROOTCERT=/run/bharatone-tls/ca.pem \
pg_dump -h db -U "$POSTGRES_USER" \
-d "$POSTGRES_DB" --format=custom
' > "$BACKUP"

test -s "$BACKUP"

python3 scripts/verify_staging_restore.py "$BACKUP"

echo "ALL STAGING INTEGRATION CHECKS PASSED"
