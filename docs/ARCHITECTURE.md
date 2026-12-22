# BharatOne - System Architecture

## 1. Introduction

BharatOne is an open-source, AI-powered digital
super app portfolio project designed to integrate
multiple digital services into a unified platform.

The application follows a modular full-stack
architecture using Python, Django REST Framework,
React, PostgreSQL, Redis and FastAPI.

---

## 2. Architecture Objectives

- Modular application development
- Separation of concerns
- Scalable backend architecture
- Responsive frontend interfaces
- Secure authentication
- RESTful API communication
- Asynchronous task processing
- Artificial intelligence integration
- Automated testing
- Cloud-ready deployment
- Maintainable source code

---

## 3. High-Level System Architecture

```mermaid
flowchart TD
    U[Users] --> F[React Frontend]
    F --> A[Django REST API]
    A --> AU[Authentication]
    A --> M[Business Modules]
    M --> DB[(PostgreSQL)]
    M --> R[(Redis)]
    M --> C[Celery Workers]
    C --> R
    M --> AI[FastAPI AI Service]
    AI --> LLM[LLM Providers]
    C --> N[Notifications]
    M --> S[Cloud Storage]
```

---

## 4. Technology Architecture

| Layer | Technology |
|-------|------------|
| Frontend | React |
| Styling | Tailwind CSS |
| Build Tool | Vite |
| State Management | Redux Toolkit |
| Server State | TanStack Query |
| HTTP Client | Axios |
| Backend | Django |
| REST API | Django REST Framework |
| Authentication | Simple JWT |
| Database | PostgreSQL |
| Cache | Redis |
| Background Tasks | Celery |
| AI Services | FastAPI |
| Machine Learning | Scikit-learn |
| Generative AI | LangChain |
| Real-Time Services | Django Channels |
| API Documentation | OpenAPI and Swagger |
| Containerization | Docker |
| Cloud Infrastructure | AWS |
| CI/CD | GitHub Actions |
| Monitoring | Prometheus |

Some technologies are planned for future phases.

---

## 5. Frontend Architecture

The frontend follows a component-based architecture.

### Responsibilities

- User interface rendering
- Client-side navigation
- Form validation
- API communication
- Application state management
- Authentication state
- Responsive design
- Error handling
- User notifications

### Frontend Layers

```mermaid
flowchart TD
    A[React Application] --> B[React Router]
    B --> C[Pages]
    C --> D[Reusable Components]
    C --> E[State Management]
    E --> F[Axios API Service]
    F --> G[Django REST API]
```

### Frontend Structure

```text
frontend/
    src/
        components/
        pages/
        services/
        App.jsx
        main.jsx
        index.css
```

Additional directories will be introduced as
the application grows.

---

## 6. Backend Architecture

The backend follows a modular Django architecture.

Django REST Framework provides REST APIs
for frontend and external service communication.

### Backend Responsibilities

- Business logic
- User authentication
- Authorization
- Database operations
- Input validation
- API serialization
- Order management
- Background task scheduling
- Service integration
- Security enforcement

### Backend Request Flow

```mermaid
flowchart TD
    A[HTTP Request] --> B[Django Middleware]
    B --> C[URL Router]
    C --> D[API View]
    D --> E[Authentication and Permissions]
    E --> F[Serializer Validation]
    F --> G[Business Logic]
    G --> H[Django ORM]
    H --> I[(PostgreSQL)]
    I --> J[Serialized Response]
    J --> K[JSON API Response]
```

---

## 7. Planned Business Modules

### Authentication

- User registration
- User login
- User profiles
- Password reset
- Role-based permissions
- JWT authentication

### E-commerce

- Product catalog
- Product categories
- Product search
- Shopping cart
- Wishlist
- Order management
- Product reviews
- Inventory management

### Food Delivery

- Restaurant listings
- Food menus
- Food ordering
- Order status
- Delivery tracking simulation

### Grocery Delivery

- Grocery catalog
- Product availability
- Grocery cart
- Order management

### Job Portal

- Job listings
- Employer profiles
- Candidate profiles
- Job applications
- Resume management
- Job recommendations

### Digital Wallet

- Simulated wallet balance
- Transaction history
- Test transactions
- Payment gateway sandbox integration

No real-money wallet functionality is included
in the initial educational implementation.

### Hotel Booking

- Hotel listings
- Room availability
- Reservation management
- Booking history

### Healthcare

- Healthcare provider directory
- Appointment scheduling simulation
- Appointment history

The healthcare module is educational and
does not provide medical diagnosis or treatment.

### Customer Support

- Support tickets
- Frequently asked questions
- Ticket status
- Planned AI-powered support

### AI Assistant

- Conversational assistant
- Intelligent search
- Product recommendations
- Job recommendations
- Service discovery

---

## 8. Database Architecture

PostgreSQL is the primary relational database.

### Database Responsibilities

- Persistent application data
- User accounts
- Product information
- Order records
- Transaction records
- Booking records
- Support tickets
- Audit records

### Planned Database Entities

| Entity | Purpose |
|--------|---------|
| User | User accounts |
| Profile | User information |
| Category | Product categories |
| Product | Product catalog |
| Cart | Shopping cart |
| CartItem | Cart products |
| Order | Customer orders |
| OrderItem | Order products |
| Restaurant | Restaurant information |
| FoodItem | Food catalog |
| Job | Employment opportunities |
| JobApplication | Candidate applications |
| Wallet | Simulated wallet account |
| Transaction | Simulated transactions |
| Hotel | Hotel information |
| Room | Hotel room inventory |
| Booking | Hotel reservations |
| Appointment | Appointment records |
| Notification | User notifications |
| SupportTicket | Customer support |

### Conceptual E-commerce ER Diagram

```mermaid
erDiagram
    USER ||--o{ ORDER : places
    USER ||--o| CART : owns
    CATEGORY ||--o{ PRODUCT : contains
    CART ||--o{ CART_ITEM : contains
    PRODUCT ||--o{ CART_ITEM : references
    ORDER ||--|{ ORDER_ITEM : contains
    PRODUCT ||--o{ ORDER_ITEM : references
    USER ||--o| WALLET : owns
    WALLET ||--o{ TRANSACTION : records
```

This diagram represents a proposed database
design, not an implemented database schema.

---

## 9. Redis Architecture

Redis is planned for:

- Application caching
- Frequently accessed data
- Temporary application state
- API rate limiting
- Celery message broker
- Background task results
- Real-time communication support

```mermaid
flowchart LR
    A[Django API] --> B[(Redis Cache)]
    A --> C[(PostgreSQL)]
    A --> D[Celery Task]
    D --> E[(Redis Broker)]
    E --> F[Celery Worker]
```

PostgreSQL remains the primary source of
persistent business data.

---

## 10. Background Task Architecture

Celery will handle asynchronous operations.

### Planned Background Tasks

- Email notifications
- Order confirmation
- Report generation
- Scheduled maintenance
- Recommendation processing
- Data synchronization
- Notification delivery

```mermaid
sequenceDiagram
    participant U as User
    participant D as Django API
    participant R as Redis Broker
    participant C as Celery Worker

    U->>D: Submit request
    D->>R: Publish background task
    D-->>U: Return response
    R->>C: Deliver task
    C->>C: Execute background operation
```

---

## 11. Artificial Intelligence Architecture

FastAPI will provide a separate AI service.

### Planned AI Capabilities

- Conversational AI
- Recommendation systems
- Semantic search
- Natural language processing
- Retrieval-augmented generation
- Intelligent customer support

### AI Request Flow

```mermaid
flowchart TD
    A[React AI Assistant] --> B[Django REST API]
    B --> C[Authentication and Validation]
    C --> D[FastAPI AI Service]
    D --> E[AI Orchestration]
    E --> F[LLM Provider]
    E --> G[Approved Knowledge Sources]
    F --> H[Response Validation]
    G --> H
    H --> B
    B --> A
```

AI service credentials must remain on the server.

Sensitive user data must not be sent to external
AI providers without appropriate safeguards.

---

## 12. Authentication Architecture

BharatOne uses JWT-based authentication.

### Authentication Workflow

```mermaid
sequenceDiagram
    participant U as User
    participant F as React
    participant D as Django API
    participant DB as PostgreSQL

    U->>F: Enter login credentials
    F->>D: POST /api/auth/token/
    D->>DB: Validate user
    DB-->>D: User authentication result
    D-->>F: Access and refresh tokens
    F->>D: Request with Bearer token
    D->>D: Validate JWT and permissions
    D-->>F: Authorized API response
```

### Planned Security Improvements

- Role-based access control
- Token rotation and revocation
- Login rate limiting
- Secure session management
- Email verification
- Password reset protection
- Security audit logging

---

## 13. API Architecture

REST APIs follow resource-oriented design.

### Existing Foundation Endpoints

| Method | Endpoint |
|--------|----------|
| GET | /api/health/ |
| POST | /api/auth/token/ |
| POST | /api/auth/token/refresh/ |
| POST | /api/auth/token/verify/ |
| GET | /api/schema/ |
| GET | /api/docs/ |
| GET | /api/redoc/ |

### Planned Versioned Endpoints

| Method | Endpoint |
|--------|----------|
| GET | /api/v1/products/ |
| POST | /api/v1/orders/ |
| GET | /api/v1/jobs/ |
| POST | /api/v1/jobs/applications/ |
| GET | /api/v1/restaurants/ |
| GET | /api/v1/hotels/ |
| POST | /api/v1/bookings/ |
| GET | /api/v1/wallet/ |
| POST | /api/v1/ai/chat/ |
| GET | /api/v1/notifications/ |

### API Design Principles

- Consistent response formats
- Appropriate HTTP status codes
- Pagination
- Filtering
- Search
- Input validation
- Authentication
- Authorization
- API versioning
- OpenAPI documentation

---

## 14. Security Architecture

### Application Security

- Environment-based configuration
- Password hashing
- JWT authentication
- Permission-based access control
- Server-side input validation
- CORS restrictions
- CSRF protection where applicable
- HTTPS in production
- Secure cookie configuration
- Rate limiting
- Dependency security scanning
- Secret management

### Data Security

- Database access restrictions
- Least-privilege permissions
- Encrypted network communication
- Secure backups
- Sensitive data minimization
- Audit logging
- Data retention policies

Feature flags are not a substitute for
server-side authorization.

---

## 15. Docker Architecture

The planned container architecture includes:

- React frontend container
- Django backend container
- PostgreSQL container
- Redis container
- Celery worker container
- Celery scheduler container
- FastAPI AI service container
- Nginx reverse proxy container

```mermaid
flowchart TD
    U[Users] --> N[Nginx Reverse Proxy]
    N --> F[React Container]
    N --> D[Django Container]
    D --> P[(PostgreSQL Container)]
    D --> R[(Redis Container)]
    D --> A[FastAPI Container]
    R --> C[Celery Worker]
    S[Celery Scheduler] --> R
```

---

## 16. AWS Cloud Deployment

Proposed production infrastructure:

| AWS Service | Purpose |
|-------------|---------|
| Route 53 | DNS management |
| CloudFront | Content delivery |
| S3 | Frontend assets and storage |
| ECS | Container deployment |
| Application Load Balancer | API traffic routing |
| RDS | PostgreSQL database |
| ElastiCache | Redis |
| ECR | Container image registry |
| IAM | Access management |
| Secrets Manager | Secret storage |
| CloudWatch | Logs and monitoring |

### Proposed Cloud Architecture

```mermaid
flowchart TD
    U[Internet Users] --> DNS[Route 53]
    DNS --> CF[CloudFront]
    CF --> S3[S3 Frontend]
    CF --> ALB[Application Load Balancer]
    ALB --> ECS[ECS Django Service]
    ECS --> RDS[(RDS PostgreSQL)]
    ECS --> REDIS[(ElastiCache Redis)]
    ECS --> AI[ECS FastAPI Service]
    REDIS --> W[ECS Celery Workers]
    ECS --> SM[Secrets Manager]
    ECS --> CW[CloudWatch]
```

The AWS architecture is a future deployment
proposal and has not been provisioned.

---

## 17. CI/CD Architecture

GitHub Actions will automate quality checks
and deployment workflows.

```mermaid
flowchart TD
    A[Developer Commit] --> B[GitHub Repository]
    B --> C[GitHub Actions]
    C --> D[Dependency Installation]
    D --> E[Lint and Security Checks]
    E --> F[Automated Tests]
    F --> G[Application Build]
    G --> H[Docker Image Build]
    H --> I[Container Registry]
    I --> J[Staging Deployment]
    J --> K[Production Approval]
    K --> L[Production Deployment]
```

---

## 18. Testing Strategy

### Backend Testing

- Unit tests
- Model tests
- Serializer tests
- API endpoint tests
- Authentication tests
- Permission tests
- Integration tests

### Frontend Testing

- Component tests
- Form validation tests
- API integration tests
- Navigation tests
- User interaction tests
- End-to-end tests

### AI Testing

- Response quality evaluation
- Prompt injection resistance
- Retrieval accuracy
- Latency measurement
- Data privacy checks

---

## 19. Monitoring and Observability

Planned monitoring capabilities:

- API response time
- HTTP error rates
- Database performance
- Cache hit rates
- Background task failures
- CPU and memory usage
- AI service latency
- Application availability
- Structured application logs

---

## 20. Scalability Strategy

- Modular Django applications
- Stateless API instances
- Horizontal application scaling
- Database indexing
- Redis caching
- Background task processing
- Database connection management
- Content delivery networks
- Independent AI service scaling

Performance targets will be established
and measured during testing.

---

## 21. Development Phases

| Phase | Description |
|-------|-------------|
| Phase 1 | Project foundation |
| Phase 2 | Authentication |
| Phase 3 | Database and core APIs |
| Phase 4 | E-commerce |
| Phase 5 | Food and grocery services |
| Phase 6 | Job portal |
| Phase 7 | Wallet and hotel booking |
| Phase 8 | Healthcare and support |
| Phase 9 | AI integration |
| Phase 10 | Testing and deployment |

---

## 22. Current Implementation Status

### Foundation Files Created

- Django backend configuration
- React frontend configuration
- Application navigation
- Homepage
- Axios API service
- JWT endpoint configuration
- Environment templates
- Git ignore configuration
- ESLint configuration
- Project documentation

### Pending Implementation

- Database migrations
- Business module models
- Complete authentication interface
- Digital service functionality
- AI microservice
- Automated testing
- Docker deployment
- AWS infrastructure
- CI/CD pipelines

The architecture represents the intended
development direction of BharatOne.

---

## 23. Developer

**James Alladi**

Python Full-Stack Development and
Artificial Intelligence Portfolio Project.

GitHub: https://github.com/JAMESAlladi

Repository:
https://github.com/JAMESAlladi/BharatOne-Python-FullStack

---

## 24. License

MIT License.

---

**BharatOne - One India. One Platform.**
