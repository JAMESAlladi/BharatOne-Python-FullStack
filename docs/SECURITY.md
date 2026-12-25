# BharatOne - Application Security

## 1. Introduction

BharatOne is an AI-powered digital super app
portfolio project built using Python, Django,
React, PostgreSQL, Redis and FastAPI.

Security is an essential part of the
application development lifecycle.

This document defines the proposed security
architecture, development standards and
security implementation roadmap.

---

## 2. Security Objectives

- Protect user information.
- Prevent unauthorized access.
- Maintain data confidentiality.
- Maintain data integrity.
- Protect application availability.
- Secure API communication.
- Protect database credentials.
- Prevent common web vulnerabilities.
- Secure artificial intelligence services.
- Establish secure deployment practices.

---

## 3. Security Technology Stack

| Technology | Purpose |
|------------|---------|
| Django | Application security |
| Django REST Framework | API security |
| Simple JWT | Token authentication |
| Django Password Hashers | Password protection |
| PostgreSQL | Database security |
| Redis | Rate limiting and caching |
| HTTPS/TLS | Encrypted communication |
| AWS IAM | Cloud access management |
| AWS Secrets Manager | Secret management |
| GitHub Dependabot | Dependency monitoring |
| Bandit | Python security analysis |
| pip-audit | Python dependency auditing |
| OWASP ZAP | Application security testing |

Some security tools are planned and have
not yet been installed or configured.

---

## 4. Security Architecture

```mermaid
flowchart TD
    A[User] --> B[HTTPS Connection]
    B --> C[React Frontend]
    C --> D[Django REST API]
    D --> E[JWT Authentication]
    E --> F[Permission Validation]
    F --> G[Input Validation]
    G --> H[Business Logic]
    H --> I[(PostgreSQL)]
    H --> J[(Redis)]
    H --> K[FastAPI AI Service]
    H --> L[Audit Logging]
```

---

## 5. Authentication Security

BharatOne uses JWT-based authentication
through Django REST Framework Simple JWT.

### Authentication Requirements

- Validate user credentials.
- Use secure password hashing.
- Issue short-lived access tokens.
- Protect refresh tokens.
- Reject invalid or expired tokens.
- Implement token rotation.
- Implement token revocation.
- Apply login rate limiting.
- Support secure password recovery.
- Introduce email verification.

### Authentication Workflow

```mermaid
sequenceDiagram
    participant U as User
    participant F as React Frontend
    participant A as Django API
    participant D as PostgreSQL

    U->>F: Submit login credentials
    F->>A: Authentication request
    A->>D: Retrieve user account
    A->>A: Verify password hash
    A-->>F: Access and refresh tokens
    F->>A: Request with access token
    A->>A: Validate token and permissions
    A-->>F: Authorized response
```

---

## 6. Password Security

Passwords must never be stored as plain text.

### Password Requirements

- Use Django password hashing.
- Require appropriate password length.
- Reject commonly used passwords.
- Prevent passwords similar to user details.
- Never log passwords.
- Never return passwords in API responses.
- Never commit passwords to GitHub.
- Use expiring password reset tokens.
- Rate-limit password recovery requests.

### Django Password Hashing Example

```python
from django.contrib.auth.hashers import (
    make_password,
    check_password,
)

password = "example-password-for-demonstration"

hashed_password = make_password(password)

is_valid = check_password(
    password,
    hashed_password,
)
```

Application account creation should use
Django's create_user() or set_password()
methods rather than manually assigning
password values.

---

## 7. Role-Based Access Control

Role-Based Access Control (RBAC) will
restrict access according to user permissions.

### Proposed Roles

| Role | Responsibility |
|------|----------------|
| Guest | Browse public information |
| Customer | Access personal digital services |
| Seller | Manage authorized products |
| Employer | Manage authorized job listings |
| Restaurant Manager | Manage restaurant menus |
| Hotel Manager | Manage hotel inventory |
| Healthcare Provider | Manage demo appointments |
| Support Agent | Manage assigned support tickets |
| Administrator | Manage platform operations |
| Superuser | Restricted system administration |

### Authorization Principles

- Apply least-privilege permissions.
- Deny unauthorized access by default.
- Validate permissions on the server.
- Enforce resource ownership.
- Restrict administrative functionality.
- Audit privileged operations.
- Prevent unauthorized role changes.

Frontend visibility is not a substitute
for backend authorization.

---

## 8. JWT Token Security

### Access Tokens

- Use short expiration periods.
- Validate token signatures.
- Validate token expiration.
- Use HTTPS for token transmission.
- Never expose tokens in logs.

### Refresh Tokens

- Use controlled expiration periods.
- Support refresh token rotation.
- Revoke compromised refresh tokens.
- Protect refresh tokens from unauthorized access.

The initial frontend stores tokens in memory.

A production token storage strategy must be
evaluated against XSS and CSRF risks.

---

## 9. OWASP Application Security

BharatOne will use OWASP guidance as a
reference for application security reviews.

### Broken Access Control

- Validate resource ownership.
- Enforce role-based permissions.
- Restrict administrative endpoints.
- Test object-level authorization.

### Cryptographic Failures

- Use HTTPS.
- Protect encryption keys.
- Hash passwords securely.
- Avoid custom cryptographic algorithms.

### Injection

- Use parameterized queries.
- Validate request data.
- Use Django ORM.
- Avoid unsafe command execution.

### Insecure Design

- Perform threat modeling.
- Define security requirements.
- Review sensitive business workflows.

### Security Misconfiguration

- Disable DEBUG in production.
- Restrict allowed hosts.
- Restrict CORS origins.
- Remove unnecessary services.

### Vulnerable Dependencies

- Monitor dependency vulnerabilities.
- Apply security updates.
- Use dependency scanning.
- Maintain reviewed dependency versions.

### Authentication Failures

- Enforce secure authentication.
- Apply login rate limiting.
- Protect account recovery.
- Validate token expiration.

### Software and Data Integrity

- Review external dependencies.
- Protect CI/CD workflows.
- Review deployment artifacts.
- Restrict repository write permissions.

### Logging and Monitoring Failures

- Record relevant security events.
- Monitor failed authentication attempts.
- Alert on suspicious activity.
- Protect security logs.

### Server-Side Request Forgery

- Restrict outbound network requests.
- Validate permitted destination URLs.
- Block access to internal metadata services.
- Revalidate redirected destinations.

---

## 10. SQL Injection Prevention

Django ORM provides parameterized database
queries for standard ORM operations.

### Recommended Example

```python
from django.contrib.auth import get_user_model

User = get_user_model()

user = User.objects.filter(
    username="demo_user"
).first()
```

### Security Requirements

- Avoid constructing SQL from user input.
- Use parameterized raw SQL when necessary.
- Validate query parameters.
- Restrict database account permissions.
- Review dynamically generated queries.

---

## 11. Cross-Site Scripting Prevention

Cross-Site Scripting (XSS) occurs when
untrusted scripts execute in a user's browser.

### Prevention Measures

- Use React's default output escaping.
- Validate user-generated content.
- Avoid unsafe HTML rendering.
- Sanitize HTML when explicitly required.
- Implement Content Security Policy.
- Restrict third-party scripts.
- Protect authentication tokens.

---

## 12. CSRF Protection

Cross-Site Request Forgery (CSRF) protection
is required for applicable cookie-based
authentication and state-changing requests.

### Requirements

- Enable Django CSRF middleware.
- Validate CSRF tokens where required.
- Restrict trusted origins.
- Configure secure cookie attributes.
- Avoid state-changing GET requests.
- Review cookie-based authentication flows.

JWT authentication using an Authorization
header has a different CSRF threat model
from cookie-based authentication.

---

## 13. CORS Security

Cross-Origin Resource Sharing controls
browser access from other origins.

### Development Origin

http://localhost:5173

### Django Configuration Example

```python
CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
]

CORS_ALLOW_ALL_ORIGINS = False
```

Production origins must be explicitly
configured for the deployed application.

CORS does not replace authentication
or authorization.

---

## 14. REST API Security

### API Security Requirements

- Authenticate protected endpoints.
- Validate request bodies.
- Validate URL parameters.
- Enforce object-level permissions.
- Restrict administrative operations.
- Apply rate limiting.
- Restrict request body sizes.
- Validate file uploads.
- Return appropriate HTTP status codes.
- Prevent sensitive information disclosure.
- Implement idempotency for sensitive operations.

### Permission Example

```python
from rest_framework.permissions import (
    IsAuthenticated,
)
from rest_framework.response import Response
from rest_framework.views import APIView


class ProtectedAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({
            "message": "Authorized request"
        })
```

---

## 15. API Rate Limiting

Rate limiting helps reduce automated abuse
and excessive resource consumption.

### Proposed Initial Limits

| API Category | Proposed Limit |
|--------------|----------------|
| Public API | 100 requests/minute |
| Authenticated API | 300 requests/minute |
| Login API | 5 attempts/minute |
| Registration API | 5 requests/hour |
| Password Reset | 3 requests/hour |
| AI Assistant | 20 requests/minute |

These limits are initial design proposals.

Actual limits must be evaluated through
testing and operational requirements.

Application throttling should be combined
with infrastructure-level abuse protection.

---

## 16. Database Security

PostgreSQL will be protected using:

- Restricted network access.
- Least-privilege database accounts.
- Strong database credentials.
- Encrypted production connections.
- Secure backup storage.
- Database access monitoring.
- Parameterized queries.
- Data integrity constraints.
- Transaction management.
- Controlled schema migrations.

Production databases must not be exposed
directly to the public internet.

---

## 17. Environment Variable Security

Sensitive configuration must be stored
outside the application source code.

### Private Configuration

- Django secret key
- Database password
- OpenAI API key
- Groq API key
- Gemini API key
- AWS credentials
- Email credentials
- Payment gateway secret
- Webhook signing secret

### Public Configuration

- Application name
- Application version
- Public API base URL
- Public feature flags
- Default language
- Default currency

### Important Rules

- Never commit real .env files.
- Commit only safe .env.example templates.
- Never store secrets in VITE variables.
- Rotate exposed or compromised credentials.
- Use managed secret storage in production.

---

## 18. File Upload Security

Uploaded files must be treated as untrusted.

### Security Measures

- Restrict permitted file types.
- Validate actual file content.
- Restrict maximum file size.
- Generate safe server-side filenames.
- Prevent path traversal.
- Store files outside executable directories.
- Restrict access to private documents.
- Introduce malware scanning.
- Prevent execution of uploaded files.

Candidate resumes and private documents
must not be publicly accessible by default.

---

## 19. Digital Wallet and Payment Security

BharatOne initially provides simulated
wallet and payment functionality.

No real money is stored or transferred.

### Security Requirements

- Use payment gateway sandbox mode.
- Validate transaction amounts.
- Calculate payment totals on the server.
- Use atomic database transactions.
- Prevent duplicate transactions.
- Implement idempotency keys.
- Validate webhook signatures.
- Prevent unauthorized balance modifications.
- Maintain transaction audit records.
- Never store payment card CVV values.

Real-money services require additional
legal, regulatory and security reviews.

---

## 20. Artificial Intelligence Security

The planned FastAPI AI service must
enforce security and privacy controls.

### AI Security Risks

- Prompt injection
- Sensitive data disclosure
- Insecure AI-generated output
- Unauthorized tool execution
- Excessive resource consumption
- Untrusted knowledge sources
- Hallucinated information

### AI Security Requirements

- Validate AI request inputs.
- Treat model outputs as untrusted.
- Restrict access to private information.
- Use approved knowledge sources.
- Apply tool-level authorization.
- Require approval for sensitive actions.
- Restrict database access.
- Use read-only access where appropriate.
- Apply token and request limits.
- Monitor AI service usage.
- Protect model provider credentials.

AI-generated content must not be allowed
to bypass application permissions.

### Planned AI Security Architecture

```mermaid
flowchart TD
    A[User Request] --> B[Authentication]
    B --> C[Authorization]
    C --> D[Input Validation]
    D --> E[AI Orchestration]
    E --> F[Restricted Tools]
    E --> G[Approved Knowledge Sources]
    E --> H[LLM Provider]
    F --> I[Output Validation]
    G --> I
    H --> I
    I --> J[Authorized Response]
```

---

## 21. Healthcare Data Security

The healthcare module is an educational
appointment scheduling simulation.

### Privacy Requirements

- Do not collect real medical records.
- Restrict appointment information.
- Enforce resource ownership.
- Minimize personal data collection.
- Protect private user information.
- Avoid medical diagnosis functionality.

Real healthcare deployment requires
additional privacy and regulatory review.

---

## 22. Cloud Infrastructure Security

The proposed AWS infrastructure will use:

- AWS IAM least-privilege policies.
- Private database subnets.
- Restricted security groups.
- AWS Secrets Manager.
- Encrypted storage.
- HTTPS certificates.
- Protected container registries.
- CloudWatch monitoring.
- Secure backup storage.
- Infrastructure access auditing.

Cloud resources have not yet been deployed.

---

## 23. Docker Security

### Container Security Requirements

- Use trusted base images.
- Use minimal container images.
- Run applications as non-root users.
- Avoid embedding credentials in images.
- Scan container vulnerabilities.
- Restrict container network access.
- Apply resource limits.
- Avoid unnecessary privileged containers.
- Maintain updated base images.

---

## 24. GitHub Repository Security

### Repository Requirements

- Protect the main branch.
- Review pull requests.
- Enable dependency alerts.
- Enable secret scanning where available.
- Restrict repository write permissions.
- Require automated quality checks.
- Review GitHub Actions permissions.
- Never commit private credentials.
- Review third-party GitHub Actions.

---

## 25. CI/CD Security

The planned GitHub Actions pipeline
will include security checks.

```mermaid
flowchart TD
    A[Developer Commit] --> B[Pull Request]
    B --> C[Code Review]
    C --> D[Lint Checks]
    D --> E[Dependency Audit]
    E --> F[Security Analysis]
    F --> G[Automated Tests]
    G --> H[Container Scan]
    H --> I[Deployment Approval]
    I --> J[Deployment]
```

Deployment credentials must be restricted
to authorized workflows and environments.

---

## 26. Security Logging

### Events to Record

- Successful authentication
- Failed authentication
- Password changes
- Account permission changes
- Administrative actions
- Unauthorized access attempts
- Sensitive transaction events
- Security configuration changes
- Application errors

### Information Never to Log

- Plain-text passwords
- Access tokens
- Refresh tokens
- Private API keys
- Payment card information
- Unnecessary personal information

Security logs must have restricted access
and appropriate retention policies.

---

## 27. Incident Response Plan

### Phase 1 - Identification

Detect and investigate suspicious activity.

### Phase 2 - Containment

Restrict affected accounts and services.

### Phase 3 - Eradication

Remove the identified security vulnerability.

### Phase 4 - Recovery

Restore services and verify system integrity.

### Phase 5 - Review

Document the incident and introduce
preventive security improvements.

---

## 28. Security Testing Strategy

### Authentication Testing

- Invalid login credentials
- Expired access tokens
- Invalid refresh tokens
- Password reset validation
- Authentication rate limiting

### Authorization Testing

- Unauthorized resource access
- Object-level permissions
- Administrative restrictions
- Privilege escalation prevention

### Application Testing

- Input validation
- SQL injection prevention
- XSS prevention
- CSRF protection
- CORS configuration
- File upload validation

### AI Security Testing

- Prompt injection resistance
- Unauthorized tool access
- Sensitive information disclosure
- Output validation
- AI request limits

Security testing must be performed only
against authorized systems.

---

## 29. Planned Security Tools

| Tool | Purpose |
|------|---------|
| Bandit | Python static security analysis |
| pip-audit | Python dependency auditing |
| npm audit | JavaScript dependency auditing |
| Dependabot | Dependency monitoring |
| Gitleaks | Secret detection |
| Trivy | Container vulnerability scanning |
| OWASP ZAP | Authorized web security testing |
| Pytest | Automated security regression tests |

---

## 30. Security Audit Commands

These commands can be used after the
required tools have been installed.

### Python Dependency Audit

```bash
pip-audit
```

### Python Static Security Analysis

```bash
bandit -r backend/
```

### JavaScript Dependency Audit

```bash
cd frontend
npm audit
```

### Django Deployment Checks

```bash
cd backend
python manage.py check --deploy
```

Security scan findings must be reviewed
and resolved according to their severity.

---

## 31. Production Security Checklist

- [ ] Disable Django DEBUG mode.
- [ ] Configure production allowed hosts.
- [ ] Configure HTTPS.
- [ ] Restrict CORS origins.
- [ ] Configure secure cookies.
- [ ] Protect environment variables.
- [ ] Implement role-based permissions.
- [ ] Implement API rate limiting.
- [ ] Implement token revocation.
- [ ] Restrict database network access.
- [ ] Configure encrypted backups.
- [ ] Validate uploaded files.
- [ ] Implement audit logging.
- [ ] Configure security monitoring.
- [ ] Complete dependency audits.
- [ ] Complete application security tests.
- [ ] Complete AI security tests.
- [ ] Review cloud infrastructure security.
- [ ] Review disaster recovery procedures.
- [ ] Approve production deployment.

---

## 32. Current Security Status

### Foundation Configuration

- Django security middleware configuration
- JWT authentication endpoint configuration
- Environment variable templates
- Git ignore security rules
- CORS configuration
- Initial protected API defaults
- In-memory frontend token storage
- Initial security documentation

### Pending Security Implementation

- Custom user model
- Role-based access control
- Token rotation and revocation
- API rate limiting
- Security audit logging
- Automated security scanning
- File upload protection
- AI security controls
- Production cloud security
- Security testing

Configuration does not guarantee security.

The application must be tested and reviewed
before any production deployment.

---

## 33. Vulnerability Reporting

Security vulnerabilities should be reported
privately to the repository maintainer.

Use GitHub private vulnerability reporting
if enabled, or contact the maintainer through
an established private communication channel.

Do not publish sensitive credentials,
personal information or exploitable details
in public GitHub issues.

---

## 34. Developer

James Alladi

Python Full-Stack Development
and Artificial Intelligence Project.

GitHub:
https://github.com/JAMESAlladi

Repository:
https://github.com/JAMESAlladi/BharatOne-Python-FullStack

---

## 35. License

MIT License.

---

BharatOne - One India. One Platform.

## Dependency Security Audit — 24 December 2026

### Frontend

- npm audit: zero reported vulnerabilities.
- Automated security auditing enabled in GitHub Actions.
- All 36 frontend tests passed.

### Backend

One unresolved dependency advisory remains:

- Package: Pillow 13.0.0
- Advisory: CVE-2026-137940
- Patched version identified by upstream: 13.1.0
- Status: patched release unavailable from the package index.
- Direct ImageMath usage was not found in the backend source.

Do not ignore or suppress this advisory.

Do not enable public untrusted-image handling until a
patched release is available and verified.

After release, upgrade Pillow, update the dependency
requirements, rerun pip-audit and execute all backend tests.

Reference:
https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9
