# BharatOne - REST API Documentation

## 1. Introduction

BharatOne provides a REST API architecture
designed to connect the React frontend with
the Python Django REST Framework backend.

The API will support multiple digital services
through secure, modular and versioned endpoints.

This document contains existing foundation
endpoints and proposed business API endpoints.

---

## 2. API Technology Stack

| Technology | Purpose |
|------------|---------|
| Python | Backend programming |
| Django | Backend framework |
| Django REST Framework | REST API development |
| Simple JWT | Authentication |
| PostgreSQL | Persistent data |
| Redis | Caching |
| Celery | Background processing |
| FastAPI | Planned AI microservice |
| Axios | Frontend API communication |
| Swagger | Interactive API documentation |
| OpenAPI | API specification |
| Pytest | Automated API testing |

---

## 3. Base URLs

### Development

Backend:

http://localhost:8000

Frontend:

http://localhost:5173

Foundation API:

http://localhost:8000/api/

Planned business API:

http://localhost:8000/api/v1/

Production URLs will be configured during
cloud deployment.

---

## 4. API Design Principles

- RESTful resource naming
- JSON request and response formats
- HTTP method conventions
- Appropriate HTTP status codes
- API versioning
- Authentication and authorization
- Server-side input validation
- Pagination and filtering
- Consistent error handling
- Secure communication
- OpenAPI documentation

---

## 5. HTTP Methods

| Method | Description |
|--------|-------------|
| GET | Retrieve resources |
| POST | Create resources or execute actions |
| PUT | Replace a resource |
| PATCH | Partially update a resource |
| DELETE | Delete a resource |

---

## 6. HTTP Status Codes

| Code | Description |
|------|-------------|
| 200 | OK |
| 201 | Created |
| 202 | Accepted |
| 204 | No Content |
| 400 | Bad Request |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not Found |
| 405 | Method Not Allowed |
| 409 | Conflict |
| 429 | Too Many Requests |
| 500 | Internal Server Error |
| 503 | Service Unavailable |

---

## 7. Request Headers

Public JSON requests:

```http
Accept: application/json
Content-Type: application/json
```

Authenticated requests:

```http
Authorization: Bearer YOUR_ACCESS_TOKEN
Accept: application/json
Content-Type: application/json
```

Never expose real access tokens in public
documentation, logs or GitHub repositories.

---

## 8. Existing Foundation Endpoints

These endpoints are configured in the initial
Django backend source code.

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | / | Backend homepage |
| GET | /api/health/ | Application health |
| POST | /api/auth/token/ | Obtain JWT tokens |
| POST | /api/auth/token/refresh/ | Refresh access token |
| POST | /api/auth/token/verify/ | Verify token |
| GET | /api/schema/ | OpenAPI schema |
| GET | /api/docs/ | Swagger UI |
| GET | /api/redoc/ | ReDoc documentation |

Runtime availability has not yet been verified.

---

## 9. Authentication API

### 9.1 User Login

Method: POST

Endpoint:

/api/auth/token/

Request:

```json
{
  "username": "demo_user",
  "password": "YOUR_PASSWORD"
}
```

Example response:

```json
{
  "access": "EXAMPLE_ACCESS_TOKEN",
  "refresh": "EXAMPLE_REFRESH_TOKEN"
}
```

The user must have a valid account.

### 9.2 Refresh Access Token

Method: POST

Endpoint:

/api/auth/token/refresh/

Request:

```json
{
  "refresh": "EXAMPLE_REFRESH_TOKEN"
}
```

Example response:

```json
{
  "access": "NEW_EXAMPLE_ACCESS_TOKEN"
}
```

### 9.3 Verify Token

Method: POST

Endpoint:

/api/auth/token/verify/

Request:

```json
{
  "token": "EXAMPLE_ACCESS_TOKEN"
}
```

A valid token normally returns HTTP 200.

### 9.4 Planned Account Endpoints

| Method | Endpoint |
|--------|----------|
| POST | /api/v1/auth/register/ |
| POST | /api/v1/auth/logout/ |
| GET | /api/v1/auth/profile/ |
| PATCH | /api/v1/auth/profile/ |
| POST | /api/v1/auth/change-password/ |
| POST | /api/v1/auth/forgot-password/ |
| POST | /api/v1/auth/reset-password/ |
| POST | /api/v1/auth/verify-email/ |

---

## 10. User Address API - Planned

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | /api/v1/addresses/ | List addresses |
| POST | /api/v1/addresses/ | Create address |
| GET | /api/v1/addresses/{id}/ | Address details |
| PATCH | /api/v1/addresses/{id}/ | Update address |
| DELETE | /api/v1/addresses/{id}/ | Delete address |

Users may access only their authorized addresses.

---

## 11. E-commerce API - Planned

### Categories

| Method | Endpoint |
|--------|----------|
| GET | /api/v1/categories/ |
| POST | /api/v1/categories/ |
| GET | /api/v1/categories/{id}/ |
| PATCH | /api/v1/categories/{id}/ |
| DELETE | /api/v1/categories/{id}/ |

### Products

| Method | Endpoint |
|--------|----------|
| GET | /api/v1/products/ |
| POST | /api/v1/products/ |
| GET | /api/v1/products/{id}/ |
| PATCH | /api/v1/products/{id}/ |
| DELETE | /api/v1/products/{id}/ |

Product creation and modification require
appropriate administrative permissions.

### Example Product Response

```json
{
  "id": 101,
  "name": "Wireless Headphones",
  "sku": "BH-101",
  "category": 5,
  "price": "2499.00",
  "currency": "INR",
  "stock_quantity": 50,
  "is_active": true
}
```

All sample products and prices are fictional.

### Product Search

GET /api/v1/products/?search=headphones

### Product Filtering

GET /api/v1/products/?category=5

### Product Ordering

GET /api/v1/products/?ordering=price

### Product Pagination

GET /api/v1/products/?page=2

---

## 12. Shopping Cart API - Planned

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | /api/v1/cart/ | Retrieve cart |
| POST | /api/v1/cart/items/ | Add product |
| PATCH | /api/v1/cart/items/{id}/ | Update quantity |
| DELETE | /api/v1/cart/items/{id}/ | Remove product |
| DELETE | /api/v1/cart/items/ | Clear cart |

### Add Product Request

```json
{
  "product_id": 101,
  "quantity": 2
}
```

The backend must validate product availability
and calculate prices independently.

---

## 13. Order Management API - Planned

| Method | Endpoint |
|--------|----------|
| GET | /api/v1/orders/ |
| POST | /api/v1/orders/ |
| GET | /api/v1/orders/{id}/ |
| POST | /api/v1/orders/{id}/cancel/ |
| GET | /api/v1/orders/{id}/tracking/ |

### Create Order Request

```json
{
  "address_id": 1,
  "payment_method": "simulation"
}
```

### Example Order Response

```json
{
  "id": 1001,
  "order_number": "BH-ORD-1001",
  "order_status": "pending",
  "payment_status": "pending",
  "subtotal": "4998.00",
  "delivery_fee": "50.00",
  "total_amount": "5048.00",
  "currency": "INR"
}
```

Order totals must be calculated on the server.

Order creation must use database transactions
and appropriate inventory validation.

---

## 14. Product Reviews API - Planned

| Method | Endpoint |
|--------|----------|
| GET | /api/v1/products/{id}/reviews/ |
| POST | /api/v1/products/{id}/reviews/ |
| PATCH | /api/v1/reviews/{id}/ |
| DELETE | /api/v1/reviews/{id}/ |

Rating values must be between 1 and 5.

---

## 15. Food Delivery API - Planned

| Method | Endpoint |
|--------|----------|
| GET | /api/v1/restaurants/ |
| GET | /api/v1/restaurants/{id}/ |
| GET | /api/v1/restaurants/{id}/menu/ |
| GET | /api/v1/food/items/{id}/ |
| POST | /api/v1/food/orders/ |
| GET | /api/v1/food/orders/ |
| GET | /api/v1/food/orders/{id}/ |
| POST | /api/v1/food/orders/{id}/cancel/ |

### Example Food Order

```json
{
  "restaurant_id": 1,
  "address_id": 2,
  "items": [
    {
      "food_item_id": 15,
      "quantity": 2
    }
  ],
  "payment_method": "simulation"
}
```

Delivery operations are simulated.

---

## 16. Grocery API - Planned

| Method | Endpoint |
|--------|----------|
| GET | /api/v1/grocery/products/ |
| GET | /api/v1/grocery/products/{id}/ |
| POST | /api/v1/grocery/orders/ |
| GET | /api/v1/grocery/orders/ |
| GET | /api/v1/grocery/orders/{id}/ |
| POST | /api/v1/grocery/orders/{id}/cancel/ |

The backend must validate stock availability
before confirming grocery orders.

---

## 17. Job Portal API - Planned

### Companies and Jobs

| Method | Endpoint |
|--------|----------|
| GET | /api/v1/companies/ |
| GET | /api/v1/companies/{id}/ |
| GET | /api/v1/jobs/ |
| POST | /api/v1/jobs/ |
| GET | /api/v1/jobs/{id}/ |
| PATCH | /api/v1/jobs/{id}/ |
| DELETE | /api/v1/jobs/{id}/ |

Job management requires authorized employer
or administrator permissions.

### Job Applications

| Method | Endpoint |
|--------|----------|
| GET | /api/v1/jobs/applications/ |
| POST | /api/v1/jobs/applications/ |
| GET | /api/v1/jobs/applications/{id}/ |
| POST | /api/v1/jobs/applications/{id}/withdraw/ |

### Example Job Application

```json
{
  "job_id": 501,
  "cover_letter": "I am interested in this Python developer opportunity."
}
```

### Job Search Examples

GET /api/v1/jobs/?search=python

GET /api/v1/jobs/?location=Hyderabad

GET /api/v1/jobs/?employment_type=full_time

---

## 18. Digital Wallet API - Planned

This module is an educational wallet simulation.

No real-money storage or transfers are supported.

| Method | Endpoint |
|--------|----------|
| GET | /api/v1/wallet/ |
| GET | /api/v1/wallet/transactions/ |
| GET | /api/v1/wallet/transactions/{id}/ |
| POST | /api/v1/wallet/simulate-credit/ |
| POST | /api/v1/wallet/simulate-debit/ |

### Example Wallet Response

```json
{
  "id": 1,
  "balance": "5000.00",
  "currency": "INR",
  "simulation": true
}
```

### Example Simulated Transaction

```json
{
  "amount": "500.00",
  "description": "Demo wallet transaction"
}
```

Simulation endpoints require authentication,
authorization and server-side validation.

Transactions must be atomic and idempotent.

---

## 19. Hotel Booking API - Planned

| Method | Endpoint |
|--------|----------|
| GET | /api/v1/hotels/ |
| GET | /api/v1/hotels/{id}/ |
| GET | /api/v1/hotels/{id}/rooms/ |
| GET | /api/v1/rooms/{id}/availability/ |
| POST | /api/v1/bookings/ |
| GET | /api/v1/bookings/ |
| GET | /api/v1/bookings/{id}/ |
| POST | /api/v1/bookings/{id}/cancel/ |

### Example Booking Request

```json
{
  "room_id": 10,
  "check_in_date": "2027-03-10",
  "check_out_date": "2027-03-12",
  "number_of_guests": 2
}
```

The backend must prevent overlapping
confirmed reservations for the same room.

All bookings are initially simulated.

---

## 20. Healthcare API - Planned

This module supports educational appointment
scheduling simulations only.

| Method | Endpoint |
|--------|----------|
| GET | /api/v1/hospitals/ |
| GET | /api/v1/hospitals/{id}/ |
| GET | /api/v1/doctors/ |
| GET | /api/v1/doctors/{id}/ |
| GET | /api/v1/doctors/{id}/availability/ |
| POST | /api/v1/appointments/ |
| GET | /api/v1/appointments/ |
| GET | /api/v1/appointments/{id}/ |
| POST | /api/v1/appointments/{id}/cancel/ |

### Example Appointment Request

```json
{
  "doctor_id": 25,
  "appointment_start": "2027-03-10T10:00:00+05:30"
}
```

The backend must validate appointment availability.

Real medical records will not be collected
in the initial portfolio implementation.

---

## 21. Notification API - Planned

| Method | Endpoint |
|--------|----------|
| GET | /api/v1/notifications/ |
| GET | /api/v1/notifications/{id}/ |
| PATCH | /api/v1/notifications/{id}/ |
| POST | /api/v1/notifications/mark-all-read/ |
| DELETE | /api/v1/notifications/{id}/ |

### Example Notification

```json
{
  "id": 1,
  "title": "Order Confirmed",
  "message": "Your demo order has been confirmed.",
  "notification_type": "order",
  "is_read": false
}
```

---

## 22. Customer Support API - Planned

| Method | Endpoint |
|--------|----------|
| GET | /api/v1/support/tickets/ |
| POST | /api/v1/support/tickets/ |
| GET | /api/v1/support/tickets/{id}/ |
| GET | /api/v1/support/tickets/{id}/messages/ |
| POST | /api/v1/support/tickets/{id}/messages/ |
| POST | /api/v1/support/tickets/{id}/close/ |

### Example Support Ticket

```json
{
  "subject": "Order assistance",
  "description": "I need help with my demo order.",
  "priority": "medium"
}
```

---

## 23. Artificial Intelligence API - Planned

| Method | Endpoint |
|--------|----------|
| POST | /api/v1/ai/chat/ |
| GET | /api/v1/ai/conversations/ |
| POST | /api/v1/ai/conversations/ |
| GET | /api/v1/ai/conversations/{id}/ |
| DELETE | /api/v1/ai/conversations/{id}/ |
| GET | /api/v1/ai/recommendations/products/ |
| GET | /api/v1/ai/recommendations/jobs/ |
| POST | /api/v1/ai/search/ |

### AI Chat Request

```json
{
  "conversation_id": 1,
  "message": "Show me Python developer jobs."
}
```

### Example AI Chat Response

```json
{
  "conversation_id": 1,
  "message": "You can explore Python developer roles in the job portal.",
  "status": "completed"
}
```

AI responses are generated dynamically and
must not be treated as guaranteed facts.

### AI Service Architecture

```mermaid
flowchart TD
    A[React Frontend] --> B[Django REST API]
    B --> C[Authentication and Validation]
    C --> D[FastAPI AI Service]
    D --> E[AI Orchestration]
    E --> F[LLM Provider]
    F --> G[Response Validation]
    G --> B
    B --> A
```

---

## 24. Dashboard API - Planned

| Method | Endpoint |
|--------|----------|
| GET | /api/v1/dashboard/summary/ |
| GET | /api/v1/dashboard/orders/ |
| GET | /api/v1/dashboard/bookings/ |
| GET | /api/v1/dashboard/applications/ |
| GET | /api/v1/dashboard/activity/ |

Dashboard responses must include only
resources authorized for the current user.

---

## 25. Administration API - Planned

| Method | Endpoint |
|--------|----------|
| GET | /api/v1/admin/users/ |
| GET | /api/v1/admin/orders/ |
| GET | /api/v1/admin/analytics/ |
| GET | /api/v1/admin/audit-logs/ |
| GET | /api/v1/admin/system-status/ |

All administration endpoints require
explicit administrative permissions.

---

## 26. Pagination

Django REST Framework page-number pagination
will be used for applicable list endpoints.

Default page size: 20

Example request:

GET /api/v1/products/?page=1

Example response:

```json
{
  "count": 100,
  "next": "http://localhost:8000/api/v1/products/?page=2",
  "previous": null,
  "results": [
    {
      "id": 101,
      "name": "Demo Product",
      "price": "999.00"
    }
  ]
}
```

---

## 27. Filtering and Search

Planned query parameters include:

| Parameter | Purpose |
|-----------|---------|
| search | Keyword search |
| category | Category filtering |
| location | Location filtering |
| min_price | Minimum price |
| max_price | Maximum price |
| ordering | Sort results |
| page | Page number |
| status | Status filtering |

Allowed filters will be defined separately
for each API resource.

---

## 28. Error Response Format

Initial Django REST Framework error example:

```json
{
  "detail": "Authentication credentials were not provided."
}
```

Example validation error:

```json
{
  "email": [
    "Enter a valid email address."
  ]
}
```

A unified custom error format may be introduced
later after implementing an exception handler.

Internal stack traces must not be exposed
in production API responses.

---

## 29. API Authentication Workflow

```mermaid
sequenceDiagram
    participant U as User
    participant R as React
    participant D as Django API

    U->>R: Enter credentials
    R->>D: POST /api/auth/token/
    D-->>R: Access and refresh tokens
    R->>D: Authenticated API request
    D-->>R: Protected response
    R->>D: Refresh expired access token
    D-->>R: New access token
```

---

## 30. API Security Requirements

- Use HTTPS in production.
- Validate all request data.
- Apply authentication where required.
- Enforce object-level permissions.
- Restrict administrative endpoints.
- Implement rate limiting.
- Prevent unauthorized resource access.
- Use secure password hashing.
- Protect API credentials.
- Validate uploaded files.
- Prevent sensitive data exposure.
- Restrict CORS origins.
- Implement transaction idempotency.
- Record appropriate security audit events.

Frontend feature flags must never replace
backend authentication and authorization.

---

## 31. API Testing Strategy

### Functional Testing

- Verify HTTP status codes.
- Validate response data.
- Test resource creation.
- Test resource updates.
- Test resource deletion.
- Test pagination and filtering.

### Security Testing

- Test unauthenticated requests.
- Test expired access tokens.
- Test invalid refresh tokens.
- Test unauthorized resource access.
- Test administrative permissions.
- Test malformed input.
- Test rate limiting.

### Integration Testing

- React and Django integration
- Django and PostgreSQL integration
- Redis and Celery integration
- Django and FastAPI integration

---

## 32. API Documentation Tools

Swagger UI:

http://localhost:8000/api/docs/

ReDoc:

http://localhost:8000/api/redoc/

OpenAPI schema:

http://localhost:8000/api/schema/

These URLs require the Django backend
to be running.

---

## 33. Example API Testing Commands

Health check:

```bash
curl http://localhost:8000/api/health/
```

Protected API example:

```bash
curl \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  http://localhost:8000/api/v1/orders/
```

The protected business endpoint above
is planned and is not implemented yet.

---

## 34. API Development Roadmap

- [x] Initial REST API configuration
- [x] JWT endpoint configuration
- [x] OpenAPI configuration
- [x] Axios API service
- [x] Initial API design documentation
- [ ] Verify existing endpoints
- [ ] Implement registration API
- [ ] Implement user profile API
- [ ] Implement product APIs
- [ ] Implement shopping cart APIs
- [ ] Implement order APIs
- [ ] Implement food delivery APIs
- [ ] Implement grocery APIs
- [ ] Implement job portal APIs
- [ ] Implement wallet simulation APIs
- [ ] Implement hotel booking APIs
- [ ] Implement healthcare APIs
- [ ] Implement notification APIs
- [ ] Implement customer support APIs
- [ ] Implement AI APIs
- [ ] Implement dashboard APIs
- [ ] Implement administration APIs
- [ ] Implement API rate limiting
- [ ] Complete automated API testing
- [ ] Deploy production API

---

## 35. Developer

James Alladi

Python Full-Stack Development
and Artificial Intelligence Project.

GitHub:
https://github.com/JAMESAlladi

Repository:
https://github.com/JAMESAlladi/BharatOne-Python-FullStack

---

## 36. License

MIT License.

---

BharatOne - One India. One Platform.
