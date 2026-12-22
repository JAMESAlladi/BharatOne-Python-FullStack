# Contributing to BharatOne

Thank you for your interest in contributing
to BharatOne, an AI-powered digital super app
built using Python Full-Stack technologies.

This document provides development standards,
coding conventions and contribution guidelines.

---

## 1. Project Objectives

- Build a modular full-stack application.
- Follow professional software engineering practices.
- Maintain clean and readable source code.
- Develop secure REST APIs.
- Implement scalable database architecture.
- Integrate artificial intelligence services.
- Maintain comprehensive documentation.
- Introduce automated testing and deployment.

---

## 2. Contribution Opportunities

Contributors can participate in:

- Python backend development
- Django REST API development
- React frontend development
- PostgreSQL database development
- Artificial intelligence integration
- Machine learning development
- UI/UX improvements
- Software testing
- DevOps and cloud infrastructure
- Security improvements
- Documentation
- Bug fixes
- Performance optimization

---

## 3. Development Technology Stack

| Category | Technology |
|----------|------------|
| Backend | Python, Django |
| REST API | Django REST Framework |
| Frontend | React, JavaScript |
| Styling | Tailwind CSS |
| Database | PostgreSQL |
| Cache | Redis |
| Background Tasks | Celery |
| AI Services | FastAPI |
| Machine Learning | Scikit-learn |
| Generative AI | LangChain |
| Version Control | Git and GitHub |
| Testing | Pytest, Vitest |
| Containerization | Docker |
| Cloud | AWS |
| CI/CD | GitHub Actions |

Some technologies are planned for future phases.

---

## 4. Development Prerequisites

Recommended development environment:

- Python 3.12
- Node.js 22.12 or later within a supported release
- PostgreSQL
- Redis
- Git
- Visual Studio Code
- Docker Desktop (optional initially)
- Postman or another API testing tool

Dependency compatibility must be verified
before selecting production versions.

---

## 5. Repository Setup

Clone the repository:

```bash
git clone https://github.com/JAMESAlladi/BharatOne-Python-FullStack.git

cd BharatOne-Python-FullStack
```

Contributors can also fork the repository
before cloning it.

---

## 6. Python Backend Setup

Create a virtual environment:

```bash
python3 -m venv .venv
```

Activate on macOS or Linux:

```bash
source .venv/bin/activate
```

Activate on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create local environment configuration:

```bash
cp .env.example .env
```

Configure the PostgreSQL database and replace
placeholder credentials with local values.

Never commit the actual .env file.

---

## 7. Django Development Commands

Navigate to the backend:

```bash
cd backend
```

Check application configuration:

```bash
python manage.py check
```

Create migrations:

```bash
python manage.py makemigrations
```

Apply migrations:

```bash
python manage.py migrate
```

Create an administrator account:

```bash
python manage.py createsuperuser
```

Start the development server:

```bash
python manage.py runserver
```

Backend URL:

http://localhost:8000

Important:

The custom user model must be configured
before running the initial migrations.

The database setup and migration steps
will be completed in a future development phase.

---

## 8. React Frontend Setup

From the repository root:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Create frontend environment configuration:

```bash
cp .env.example .env.local
```

Start the development server:

```bash
npm run dev
```

Frontend URL:

http://localhost:5173

Create a production build:

```bash
npm run build
```

Preview the production build:

```bash
npm run preview
```

---

## 9. Git Branching Strategy

BharatOne follows a proposed feature-based
Git branching strategy.

### Branch Types

| Branch | Purpose |
|--------|---------|
| main | Stable source code |
| develop | Integration development |
| feature/* | New functionality |
| bugfix/* | Bug fixes |
| hotfix/* | Urgent production fixes |
| docs/* | Documentation updates |
| test/* | Automated testing |
| refactor/* | Code improvements |
| release/* | Release preparation |

The develop branch will be introduced
when collaborative development begins.

### Example Branch Names

- feature/user-authentication
- feature/product-catalog
- feature/shopping-cart
- feature/ai-assistant
- bugfix/login-validation
- docs/database-design
- test/authentication-api
- refactor/api-service

### Create a Feature Branch

```bash
git checkout main

git pull origin main

git checkout -b feature/user-authentication
```

---

## 10. Git Development Workflow

```mermaid
flowchart TD
    A[Main Branch] --> B[Create Feature Branch]
    B --> C[Develop Feature]
    C --> D[Write Tests]
    D --> E[Run Quality Checks]
    E --> F[Commit Changes]
    F --> G[Push Branch]
    G --> H[Create Pull Request]
    H --> I[Code Review]
    I --> J[Merge Approved Changes]
```

---

## 11. Conventional Commit Standards

Use descriptive commit messages.

### Commit Format

```text
type(scope): description
```

The scope is optional.

### Commit Types

| Type | Purpose |
|------|---------|
| feat | New feature |
| fix | Bug fix |
| docs | Documentation |
| style | Formatting changes |
| refactor | Code restructuring |
| test | Testing improvements |
| chore | Maintenance |
| perf | Performance improvements |
| ci | CI/CD configuration |
| build | Build configuration |
| revert | Revert changes |

### Example Commit Messages

```text
feat(auth): implement user registration

feat(products): add product catalog API

feat(cart): implement shopping cart

fix(auth): resolve token refresh issue

docs: update database documentation

test(api): add authentication tests

refactor(backend): improve service structure

perf(database): optimize product queries

ci: configure GitHub Actions workflow

chore: update project dependencies
```

### Commit Guidelines

- Use meaningful descriptions.
- Keep commits focused.
- Avoid unrelated changes.
- Never commit private credentials.
- Review changes before committing.

---

## 12. Python Coding Standards

Python code should follow PEP 8 conventions.

### Guidelines

- Use descriptive variable names.
- Use snake_case for functions.
- Use PascalCase for classes.
- Use UPPER_CASE for constants.
- Use four spaces for indentation.
- Write clear function documentation.
- Use type hints where appropriate.
- Avoid unnecessary global variables.
- Handle exceptions appropriately.
- Prefer reusable functions.

### Example

```python
from decimal import Decimal


def calculate_order_total(
    subtotal: Decimal,
    delivery_fee: Decimal,
) -> Decimal:
    """Calculate the total order amount."""

    if subtotal < 0 or delivery_fee < 0:
        raise ValueError(
            "Order amounts cannot be negative."
        )

    return subtotal + delivery_fee
```

---

## 13. Django Coding Standards

- Separate business modules into Django apps.
- Use descriptive model names.
- Use Django ORM for database operations.
- Validate API inputs using serializers.
- Apply authentication and permissions.
- Keep complex business logic reusable.
- Avoid unnecessary database queries.
- Use database transactions where required.
- Maintain database migration files.
- Write automated tests for business logic.

### Proposed Django Application Structure

```text
products/
    __init__.py
    admin.py
    apps.py
    models.py
    serializers.py
    views.py
    urls.py
    services.py
    permissions.py
    tests/
    migrations/
```

This structure will be introduced as
individual business modules are developed.

---

## 14. React Coding Standards

- Use functional components.
- Use React Hooks appropriately.
- Create reusable components.
- Use PascalCase component names.
- Use camelCase variable names.
- Keep components focused.
- Separate API communication from UI logic.
- Handle loading and error states.
- Use accessible HTML elements.
- Follow responsive design principles.
- Avoid unnecessary state updates.

### Example React Component

```jsx
export default function ProductCard({
  name,
  price,
}) {
  return (
    <article className="bharat-card">
      <h2>{name}</h2>

      <p>
        {new Intl.NumberFormat("en-IN", {
          style: "currency",
          currency: "INR",
        }).format(price)}
      </p>
    </article>
  );
}
```

---

## 15. REST API Development Standards

- Use resource-oriented URLs.
- Use appropriate HTTP methods.
- Return meaningful HTTP status codes.
- Validate incoming request data.
- Implement authentication.
- Enforce object-level permissions.
- Support pagination where applicable.
- Document endpoints using OpenAPI.
- Maintain consistent error responses.
- Version future business APIs.

Example:

```text
GET    /api/v1/products/
POST   /api/v1/products/
GET    /api/v1/products/1/
PATCH  /api/v1/products/1/
DELETE /api/v1/products/1/
```

These business endpoints are planned.

---

## 16. Database Development Standards

- Use descriptive table and column names.
- Define primary keys.
- Define appropriate foreign keys.
- Apply unique constraints.
- Apply check constraints.
- Use indexes based on query requirements.
- Avoid unnecessary data duplication.
- Use Decimal fields for monetary values.
- Protect historical transaction records.
- Review migrations before deployment.
- Never commit database credentials.

---

## 17. Artificial Intelligence Standards

- Keep AI provider credentials on the server.
- Validate AI request inputs.
- Treat AI-generated output as untrusted.
- Restrict access to private information.
- Use approved knowledge sources.
- Apply appropriate request limits.
- Evaluate response quality.
- Monitor model latency.
- Document model limitations.
- Prevent unauthorized tool execution.
- Require approval for sensitive actions.

AI features must not bypass backend
authentication or authorization.

---

## 18. Code Formatting

### Python Formatting

From the repository root:

```bash
black backend/
```

Sort Python imports:

```bash
isort backend/
```

Run Python lint checks:

```bash
ruff check backend/
```

### JavaScript Linting

```bash
cd frontend

npm run lint
```

### JavaScript Formatting

```bash
npx prettier --write src/
```

Formatting and linting configurations
will be refined during development.

---

## 19. Testing Guidelines

Every major feature should include
appropriate automated tests.

### Backend Tests

- Unit tests
- Model tests
- Serializer tests
- API tests
- Authentication tests
- Authorization tests
- Integration tests

### Frontend Tests

- Component tests
- Navigation tests
- Form validation tests
- User interaction tests
- API integration tests

### AI Tests

- Response quality
- Retrieval accuracy
- Input validation
- Prompt injection resistance
- Data privacy
- Response latency

---

## 20. Running Tests

Backend:

```bash
cd backend

python manage.py test
```

Pytest:

```bash
python -m pytest
```

Frontend:

```bash
cd frontend

npm run test
```

Frontend lint checks:

```bash
npm run lint
```

Frontend build verification:

```bash
npm run build
```

Automated test suites and Pytest configuration
will be introduced in later development phases.

---

## 21. Pull Request Guidelines

Before submitting a pull request:

- Create a descriptive feature branch.
- Keep changes focused.
- Follow coding standards.
- Update relevant documentation.
- Add appropriate automated tests.
- Run available quality checks.
- Review security implications.
- Resolve merge conflicts.
- Remove unnecessary debug statements.
- Confirm that no secrets are included.

### Pull Request Title Example

```text
feat(auth): implement user registration API
```

### Pull Request Description

```markdown
## Description

Explain the purpose of the changes.

## Changes

- Added new functionality.
- Updated relevant documentation.
- Added appropriate tests.

## Testing

Describe the tests performed and results.

## Security Considerations

Describe any relevant security implications.

## Checklist

- [ ] Coding standards followed
- [ ] Documentation updated
- [ ] Tests added where appropriate
- [ ] Available checks passed
- [ ] No sensitive credentials included
```

---

## 22. Bug Reporting Guidelines

A useful bug report should include:

- Clear issue title
- Application version
- Environment information
- Steps to reproduce
- Expected behavior
- Actual behavior
- Relevant error messages
- Screenshots where appropriate

Remove sensitive information before
sharing logs or screenshots.

Security vulnerabilities must be
reported privately.

---

## 23. Feature Request Guidelines

Feature requests should include:

- Feature title
- Problem description
- Proposed solution
- Expected benefits
- Affected application modules
- Technical considerations
- Alternative solutions

Features will be reviewed according
to project priorities and feasibility.

---

## 24. Security Guidelines

Contributors must:

- Never commit passwords.
- Never commit private API keys.
- Never commit real environment files.
- Validate user input.
- Apply appropriate permissions.
- Protect sensitive user information.
- Avoid unsafe database queries.
- Review external dependencies.
- Follow secure coding practices.
- Report security issues privately.

Read:

docs/SECURITY.md

---

## 25. Documentation Standards

Documentation should be:

- Clear
- Accurate
- Beginner-friendly
- Well structured
- Technically consistent
- Updated with code changes

### Project Documentation

| File | Purpose |
|------|---------|
| README.md | Project overview |
| CONTRIBUTING.md | Contribution guidelines |
| backend/README.md | Backend setup |
| frontend/README.md | Frontend setup |
| docs/ARCHITECTURE.md | System architecture |
| docs/DATABASE_DESIGN.md | Database design |
| docs/API_DOCUMENTATION.md | REST API design |
| docs/SECURITY.md | Security guidelines |

---

## 26. Definition of Done

A feature is considered complete when:

- [ ] Requirements are implemented.
- [ ] Code follows project standards.
- [ ] Relevant tests are written.
- [ ] Automated checks pass.
- [ ] Documentation is updated.
- [ ] Security requirements are reviewed.
- [ ] Error handling is implemented.
- [ ] No private credentials are included.
- [ ] Code review is completed where applicable.
- [ ] Changes are approved for merging.

---

## 27. Collaboration Standards

All contributors are expected to:

- Communicate respectfully.
- Provide constructive feedback.
- Respect different experience levels.
- Avoid discriminatory behavior.
- Maintain professional communication.
- Help improve project quality.
- Respect user privacy.
- Follow responsible disclosure practices.

---

## 28. Development Roadmap

| Phase | Development Area |
|-------|------------------|
| Phase 1 | Project foundation |
| Phase 2 | Authentication |
| Phase 3 | Database and core APIs |
| Phase 4 | E-commerce |
| Phase 5 | Food and grocery |
| Phase 6 | Job portal |
| Phase 7 | Wallet and hotel booking |
| Phase 8 | Healthcare and support |
| Phase 9 | AI integration |
| Phase 10 | Testing and deployment |

---

## 29. Project Maintainer

James Alladi

Python Full-Stack Development
and Artificial Intelligence Project.

GitHub:
https://github.com/JAMESAlladi

Repository:
https://github.com/JAMESAlladi/BharatOne-Python-FullStack

LinkedIn:
https://www.linkedin.com/in/bhavaneshnidamanuri

---

## 30. License

BharatOne is distributed under the MIT License.

By contributing, you agree that your
contributions will be distributed under
the project's license.

---

Thank you for contributing to BharatOne.

**BharatOne - One India. One Platform.**
