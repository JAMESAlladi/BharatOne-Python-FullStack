# BharatOne Docker Development

## Architecture

- Django REST Framework
- React and Nginx
- PostgreSQL 16
- Redis 7
- Docker Compose

## Getting Started

Run from the project root:

    python scripts/init_docker_dev.py

    docker compose --env-file .env.docker.dev -f compose.dev.yaml up -d --build --wait

## Local Endpoints

- Frontend: http://localhost:8080
- Backend: http://localhost:8001
- Swagger: http://localhost:8001/api/docs/
- Backend health: http://localhost:8080/api/health/
- Database health: http://localhost:8080/api/v1/core/health/database/

## Testing

Run Docker smoke tests:

    python scripts/smoke_docker_dev.py

Run the backend regression suite:

    docker compose --env-file .env.docker.dev -f compose.dev.yaml exec -T backend python manage.py test apps

## Verified Results

- 2134 backend tests passed.
- 36 frontend tests passed.
- 12 Docker HTTP smoke checks passed.
- ESLint and frontend build passed.
- OpenAPI strict validation passed.
- All four containers healthy.
- No missing migrations.

## Stop Containers

    docker compose --env-file .env.docker.dev -f compose.dev.yaml down

Database and media volumes are preserved.

## Limitations

- Local development deployment only.
- Keep Codespaces forwarded ports private.
- Never commit .env.docker.dev.
- Razorpay operations remain disabled.
- Pillow security advisory remains unresolved.
- Redis connectivity is verified; background workers are not configured.
- Public production deployment is not approved.
