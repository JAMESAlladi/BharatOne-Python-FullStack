# BharatOne Private Staging Environment

## Architecture

- React and Nginx HTTPS reverse proxy
- Django REST Framework and Gunicorn
- PostgreSQL 16 with TLS
- Redis 7 with TLS
- Celery background worker
- Restricted application database account
- Private Docker networks

## Local Setup

Run from the repository root:

    python3 scripts/init_staging_secrets.py

    bash scripts/init_staging_tls.sh

    docker compose --env-file .env.staging -f compose.staging.yaml up -d --wait db redis

    python3 scripts/init_staging_db_role.py

    docker compose --env-file .env.staging -f compose.staging.yaml build backend frontend

    docker compose --env-file .env.staging -f compose.staging.yaml run --rm --no-deps backend python manage.py migrate --noinput

    docker compose --env-file .env.staging -f compose.staging.yaml run --rm --no-deps backend python manage.py collectstatic --noinput

    docker compose --env-file .env.staging -f compose.staging.yaml up -d

## Automated Verification

    bash scripts/run_staging_checks.sh

## Verified Results

- Twelve HTTPS smoke checks passed.
- Celery health task passed.
- Database backup created successfully.
- Backup restoration verified.
- All 38 Django migration records restored.

## Existing Limitations

- Local TLS certificates are for private testing only.
- Pillow security advisory remains unresolved.
- Live payments remain disabled.
- Sandbox payment refund verification remains separate.
- Local health monitoring is available. Persistent production monitoring and alerting remain unconfigured.
- Public production deployment is not approved.

Never commit staging credentials, certificates' private
keys or database backups.

Do not expose the staging port publicly.

## Local Health Monitoring

Run a single health check:

    python scripts/monitor_staging.py

Watch service health every 30 seconds:

    python scripts/monitor_staging.py --watch

Press Ctrl+C to stop monitoring.
