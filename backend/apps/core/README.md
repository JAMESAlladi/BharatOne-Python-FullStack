# BharatOne Core Application

## Overview

The Core application provides reusable backend
infrastructure for the BharatOne platform.

## Features

- Reusable abstract database models
- UUID-based primary keys
- Automatic timestamps
- Active and inactive record management
- Soft deletion and restoration
- Standard API response utilities
- Centralized exception handling
- PostgreSQL database health monitoring

## Project Structure

```text
core/
├── __init__.py
├── apps.py
├── models.py
├── responses.py
├── exceptions.py
├── views.py
├── urls.py
└── README.md
```

## Database Health API

Method: GET

Endpoint:

/api/v1/core/health/database/

Authentication: Not required

### Successful Response

HTTP 200 OK

```json
{
    "service": "BharatOne",
    "status": "healthy",
    "database": "connected"
}
```

### Database Failure Response

HTTP 503 Service Unavailable

```json
{
    "service": "BharatOne",
    "status": "unhealthy",
    "database": "disconnected"
}
```

## Exception Handling

The centralized exception handler preserves
Django REST Framework response formats and
logs server exceptions.

## Base Models

- TimeStampedModel
- UUIDModel
- ActiveModel
- SoftDeleteModel
- BaseModel

Soft-deleted records must be filtered explicitly.

## Technology Stack

- Python
- Django
- Django REST Framework
- PostgreSQL

## Verification Status

- Database connectivity: Verified
- Database health endpoint: HTTP 200 verified
- Authentication endpoints: Tested
- Database failure scenario: Pending
- Core automated tests: Pending

## Developer

James Alladi

## License

MIT License
