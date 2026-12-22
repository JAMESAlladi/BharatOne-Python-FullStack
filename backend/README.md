# BharatOne - Enterprise Backend

## Overview

The BharatOne backend is a Python-based backend
designed to support multiple digital services
through a centralized REST API architecture.

## Technology Stack

- Python
- Django
- Django REST Framework
- PostgreSQL
- Redis
- Celery
- JWT Authentication
- Django Channels (Planned)
- Swagger and OpenAPI
- Gunicorn
- Uvicorn
- Docker (Planned)
- AWS (Planned)

## Backend Architecture

Client Application
        |
React Frontend (Planned)
        |
Django REST API
        |
Business Logic
        |
PostgreSQL Database

Background Processing:
Django -> Redis -> Celery Workers

## Directory Structure

    backend/
    ├── config/
    │   ├── __init__.py
    │   ├── settings.py
    │   ├── urls.py
    │   ├── wsgi.py
    │   ├── asgi.py
    │   └── celery.py
    ├── manage.py
    └── README.md

## Core Features

- Centralized application configuration
- REST API routing
- JWT authentication endpoints
- PostgreSQL database configuration
- Redis and Celery configuration
- Django administration
- Swagger API documentation
- Basic application health check
- WSGI and ASGI configuration
- Environment-based security settings

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | / | Project information |
| GET | /api/health/ | Health check |
| GET | /admin/ | Admin dashboard |
| POST | /api/auth/token/ | Generate JWT |
| POST | /api/auth/token/refresh/ | Refresh JWT |
| POST | /api/auth/token/verify/ | Verify JWT |
| GET | /api/schema/ | OpenAPI schema |
| GET | /api/docs/ | Swagger documentation |
| GET | /api/redoc/ | ReDoc documentation |

## Local Installation

These instructions require Python, Git,
PostgreSQL and Redis to be installed.

Complete the environment configuration
before starting the application.

### Step 1: Clone Repository

```bash
git clone https://github.com/JAMESAlladi/BharatOne-Python-FullStack.git

cd BharatOne-Python-FullStack
```

### Step 2: Create Virtual Environment

```bash
python3 -m venv .venv
```

### Step 3: Activate Virtual Environment

macOS and Linux:

```bash
source .venv/bin/activate
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Configure Environment

Create a .env file in the repository root.

Required environment variables:

- SECRET_KEY
- DEBUG
- ALLOWED_HOSTS
- DB_NAME
- DB_USER
- DB_PASSWORD
- DB_HOST
- DB_PORT
- REDIS_URL
- CELERY_RESULT_BACKEND
- CORS_ALLOWED_ORIGINS

Use DEBUG=True for local development.

Create the PostgreSQL database and configure
its credentials before running migrations.

Never commit the real .env file to GitHub.

### Step 6: Database Migration

```bash
cd backend

python manage.py migrate
```

### Step 7: Create Admin User

```bash
python manage.py createsuperuser
```

### Step 8: Run Development Server

```bash
python manage.py runserver
```

## Local Application URLs

- Home: http://localhost:8000/
- Admin: http://localhost:8000/admin/
- Health: http://localhost:8000/api/health/
- Swagger: http://localhost:8000/api/docs/
- ReDoc: http://localhost:8000/api/redoc/

## Celery Background Worker

Run from the backend directory with Redis
running and the virtual environment activated.

```bash
celery -A config.celery:app worker --loglevel=info
```

## Celery Scheduler

```bash
celery -A config.celery:app beat --loglevel=info
```

## Testing

```bash
python manage.py check
python manage.py test
```

Automated application tests will be added
during module development.

## Planned Business Modules

- Accounts and User Management
- Product Management
- E-commerce
- Shopping Cart
- Order Management
- Payment Integration
- Food Delivery
- Grocery Delivery
- Job Portal
- Healthcare
- Hotel Booking
- Customer Support
- AI Services
- Notifications
- Business Analytics

## Security Guidelines

- Store credentials in environment variables.
- Validate all user inputs.
- Use JWT authentication.
- Implement role-based access control.
- Use HTTPS in production.
- Never expose sensitive credentials.
- Implement API rate limiting.
- Regularly update dependencies.

## Development Status

Initial backend configuration created.

Business modules, integration testing,
frontend development and production
deployment are pending.

## Author

James Alladi

GitHub: https://github.com/JAMESAlladi

## License

MIT License
