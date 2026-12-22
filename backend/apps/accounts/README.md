# BharatOne - Authentication and User Management

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Django](https://img.shields.io/badge/Django-Framework-green)
![DRF](https://img.shields.io/badge/Django-REST-red)
![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-blue)
![JWT](https://img.shields.io/badge/Authentication-JWT-orange)
![Tests](https://img.shields.io/badge/Tests_Written-76-blue)
![Status](https://img.shields.io/badge/Status-Under_Development-yellow)
![License](https://img.shields.io/badge/License-MIT-green)

## 1. Overview

The Accounts module provides the authentication and
user management foundation for BharatOne, an
AI-powered digital super application.

The module is designed to support secure user
registration, authentication, profile management,
password management and role-based access control.

## 2. Project Objectives

- Implement secure user authentication.
- Build a scalable custom user model.
- Protect sensitive user information.
- Implement JWT-based API authentication.
- Prevent unauthorized privilege escalation.
- Support multiple business roles.
- Provide administrative account management.
- Establish automated security testing.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Django | Backend framework |
| Django REST Framework | REST API development |
| PostgreSQL | Relational database |
| Simple JWT | Token authentication |
| Django ORM | Database operations |
| Django Admin | Administration |
| Django TestCase | Model testing |
| DRF APITestCase | API testing |
| GitHub Actions | Planned CI/CD |
| React | Frontend integration |

## 4. Module Features

### User Management

- Custom Django user model
- Custom user manager
- Customer account registration
- User profile retrieval
- User profile updates
- Account status management
- Language preferences
- Country preferences
- Verification status fields

### Authentication

- Username and password login
- JWT access tokens
- JWT refresh tokens
- Refresh token rotation
- Token blacklisting
- Token verification
- Authenticated logout

### Security

- Password hashing
- Password strength validation
- Password confirmation
- Duplicate email prevention
- Protected account fields
- Registration throttling
- Profile ownership protection
- Administrative access restrictions

## 5. Module Architecture

```mermaid
flowchart TD
    A[React Frontend] --> B[Django REST API]
    B --> C[Accounts URL Router]
    C --> D[Authentication Views]
    D --> E[Serializers]
    E --> F[Custom User Manager]
    F --> G[Custom User Model]
    G --> H[(PostgreSQL)]
    D --> I[JWT Authentication]
    I --> J[Token Blacklist]
    J --> H
```

## 6. Folder Structure

```text
accounts/
├── __init__.py
├── apps.py
├── models.py
├── managers.py
├── serializers.py
├── views.py
├── urls.py
├── admin.py
├── README.md
└── tests/
    ├── __init__.py
    ├── test_models.py
    ├── test_serializers.py
    ├── test_authentication.py
    └── test_permissions.py
```

Database migrations will be generated during
database initialization.

## 7. File Responsibilities

| File | Responsibility |
|---|---|
| apps.py | Django application configuration |
| models.py | Custom user database model |
| managers.py | User and superuser creation |
| serializers.py | Registration and profile validation |
| views.py | Authentication API business logic |
| urls.py | Authentication URL routing |
| admin.py | Custom administration interface |
| tests/ | Automated authentication tests |

## 8. Custom User Model

The custom User model extends Django AbstractUser.

### Account Fields

- ID
- Username
- Email
- Password hash
- First name
- Last name
- Phone number
- User role
- Profile picture
- Biography
- Preferred language
- Country
- Active status
- Staff status
- Superuser status
- Email verification status
- Phone verification status
- Date joined
- Last login
- Created timestamp
- Updated timestamp

## 9. Supported User Roles

| Role | Planned Responsibility |
|---|---|
| Customer | Shopping, ordering and booking |
| Seller | Product and inventory management |
| Employer | Recruitment and job management |
| Restaurant Manager | Food service management |
| Hotel Manager | Hotel booking management |
| Healthcare Provider | Appointment management |
| Support Agent | Customer support |
| Administrator | Platform administration |

Public registration creates customer accounts only.

Business module permissions will be implemented
during later development phases.

## 10. Authentication API Endpoints

Base URL:

```text
/api/v1/auth/
```

| Method | Endpoint | Description |
|---|---|---|
| POST | /register/ | Register a customer |
| POST | /login/ | Obtain JWT tokens |
| POST | /token/refresh/ | Refresh access token |
| POST | /token/verify/ | Verify token |
| GET | /profile/ | Retrieve user profile |
| PUT | /profile/ | Update user profile |
| PATCH | /profile/ | Partially update profile |
| POST | /change-password/ | Change password |
| POST | /logout/ | Revoke refresh token |
| GET | /status/ | Retrieve account status |

## 11. Existing JWT Compatibility Endpoints

```text
POST /api/auth/token/
POST /api/auth/token/refresh/
POST /api/auth/token/verify/
```

These endpoints are retained for compatibility
with the initial React API client.

## 12. User Registration

Endpoint:

```http
POST /api/v1/auth/register/
Content-Type: application/json
```

Example request:

```json
{
    "username": "customer01",
    "email": "customer@example.com",
    "first_name": "Demo",
    "last_name": "Customer",
    "password": "ExampleSecure@2027!",
    "password_confirm": "ExampleSecure@2027!"
}
```

Expected response status:

```text
201 Created
```

Passwords are excluded from API responses.

## 13. User Login

Endpoint:

```http
POST /api/v1/auth/login/
Content-Type: application/json
```

Example request:

```json
{
    "username": "customer01",
    "password": "ExampleSecure@2027!"
}
```

Example response:

```json
{
    "access": "example_access_token",
    "refresh": "example_refresh_token"
}
```

The token values above are illustrative.

## 14. JWT Configuration

| Configuration | Default Value |
|---|---|
| Access token lifetime | 30 minutes |
| Refresh token lifetime | 7 days |
| Signing algorithm | HS256 |
| Refresh token rotation | Enabled |
| Refresh token blacklisting | Enabled |
| Authorization type | Bearer |

Protected requests require an access token.

```http
Authorization: Bearer ACCESS_TOKEN
```

The frontend must retain the newly returned refresh
token whenever refresh token rotation occurs.

## 15. Authentication Workflow

```mermaid
sequenceDiagram
    participant C as React Client
    participant A as Django API
    participant D as PostgreSQL

    C->>A: Submit username and password
    A->>D: Retrieve user account
    D-->>A: User information
    A->>A: Verify password
    A-->>C: Access and refresh tokens
    C->>A: Request protected resource
    A->>A: Validate access token
    A-->>C: Protected response
```

## 16. Profile Management

Editable profile fields:

- First name
- Last name
- Phone number
- Biography
- Preferred language
- Country

Protected profile fields:

- User ID
- Username
- Email
- User role
- Account status
- Verification status
- Account timestamps
- Profile picture

Email changes and profile picture uploads require
dedicated workflows planned for later development.

Changing a phone number resets its verification status.

## 17. Password Security

The registration and password change workflows
apply Django password validators.

Security requirements:

- Minimum password length of 12 characters
- Maximum accepted password length of 128 characters
- Common password rejection
- Numeric-only password rejection
- User attribute similarity validation
- Password confirmation
- Secure password hashing

Password changes revoke outstanding refresh tokens.

Existing access tokens may remain valid until expiry.

## 18. Logout

Endpoint:

```http
POST /api/v1/auth/logout/
Authorization: Bearer ACCESS_TOKEN
Content-Type: application/json
```

Example request:

```json
{
    "refresh": "example_refresh_token"
}
```

Expected response:

```text
204 No Content
```

The refresh token is blacklisted, and the frontend
must remove its locally held authentication tokens.

## 19. Registration Throttling

| Policy | Configured Rate |
|---|---|
| Registration | 5 requests/hour per IP |
| Anonymous API requests | 100 requests/minute |
| Authenticated API requests | 300 requests/minute |

Production deployments require shared-cache
configuration and additional abuse protection.

Login-specific rate limiting remains planned.

## 20. Django Administration

The administration interface supports:

- User account management
- Username and email search
- Role-based filtering
- Verification status filtering
- Account activation and deactivation
- Group and permission management
- User creation
- Password management

Administrative security policies:

- Superuser-only account administration
- Bulk account deletion disabled
- Administrative self-deletion restricted
- Read-only system timestamps

The administrative interface requires further
integration testing and role consistency validation.

## 21. Automated Testing

The Accounts module contains 76 written test cases.

| Test Category | Test Cases |
|---|---:|
| User Model Tests | 10 |
| User Manager Tests | 10 |
| Database Constraint Tests | 2 |
| Registration Serializer Tests | 10 |
| Profile Serializer Tests | 8 |
| Authentication API Tests | 18 |
| Account Permission Tests | 12 |
| Admin Permission Tests | 6 |
| Total | 76 |

### Testing Status

- Tests written: 76
- Tests executed: 0
- Passing tests: Not verified
- Code coverage: Not measured
- CI/CD execution: Pending

## 22. Test Execution

After configuring an isolated development and
testing environment, run from the backend folder:

```bash
python manage.py test apps.accounts
```

Run individual test modules:

```bash
python manage.py test apps.accounts.tests.test_models

python manage.py test apps.accounts.tests.test_serializers

python manage.py test apps.accounts.tests.test_authentication

python manage.py test apps.accounts.tests.test_permissions
```

Tests must never use production databases or caches.

## 23. Local Development Setup

The following commands are intended for future
local development after dependency and environment
configuration.

Clone the repository:

```bash
git clone https://github.com/JAMESAlladi/BharatOne-Python-FullStack.git
```

Navigate to the project:

```bash
cd BharatOne-Python-FullStack
```

Create a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create the local environment configuration:

```bash
cp .env.example .env
```

Configure PostgreSQL and replace placeholder
credentials with local development credentials.

Never commit the actual .env file.

## 24. Database Initialization

Navigate to the backend directory:

```bash
cd backend
```

Create the accounts migration package if needed.

Check the Django configuration:

```bash
python manage.py check
```

Generate the initial Accounts migration:

```bash
python manage.py makemigrations accounts
```

Review the generated migration before applying it.

```bash
python manage.py migrate
```

The custom user model must be configured before
the initial database migrations.

Create a development superuser:

```bash
python manage.py createsuperuser
```

Start the development server:

```bash
python manage.py runserver
```

These steps have not yet been executed or verified.

## 25. Development URLs

| Service | URL |
|---|---|
| Django Backend | http://127.0.0.1:8000/ |
| Health Check | http://127.0.0.1:8000/api/health/ |
| Django Admin | http://127.0.0.1:8000/admin/ |
| Swagger UI | http://127.0.0.1:8000/api/docs/ |
| ReDoc | http://127.0.0.1:8000/api/redoc/ |
| React Frontend | http://localhost:5173/ |

These URLs require the respective local services
to be running.

## 26. HTTP Status Codes

| Code | Description |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 204 | Successful request without response body |
| 400 | Invalid request |
| 401 | Authentication required or invalid token |
| 403 | Forbidden operation |
| 404 | Resource not found |
| 429 | Too many requests |
| 500 | Internal server error |

## 27. Supported Language Preferences

| Language | Code |
|---|---|
| English | en |
| Hindi | hi |
| Telugu | te |
| Tamil | ta |
| Kannada | kn |
| Malayalam | ml |
| Marathi | mr |
| Bengali | bn |
| Gujarati | gu |
| Punjabi | pa |

These are stored language preferences, not
completed interface translations.

## 28. Future Improvements

- Email verification
- Phone OTP verification
- Password reset through email
- Multi-factor authentication
- Google OAuth integration
- Session and device management
- Login-specific rate limiting
- Account enumeration protection
- Audit logging
- Role-based business permissions
- Profile picture upload validation
- Frontend refresh token rotation handling
- GitHub Actions CI/CD
- Automated security scanning
- Docker integration
- Production deployment

## 29. Development Status

| Component | Status |
|---|---|
| Custom User Model | Code written |
| Custom User Manager | Code written |
| Authentication Settings | Code written |
| Registration Serializer | Code written |
| Profile Serializer | Code written |
| Authentication Views | Code written |
| Authentication URLs | Code written |
| Django Admin | Code written |
| Automated Tests | 76 written |
| Database Migrations | Pending |
| Runtime Verification | Pending |
| Frontend Authentication UI | Pending |
| CI/CD | Pending |
| Production Deployment | Pending |

## 30. Developer

**James Alladi**

Python Full-Stack Development | Artificial Intelligence |
Machine Learning | REST API Development

- GitHub: https://github.com/JAMESAlladi
- LinkedIn: https://www.linkedin.com/in/bhavaneshnidamanuri
- Repository: https://github.com/JAMESAlladi/BharatOne-Python-FullStack

## 31. License

This project is licensed under the MIT License.

## 32. Disclaimer

BharatOne is an educational and portfolio project.

It is not an official government platform, financial
institution, healthcare provider or commercial service.

The authentication module is under development
and must undergo security and integration testing
before any production use.

---

**BharatOne - One India, One Platform**

Built with Python, Django, React, PostgreSQL
and Artificial Intelligence.
