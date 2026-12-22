
# BharatOne — E-commerce Product Catalog

## 1. Overview

The BharatOne Product Catalog is a modular e-commerce backend
application built using Django, Django REST Framework and
PostgreSQL.

It provides product discovery, category management, brand
management, inventory tracking, pricing, discounts, advanced
search, filtering and sorting.

## 2. Development Status

- Product catalog backend implemented
- PostgreSQL database integrated
- Public REST APIs implemented
- Automated product tests passed
- GitHub Actions CI integrated
- Swagger API documentation available
- Frontend integration planned

## 3. Key Features

- Hierarchical product categories
- Brand management
- Product catalog management
- Unique product SKUs
- UUID-based primary keys
- Product image management
- Inventory management
- Stock reservation tracking
- Low-stock detection
- Product pricing
- Discount calculation
- Featured products
- Advanced product search
- Category and brand filtering
- Price range filtering
- Stock availability filtering
- Discount filtering
- Product sorting
- API pagination
- Soft deletion
- Django administration
- Automated testing

## 4. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Django | Backend framework |
| Django REST Framework | REST API development |
| PostgreSQL | Relational database |
| Django Filter | Advanced filtering |
| drf-spectacular | OpenAPI documentation |
| Swagger UI | Interactive API testing |
| GitHub Actions | Continuous integration |
| Coverage.py | Code coverage reporting |
| GitHub Codespaces | Development environment |

## 5. Application Structure

```text
products/
├── __init__.py
├── apps.py
├── models.py
├── admin.py
├── serializers.py
├── views.py
├── filters.py
├── urls.py
├── README.md
├── migrations/
│   ├── __init__.py
│   └── 0001_initial.py
└── tests/
    ├── __init__.py
    ├── test_models.py
    ├── test_serializers.py
    ├── test_api.py
    ├── test_filters.py
    └── test_permissions.py
```

## 6. Database Models

| Model | Database Table |
|---|---|
| Category | product_categories |
| Brand | product_brands |
| Product | products |
| ProductImage | product_images |
| Inventory | product_inventory |

## 7. Database Relationships

- Category supports parent-child relationships.
- Category has multiple products.
- Brand has multiple products.
- Seller has multiple products.
- Product has multiple product images.
- Product has a one-to-one inventory relationship.

## 8. Category Management

Categories organize products into hierarchical groups.

Example categories:

- Electronics
- Fashion
- Grocery
- Home and Kitchen
- Books
- Sports
- Beauty
- Furniture

## 9. Brand Management

The brand model supports:

- Brand name
- Unique slug
- Description
- Logo
- Website
- Country of origin
- Featured status
- Active status

## 10. Product Management

The product model supports:

- Product name
- Unique slug
- SKU
- Category
- Brand
- Seller
- Description
- Short description
- Original price
- Discount price
- Selling price
- Currency
- Publication status
- Featured status
- JSON specifications

## 11. Product Image Management

Product images support:

- Multiple images per product
- Primary product image
- Alternative text
- Image captions
- Display ordering

Physical image upload and storage integration require
additional end-to-end verification.

## 12. Inventory Management

Inventory supports:

- Total quantity
- Reserved quantity
- Available stock
- Low-stock threshold
- Warehouse location
- Stock availability status

Available quantity:

```text
Available Quantity = Quantity - Reserved Quantity
```

## 13. Pricing and Discounts

Example:

```text
Original Price: INR 75,000
Discount Price: INR 60,000
Selling Price: INR 60,000
Discount: 20%
```

Discount formula:

```text
Discount Percentage =
((Original Price - Selling Price) / Original Price) * 100
```

## 14. REST API Base URL

```text
/api/v1/catalog/
```

## 15. REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/v1/catalog/ | Catalog API root |
| GET | /api/v1/catalog/categories/ | List categories |
| GET | /api/v1/catalog/categories/{slug}/ | Category details |
| GET | /api/v1/catalog/brands/ | List brands |
| GET | /api/v1/catalog/brands/{slug}/ | Brand details |
| GET | /api/v1/catalog/products/ | List products |
| GET | /api/v1/catalog/products/{slug}/ | Product details |

## 16. Product Search

Search by product name, SKU, description, category or brand.

Example:

```text
/api/v1/catalog/products/?search=Samsung
```

## 17. Product Filtering

| Parameter | Example |
|---|---|
| category | electronics |
| brand | samsung |
| min_price | 50000 |
| max_price | 70000 |
| is_featured | true |
| in_stock | true |
| on_sale | true |

Example:

```text
/api/v1/catalog/products/?category=electronics&brand=samsung
```

## 18. Product Sorting

Supported ordering fields:

- name
- price
- effective_price
- created_at
- updated_at

Ascending price:

```text
/api/v1/catalog/products/?ordering=effective_price
```

Descending price:

```text
/api/v1/catalog/products/?ordering=-effective_price
```

## 19. Pagination

The catalog uses Django REST Framework page-number pagination.

Default page size: 20 products.

Example:

```text
/api/v1/catalog/products/?page=1
```

## 20. Combined Search and Filtering

```text
/api/v1/catalog/products/?search=Samsung&category=electronics&brand=samsung&min_price=50000&max_price=70000&is_featured=true&in_stock=true&on_sale=true&ordering=effective_price&page=1
```

## 21. Example Product Response

```json
{
  "name": "Samsung Galaxy S24",
  "slug": "samsung-galaxy-s24",
  "sku": "SAM-S24-001",
  "category_name": "Electronics",
  "brand_name": "Samsung",
  "price": "75000.00",
  "discount_price": "60000.00",
  "selling_price": "60000.00",
  "discount_percentage": "20.00",
  "currency": "INR",
  "inventory": {
    "is_in_stock": true,
    "is_low_stock": false,
    "stock_status": "in_stock"
  },
  "is_featured": true
}
```

This is an abbreviated response using demonstration data.

## 22. Security and Permissions

The public catalog API is read-only.

| Operation | Permission |
|---|---|
| GET | Allowed |
| HEAD | Allowed |
| OPTIONS | Allowed |
| POST | Not allowed |
| PUT | Not allowed |
| PATCH | Not allowed |
| DELETE | Not allowed |

Security controls include:

- Public read-only product access
- Restricted write operations
- Hidden inactive products
- Hidden soft-deleted products
- Published product visibility
- Private inventory field protection
- Seller account data protection

Dedicated seller management APIs are planned separately.

## 23. Automated Testing

| Test Module | Test Cases |
|---|---:|
| Product models | 33 |
| Product serializers | 30 |
| REST API endpoints | 29 |
| Search and filtering | 34 |
| Security and permissions | 26 |
| Total | 152 |

Verified local product test result:

```text
Ran 152 tests in 4.108s

OK
```

## 24. Running Product Tests

From the repository root:

```bash
source .venv/bin/activate
cd backend
python manage.py test apps.products.tests --verbosity=2
```

## 25. Running All Backend Tests

```bash
python manage.py test apps --verbosity=2
```

The expected combined suite contains 228 account and product
tests at this development stage.

## 26. Database Migrations

```bash
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py showmigrations
```

## 27. Running the Development Server

```bash
python manage.py runserver 0.0.0.0:8000
```

## 28. Swagger API Documentation

```text
http://127.0.0.1:8000/api/docs/
```

Swagger provides interactive REST API documentation and testing.

## 29. Django Administration

```text
http://127.0.0.1:8000/admin/
```

Authorized administrators can manage catalog records through
the Django administration interface.

## 30. Continuous Integration

GitHub Actions performs:

1. Repository checkout
2. Python environment configuration
3. PostgreSQL initialization
4. Dependency installation
5. Django system checks
6. Migration verification
7. Database migrations
8. Automated backend testing
9. Coverage report generation
10. Coverage artifact upload

Latest verified workflow:

```text
BharatOne Backend CI #50
Status: Success
Duration: 1 minute 29 seconds
```

## 31. Future Enhancements

- Seller product management APIs
- Shopping cart management
- Wishlist management
- Product reviews and ratings
- Product recommendations
- Product variants
- Coupon management
- Order processing
- Payment integration in test mode
- Image storage integration
- Redis caching
- React frontend integration
- AI-powered product discovery

## 32. Author

**James Alladi**

Python Full Stack Development | Artificial Intelligence

- GitHub: https://github.com/JAMESAlladi
- LinkedIn: https://www.linkedin.com/in/bhavaneshnidamanuri

## 33. License

This project is distributed under the MIT License.

---

BharatOne — One India, One Digital Platform.
