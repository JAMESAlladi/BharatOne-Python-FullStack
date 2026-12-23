
# BharatOne - Shopping Cart and Wishlist Management

## 1. Overview

The Shopping Cart and Wishlist module is a core component
of the BharatOne digital super application.

It enables authenticated customers to manage shopping carts,
save products for future purchases, update quantities,
calculate discounts, and move products from wishlists
to shopping carts.

## 2. Module Information

| Information | Details |
|---|---|
| Application | BharatOne |
| Module | Shopping Cart and Wishlist |
| Version | 1.0.0 |
| Development Day | Day 5 |
| Developer | James Alladi |
| Backend | Django REST Framework |
| Database | PostgreSQL |
| Authentication | JWT |
| License | MIT |

## 3. Key Features

- Customer-specific shopping carts
- Customer-specific wishlists
- Add products to cart
- Update product quantities
- Remove individual products
- Clear shopping carts
- Automatic price calculations
- Automatic discount calculations
- Inventory availability validation
- Product availability validation
- Currency validation
- Wishlist notes
- Move wishlist products to cart
- Duplicate product prevention
- Soft deletion and restoration
- JWT authentication
- Role-based authorization
- Customer data isolation
- Atomic database transactions
- Automated testing
- Swagger API documentation

## 4. Technology Stack

- Python
- Django
- Django REST Framework
- PostgreSQL
- Simple JWT
- Django ORM
- drf-spectacular
- Swagger UI
- Git
- GitHub Actions
- GitHub Codespaces
- Visual Studio Code

## 5. Module Directory Structure

```text
cart/
├── __init__.py
├── apps.py
├── models.py
├── validators.py
├── services.py
├── serializers.py
├── views.py
├── permissions.py
├── urls.py
├── admin.py
├── README.md
├── migrations/
│   ├── __init__.py
│   └── 0001_initial.py
└── tests/
    ├── __init__.py
    ├── test_models.py
    ├── test_validators.py
    ├── test_services.py
    ├── test_serializers.py
    ├── test_api.py
    └── test_permissions.py
```

## 6. System Architecture

```mermaid
flowchart TD
    A[Client Application] --> B[REST API]
    B --> C[JWT Authentication]
    C --> D[Customer Permissions]
    D --> E[Serializers]
    E --> F[Service Layer]
    F --> G[Business Validators]
    G --> H[Django ORM]
    H --> I[(PostgreSQL)]
```

## 7. Database Models

The module contains four primary database models.

| Model | Database Table |
|---|---|
| Cart | shopping_carts |
| CartItem | shopping_cart_items |
| Wishlist | wishlists |
| WishlistItem | wishlist_items |

## 8. Database Relationships

```mermaid
erDiagram
    USER ||--o| CART : owns
    USER ||--o| WISHLIST : owns
    CART ||--o{ CART_ITEM : contains
    WISHLIST ||--o{ WISHLIST_ITEM : contains
    PRODUCT ||--o{ CART_ITEM : references
    PRODUCT ||--o{ WISHLIST_ITEM : references
```

Each customer can have one shopping cart and one wishlist.

Each shopping cart or wishlist can contain multiple
different products.

## 9. Shopping Cart Model

The Cart model manages customer shopping cart information.

### Features

- Unique customer relationship
- Currency management
- Total product quantity
- Unique product count
- Original subtotal
- Total discount
- Final cart amount
- Empty cart detection
- UUID primary key
- Creation and modification timestamps

## 10. Shopping Cart Item Model

The CartItem model manages individual products inside
a shopping cart.

### Features

- Product relationship
- Quantity management
- Original unit price
- Discounted unit price
- Product subtotal
- Total price
- Discount amount
- Available inventory
- Product availability
- Duplicate product prevention

## 11. Wishlist Model

The Wishlist model manages products saved by customers
for future purchases.

### Features

- Unique customer relationship
- Wishlist name
- Wishlist description
- Saved product count
- Empty wishlist detection
- Soft deletion support

## 12. Wishlist Item Model

The WishlistItem model represents an individual saved product.

### Features

- Product relationship
- Customer notes
- Original price
- Current selling price
- Discount percentage
- Sale status
- Product availability
- Duplicate prevention

## 13. Business Validation Rules

| Rule | Requirement |
|---|---|
| Minimum quantity | 1 |
| Maximum quantity | 100 |
| Supported currency | INR |
| Product status | Published |
| Product activity | Active |
| Seller activity | Active |
| Seller role | Seller |
| Original price | Greater than zero |
| Discount price | Positive and not above original price |
| Wishlist notes | Maximum 500 characters |

Products must also belong to active, non-deleted categories
and, when applicable, active, non-deleted brands.

## 14. Inventory Management

Available stock is calculated using:

```text
Available Stock = Total Stock - Reserved Stock
```

Negative available stock is treated as zero.

Example:

| Inventory | Quantity |
|---|---:|
| Total stock | 100 |
| Reserved stock | 25 |
| Available stock | 75 |

Cart operations reject quantities exceeding available stock.

Wishlist operations may save out-of-stock products.

Adding products to a cart does not reserve inventory.

## 15. Pricing and Discount Calculations

```text
Subtotal = Original Unit Price × Quantity

Total Price = Selling Unit Price × Quantity

Discount Amount = Subtotal - Total Price
```

### Demonstration

| Description | Amount |
|---|---:|
| Product | Samsung Galaxy S24 |
| Original price | INR 75,000 |
| Selling price | INR 60,000 |
| Quantity | 5 |
| Subtotal | INR 375,000 |
| Discount | INR 75,000 |
| Total amount | INR 300,000 |

These values are development demonstration prices.

## 16. Service Layer

The service layer separates business logic from API views.

### CartService

- get_or_create_cart()
- add_item()
- update_quantity()
- remove_item()
- clear_cart()
- get_cart_summary()

### WishlistService

- get_or_create_wishlist()
- add_item()
- remove_item()
- clear_wishlist()
- move_to_cart()
- get_wishlist_summary()

Database transactions protect multi-step operations
from partial updates.

## 17. Shopping Cart REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/v1/cart/ | Retrieve shopping cart |
| POST | /api/v1/cart/items/ | Add product |
| PATCH | /api/v1/cart/items/{item_id}/ | Update quantity |
| DELETE | /api/v1/cart/items/{item_id}/ | Remove product |
| DELETE | /api/v1/cart/clear/ | Clear shopping cart |
| GET | /api/v1/cart/summary/ | Retrieve cart summary |

## 18. Wishlist REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/v1/cart/wishlist/ | Retrieve wishlist |
| POST | /api/v1/cart/wishlist/items/ | Add saved product |
| DELETE | /api/v1/cart/wishlist/items/{item_id}/ | Remove saved product |
| DELETE | /api/v1/cart/wishlist/clear/ | Clear wishlist |
| POST | /api/v1/cart/wishlist/items/{item_id}/move-to-cart/ | Move product to cart |
| GET | /api/v1/cart/wishlist/summary/ | Retrieve wishlist summary |

## 19. Add Product to Cart

### Request

```http
POST /api/v1/cart/items/
Authorization: Bearer YOUR_ACCESS_TOKEN
Content-Type: application/json
```

```json
{
    "product_id": "PRODUCT_UUID",
    "quantity": 2
}
```

### Expected HTTP Status

```text
200 OK
```

Adding an existing active cart product increases
its current quantity.

## 20. Update Cart Quantity

### Request

```http
PATCH /api/v1/cart/items/ITEM_UUID/
Authorization: Bearer YOUR_ACCESS_TOKEN
Content-Type: application/json
```

```json
{
    "quantity": 5
}
```

The PATCH operation replaces the existing quantity.

## 21. Cart Summary Response

Example response:

```json
{
    "cart_id": "CART_UUID",
    "currency": "INR",
    "total_items": 5,
    "unique_items": 1,
    "subtotal": "375000.00",
    "total_discount": "75000.00",
    "total_amount": "300000.00",
    "is_empty": false
}
```

## 22. Add Product to Wishlist

### Request

```http
POST /api/v1/cart/wishlist/items/
Authorization: Bearer YOUR_ACCESS_TOKEN
Content-Type: application/json
```

```json
{
    "product_id": "PRODUCT_UUID",
    "notes": "Buy during festival sale"
}
```

## 23. Move Wishlist Product to Cart

### Request

```http
POST /api/v1/cart/wishlist/items/ITEM_UUID/move-to-cart/
Authorization: Bearer YOUR_ACCESS_TOKEN
Content-Type: application/json
```

```json
{
    "quantity": 1
}
```

### Transaction Workflow

```mermaid
flowchart TD
    A[Wishlist Product] --> B[Validate Ownership]
    B --> C[Validate Product and Inventory]
    C --> D{Validation Successful?}
    D -->|Yes| E[Add Product to Cart]
    E --> F[Soft Delete Wishlist Item]
    F --> G[Commit Transaction]
    D -->|No| H[Rollback Transaction]
    H --> I[Preserve Wishlist Item]
```

## 24. Authentication

All shopping cart and wishlist endpoints require
JWT authentication.

### Login Endpoint

```text
POST /api/v1/auth/login/
```

### Authorization Header

```text
Authorization: Bearer YOUR_ACCESS_TOKEN
```

Access tokens and refresh tokens must never be
committed to GitHub.

## 25. Role-Based Access Control

| Role | Cart API Access |
|---|---|
| Customer | Allowed |
| Seller | Denied |
| Employer | Denied |
| Restaurant Manager | Denied |
| Hotel Manager | Denied |
| Healthcare Provider | Denied |
| Support Agent | Denied |
| Administrator | Denied |

Administrators can inspect records through the
restricted Django administration interface.

## 26. Security Features

- JWT authentication
- Active customer validation
- Customer ownership validation
- Customer data isolation
- Server-controlled pricing
- UUID-based resource identifiers
- Input validation
- Database uniqueness constraints
- Quantity restrictions
- Atomic transactions
- Refresh token blacklisting
- Environment-based configuration

Customer identity is obtained from the authenticated
request rather than client-submitted user IDs.

## 27. Soft Deletion

Cart and wishlist items are soft-deleted instead of
being immediately removed from the database.

Soft-deleted items are excluded from active API responses.

Adding a previously removed product can restore
the existing database record.

## 28. HTTP Response Codes

| Status | Meaning |
|---|---|
| 200 | Successful operation |
| 204 | Successful deletion |
| 400 | Invalid request or unavailable item |
| 401 | Authentication required or invalid token |
| 403 | Insufficient permissions |
| 404 | Route not found |
| 405 | Unsupported HTTP method |

## 29. Django Administration

The module provides read-only administration interfaces
for the following models:

- Cart
- CartItem
- Wishlist
- WishlistItem

Access is restricted to superusers.

## 30. Automated Testing

The module includes six automated testing categories.

| Test Category | Test Cases |
|---|---:|
| Model testing | 40 |
| Business validator testing | 46 |
| Service layer testing | 51 |
| Serializer testing | 51 |
| REST API testing | 40 |
| Security and permission testing | 35 |
| Total | 263 |

### Verified Local Test Result

```text
Ran 263 tests in 9.296s

OK
```

All 263 cart and wishlist tests passed during
the recorded local test execution.

## 31. Running Automated Tests

Activate the virtual environment from the project root.

```bash
source .venv/bin/activate
```

Start PostgreSQL in the development Codespace.

```bash
sudo service postgresql start
```

Navigate to the backend.

```bash
cd backend
```

Run module tests.

```bash
python manage.py test apps.cart.tests --verbosity=2
```

Run all application tests.

```bash
python manage.py test apps --verbosity=2
```

## 32. Continuous Integration

GitHub Actions provides automated backend verification.

The workflow includes:

- Python environment configuration
- PostgreSQL service initialization
- Dependency installation
- Django system checks
- Migration consistency checks
- Database migrations
- Automated test execution
- Coverage reporting
- Coverage artifact generation

Workflow location:

```text
.github/workflows/backend-tests.yml
```

## 33. Swagger API Documentation

Start the Django development server.

```bash
python manage.py runserver 0.0.0.0:8000
```

Open Swagger UI:

http://127.0.0.1:8000/api/docs/

Open ReDoc:

http://127.0.0.1:8000/api/redoc/

The development server should not be publicly exposed.

## 34. Live API Verification

The following operations were confirmed during
development testing:

- Customer JWT login
- Add product to shopping cart
- Retrieve shopping cart
- Update product quantity
- Retrieve cart summary
- Add product to wishlist
- Move wishlist product to cart
- Remove cart product
- Clear cart and wishlist
- Customer logout
- Revoked refresh token rejection

Live requests were executed using Python requests
against the running Django backend.

## 35. Performance Considerations

Current implementation includes:

- Database uniqueness constraints
- Database indexes inherited from core models
- Related-object loading
- Transaction-based cart updates
- Server-side validation

Further performance profiling and query optimization
are planned.

## 36. Current Limitations

- Shopping carts do not reserve inventory.
- Concurrent checkout protection is not implemented.
- Prices are calculated using current product prices.
- Cart totals may include unavailable products.
- Checkout and payment processing are not implemented.
- Tax and delivery calculations are not implemented.
- Guest shopping carts are not supported.
- React shopping cart interfaces are pending.
- Existing JWT access tokens may remain valid
  until expiration after logout.

## 37. Future Enhancements

- Guest cart management
- Cart merging after authentication
- Redis-based cart caching
- Coupon and promotional codes
- Product recommendations
- Abandoned cart notifications
- Real-time inventory updates
- Checkout inventory reservation
- Order creation
- Payment gateway integration
- Delivery charge calculations
- Shopping cart analytics
- React frontend integration

## 38. Development Status

- [x] Application initialization
- [x] Application configuration
- [x] Django settings integration
- [x] Shopping cart model
- [x] Shopping cart item model
- [x] Wishlist model
- [x] Wishlist item model
- [x] Business validators
- [x] Service layer
- [x] Django administration
- [x] PostgreSQL migrations
- [x] REST API serializers
- [x] REST API endpoints
- [x] Authentication and permissions
- [x] Automated testing
- [x] GitHub Actions verification
- [x] Swagger discovery and live API verification
- [x] Module documentation

## 39. Author

James Alladi

Python Full Stack Development
Artificial Intelligence and Machine Learning

GitHub:

https://github.com/JAMESAlladi

## 40. License

This project is distributed under the MIT License.

---

Part of the BharatOne AI-Powered Digital Super Application.

Day 5 - Shopping Cart and Wishlist Management.
