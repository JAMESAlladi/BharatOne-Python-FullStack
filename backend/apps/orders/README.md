
# BharatOne - Order Management and Checkout System

## 1. Overview

The BharatOne Order Management System provides a transactional
e-commerce checkout and order management backend built using
Django, Django REST Framework and PostgreSQL.

The module supports customer shipping addresses, checkout,
order tracking, inventory reservations, administrator
confirmation, order cancellation and ownership protection.

## 2. Technology Stack

- Python
- Django
- Django REST Framework
- PostgreSQL
- Simple JWT Authentication
- Django ORM
- drf-spectacular
- Swagger UI
- GitHub Actions
- Django Test Framework

## 3. Core Features

- Customer shipping address management
- Default shipping address selection
- Shopping cart checkout
- Unique order number generation
- Duplicate checkout prevention
- Idempotency key validation
- Product price snapshots
- Shipping address snapshots
- Order amount calculation
- Inventory reservation
- Administrator order confirmation
- Automatic inventory deduction
- Order cancellation
- Automatic inventory restoration
- Order status history
- Customer order ownership validation
- Role-based access control
- Transactional database operations
- REST API documentation
- Automated testing

## 4. Application Structure

```text
orders/
├── __init__.py
├── apps.py
├── models.py
├── validators.py
├── services.py
├── checkout.py
├── inventory.py
├── admin.py
├── serializers.py
├── views.py
├── urls.py
├── permissions.py
├── migrations/
│   ├── __init__.py
│   └── 0001_initial.py
├── tests/
│   ├── __init__.py
│   ├── test_models.py
│   ├── test_validators.py
│   ├── test_services.py
│   ├── test_checkout.py
│   ├── test_inventory.py
│   ├── test_serializers.py
│   ├── test_api.py
│   └── test_permissions.py
└── README.md
```

## 5. Database Models

### ShippingAddress

Stores customer delivery addresses.

Features:

- Customer association
- Contact information
- Home, work and other address types
- Indian postal code validation
- Default address management
- Soft deletion

### Order

Stores customer purchase information.

Features:

- UUID primary key
- Unique order number
- Customer association
- Shipping address snapshot
- Idempotency key
- Order status
- Payment status
- Payment method
- Financial totals
- Order lifecycle timestamps

### OrderItem

Stores individual purchased products.

Features:

- Product association
- Seller association
- Product information snapshot
- Quantity
- Original unit price
- Selling unit price
- Discount calculation
- Order item total

### OrderStatusHistory

Records order lifecycle transitions.

Features:

- Previous status
- New status
- Status change timestamp
- Responsible user
- Status notes
- Customer visibility controls

### InventoryReservation

Manages inventory allocated to customer orders.

Features:

- Inventory association
- Order item association
- Reserved quantity
- Reservation expiration
- Confirmation timestamp
- Release timestamp
- Reservation status

## 6. Database Tables

| Model | Database Table |
|---|---|
| ShippingAddress | shipping_addresses |
| Order | orders |
| OrderItem | order_items |
| OrderStatusHistory | order_status_history |
| InventoryReservation | inventory_reservations |

## 7. Order Lifecycle

```text
Pending
   |
Confirmed
   |
Processing
   |
Packed
   |
Shipped
   |
Out for Delivery
   |
Delivered
   |
Returned
```

Eligible pending, confirmed and processing orders
can transition to cancelled, subject to payment
and cancellation validation.

## 8. Payment Status

The order model supports the following payment states:

- Pending
- Paid
- Failed
- Refunded
- Partially Refunded

The current checkout implementation supports simulated
Cash on Delivery only.

Online payment integration is planned for Day 7.

## 9. Checkout Workflow

```text
Customer Authentication
        |
Shipping Address Validation
        |
Shopping Cart Validation
        |
Product and Stock Validation
        |
Idempotency Validation
        |
Order Amount Calculation
        |
Order Creation
        |
Order Item Creation
        |
Inventory Reservation
        |
Order History Creation
        |
Shopping Cart Cleanup
        |
Checkout Response
```

Checkout operations use database transactions to
reduce the risk of partial order creation.

## 10. Idempotency

Each checkout request requires a unique idempotency key.

Repeating a successful checkout request with the same
customer, key and matching request parameters returns
the existing order.

This prevents duplicate order creation during retries.

## 11. Inventory Management

Inventory reservations are created during checkout.

The default reservation duration is 30 minutes.

When an administrator confirms an order:

- Reserved inventory is converted into purchased stock.
- Physical inventory quantity is reduced.
- Reserved quantity is reduced.
- Reservation status becomes confirmed.

When an eligible order is cancelled:

- Reserved inventory is released.
- Previously deducted stock is restored when applicable.
- Reservation status becomes released.
- Order status becomes cancelled.

Reservation expiration services are implemented.
Automatic background scheduling is planned.

## 12. REST API Endpoints

Base URL:

```text
/api/v1/commerce/
```

### Shipping Address APIs

| Method | Endpoint | Description |
|---|---|---|
| GET | addresses/ | List addresses |
| POST | addresses/ | Create address |
| GET | addresses/{id}/ | Retrieve address |
| PATCH | addresses/{id}/ | Update address |
| DELETE | addresses/{id}/ | Delete address |
| POST | addresses/{id}/default/ | Set default address |

### Checkout APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | checkout/ | Create order |

### Customer Order APIs

| Method | Endpoint | Description |
|---|---|---|
| GET | orders/ | List customer orders |
| GET | orders/{id}/ | Retrieve order |
| GET | orders/number/{number}/ | Retrieve by order number |
| GET | orders/{id}/items/ | Retrieve order items |
| GET | orders/{id}/history/ | Retrieve status history |
| GET | orders/{id}/summary/ | Retrieve order summary |
| POST | orders/{id}/cancel/ | Cancel order |

### Administrator APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | admin/{id}/confirm/ | Confirm order |
| PATCH | admin/{id}/status/ | Update order status |

## 13. Checkout Request Example

```json
{
  "shipping_address_id": "<address-uuid>",
  "idempotency_key": "<unique-uuid>",
  "payment_method": "cod",
  "customer_notes": "Please deliver carefully."
}
```

## 14. Cancellation Request Example

```json
{
  "reason": "Customer requested cancellation."
}
```

## 15. Authentication

Protected endpoints require JWT authentication.

```text
Authorization: Bearer <access_token>
```

Authentication endpoints:

```text
POST /api/v1/auth/login/
POST /api/v1/auth/token/refresh/
POST /api/v1/auth/logout/
```

Never commit passwords, access tokens or refresh tokens
to the repository.

## 16. Security

Implemented security controls include:

- JWT authentication
- Active customer validation
- Superuser authorization
- Shipping address ownership validation
- Order ownership validation
- Input validation
- Transactional checkout
- Database row locking
- Database integrity constraints
- Generic errors for inaccessible orders
- Refresh token blacklisting

These controls do not constitute a comprehensive
production security audit.

## 17. Automated Testing

The order module contains 416 automated tests.

| Test Module | Tests |
|---|---:|
| Models | 54 |
| Validators | 53 |
| Services | 46 |
| Checkout | 53 |
| Inventory | 47 |
| Serializers | 65 |
| API | 49 |
| Permissions | 49 |
| Total | 416 |

Run order module tests:

```bash
python manage.py test apps.orders --verbosity=2
```

Run all application tests:

```bash
python manage.py test apps --verbosity=2
```

## 18. Database Migrations

```bash
python manage.py makemigrations orders
python manage.py migrate
python manage.py showmigrations orders
```

Check for missing migrations:

```bash
python manage.py makemigrations --check --dry-run
```

## 19. Live API Verification

Development verification checklist:

- [x] Django server startup
- [x] Customer JWT authentication
- [x] Shipping address creation
- [x] Shipping address retrieval
- [x] Shipping address update
- [x] Add product to cart
- [x] Checkout and order creation
- [x] Duplicate checkout prevention
- [x] Order details retrieval
- [x] Order summary and history
- [x] Administrator confirmation
- [x] Inventory deduction
- [x] Cancellation and stock restoration
- [x] Order ownership protection
- [x] Final verification and credential cleanup

Results are based on development testing and
reported manual verification.

## 20. Inventory Test Scenario

Product: Samsung Galaxy S24

| Stage | Stock | Reserved | Available |
|---|---:|---:|---:|
| Before checkout | 100 | 25 | 75 |
| After checkout | 100 | 27 | 73 |
| After confirmation | 98 | 25 | 73 |
| After cancellation | 100 | 25 | 75 |

The scenario demonstrates the expected reservation,
deduction and restoration behaviour for two units.

## 21. Continuous Integration

GitHub Actions provides automated backend verification.

The workflow includes:

- Python environment setup
- PostgreSQL service initialization
- Dependency installation
- Django system checks
- Migration consistency checks
- Database migrations
- Automated application tests
- Coverage reporting
- Test coverage artifacts

Day 6 verification:

- Workflow: BharatOne Backend CI
- Run: #106
- Result: Passed

## 22. API Documentation

Start the Django development server:

```bash
python manage.py runserver 0.0.0.0:8000
```

Swagger UI:

```text
http://127.0.0.1:8000/api/docs/
```

ReDoc:

```text
http://127.0.0.1:8000/api/redoc/
```

OpenAPI schema:

```text
http://127.0.0.1:8000/api/schema/
```

## 23. Current Limitations

- Cash on Delivery is simulated.
- Real payment processing is not implemented.
- Tax calculation currently returns zero.
- Shipping charges currently return zero.
- Automatic reservation expiration scheduling is pending.
- Additional concurrency and load testing is required.
- Inaccessible orders currently return HTTP 400.
- Swagger authentication troubleshooting remains pending.
- Customer-visible status history requires further refinement.
- Production deployment and security hardening are pending.

## 24. Future Enhancements

- Razorpay payment gateway integration
- Payment webhook verification
- Payment transaction management
- Refund processing
- Automated inventory expiration
- Shipping provider integration
- Order tracking notifications
- Invoice generation
- Seller order dashboard
- Customer order management frontend
- Order analytics

## 25. Development Roadmap

| Day | Module |
|---|---|
| Day 1 | Project Initialization |
| Day 2 | Authentication and User Management |
| Day 3 | Core Backend Infrastructure |
| Day 4 | Product and Category Management |
| Day 5 | Shopping Cart and Wishlist |
| Day 6 | Order Management and Checkout |
| Day 7 | Payment Gateway Integration |
| Day 8 | Shipping and Delivery |
| Day 9 | Product Reviews and Ratings |
| Day 10 | E-commerce Frontend |

## 26. Author

James Alladi

GitHub: https://github.com/JAMESAlladi

Project: BharatOne - AI-Powered Digital Super App

## 27. License

MIT License

## 28. Project Status

Day 6 - Order Management and Checkout System

Development implementation and verification completed.

BharatOne is an educational full-stack portfolio project.
It does not process real purchases, payments or shipments.
