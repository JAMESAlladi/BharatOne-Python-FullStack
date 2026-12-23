
# BharatOne Shipping and Delivery Management System

## Overview

The BharatOne Shipping module provides shipment management,
delivery partner assignment, shipping zone management,
delivery estimation, order tracking, and delivery lifecycle
management for the BharatOne digital super application.

Developed as part of Day 8 of the BharatOne Python Full-Stack
Development Project.

## Features

- Delivery partner management
- Shipping zone management
- Indian PIN code validation
- Shipping charge calculation
- Free standard shipping calculation
- Shipping serviceability verification
- Shipment creation
- Unique shipment tracking numbers
- Delivery partner assignment
- Estimated delivery dates
- Shipment tracking timeline
- Delivery status management
- Delivery attempt monitoring
- Delayed shipment identification
- Public and private tracking events
- Customer ownership protection
- Administrator access controls
- JWT authentication
- Automated backend testing

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend development |
| Django | Web framework |
| Django REST Framework | REST APIs |
| PostgreSQL | Database |
| Simple JWT | Authentication |
| GitHub Actions | Continuous integration |
| Django Test Framework | Automated testing |
| Swagger / OpenAPI | API documentation |

## Module Structure

```text
shipping/
├── __init__.py
├── apps.py
├── models.py
├── validators.py
├── pricing.py
├── services.py
├── assignments.py
├── tracking.py
├── delivery.py
├── estimation.py
├── admin.py
├── serializers.py
├── views.py
├── urls.py
├── permissions.py
├── migrations/
├── tests/
└── README.md
```

## Database Models

### DeliveryPartner

Manages internal and external delivery partners,
supported shipping methods, COD support and availability.

### ShippingZone

Defines serviceable regions using Indian postal code
prefixes, shipping charges and delivery time estimates.

### Shipment

Stores order shipment information, tracking numbers,
delivery partners, shipment status and delivery timestamps.

### ShipmentTrackingEvent

Records shipment lifecycle events, location updates,
public tracking information and private operational events.

### DeliveryAssignment

Manages delivery partner assignments, acceptance,
rejection, progress and completion.

## Shipping Methods

- Standard Shipping
- Express Shipping
- Same-Day Delivery

Shipping quotes support all three methods where available.
Shipment creation currently supports standard shipping only.

## Shipment Lifecycle

```text
Pending
   |
Assigned
   |
Packed
   |
Picked Up
   |
In Transit
   |
Out for Delivery
   |
Delivered
```

Additional supported states include failed and cancelled.
Return processing requires further integration.

## Delivery Assignment Lifecycle

```text
Assigned
   |
Accepted
   |
In Progress
   |
Completed
```

Assignments can also be rejected or cancelled where permitted.

## Customer REST API Endpoints

Base URL:

```text
/api/v1/shipping/
```

| Method | Endpoint | Description |
|---|---|---|
| GET | partners/ | List delivery partners |
| GET | zones/ | List shipping zones |
| POST | quote/ | Calculate shipping quote |
| POST | serviceability/ | Check PIN code |
| GET | shipments/ | List customer shipments |
| GET | shipments/{id}/ | Shipment details |
| GET | shipments/tracking/{number}/ | Track shipment |
| GET | shipments/order/{id}/ | Track by order |
| GET | shipments/{id}/timeline/ | Tracking timeline |
| GET | shipments/{id}/summary/ | Shipment summary |
| GET | shipments/{id}/estimate/ | Delivery estimate |
| GET | shipments/{id}/location/ | Latest recorded location |

## Administrator REST API Endpoints

| Method | Endpoint |
|---|---|
| GET | admin/shipments/ |
| POST | admin/shipments/create/ |
| GET | admin/shipments/delayed/ |
| GET | admin/shipments/{id}/ |
| POST | admin/shipments/{id}/status/ |
| GET | admin/shipments/{id}/assignments/ |
| POST | admin/shipments/{id}/assign/ |
| POST | admin/assignments/{id}/status/ |
| POST | admin/shipments/{id}/tracking/ |
| POST | admin/shipments/{id}/estimate/ |

## Example Shipping Quote

Request:

```json
{
    "postal_code": "500001",
    "subtotal": "500.00",
    "shipping_type": "standard",
    "payment_method": "cod"
}
```

Example development shipping charge:

```text
INR 49.00
```

Shipping rates depend on configured shipping zones.
Development rates are not commercial courier rates.

## Security

- JWT-based authentication
- Customer role validation
- Administrator permission validation
- Shipment ownership verification
- Cross-customer access restrictions
- Private tracking event protection
- API request throttling
- Input validation
- Database constraints
- Atomic database transactions
- Refresh token blacklisting

Previously issued access tokens may remain valid until
their configured expiration time.

## Automated Testing

The shipping test suite covers:

- Database models
- Shipping validators
- Shipping pricing
- Shipment services
- Delivery assignments
- Order tracking
- Delivery status management
- Delivery estimation
- Serializers
- API permissions
- REST API endpoints

Run shipping tests:

```bash
cd backend
python manage.py test apps.shipping --verbosity=2
```

Run complete backend tests:

```bash
python manage.py test apps --verbosity=2
```

Run coverage:

```bash
coverage run --source=apps manage.py test apps
coverage report
```

## Database Migrations

```bash
python manage.py makemigrations shipping
python manage.py migrate
python manage.py showmigrations shipping
```

## Backend Verification

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
```

## API Documentation

Start the development server:

```bash
RAZORPAY_ENABLED=False python manage.py runserver
```

Swagger documentation:

```text
http://127.0.0.1:8000/api/docs/
```

ReDoc documentation:

```text
http://127.0.0.1:8000/api/redoc/
```

## Runtime Verification

The development verification workflow includes:

- Delivery partner initialization
- Shipping zone initialization
- Shipping quote verification
- PIN code serviceability verification
- Confirmed order creation
- Shipment creation
- Delivery partner assignment
- Delivery estimation
- Customer shipment tracking
- Complete delivery lifecycle
- Private tracking event protection
- Cross-customer security testing
- JWT logout and refresh token revocation
- Backend and database health verification

Exact test counts and coverage percentages should be
recorded from actual test reports.

## Current Limitations

- Development and demonstration environment only.
- Delivery partners are fictional demonstration records.
- Real courier APIs are not integrated.
- Live GPS tracking is not implemented.
- Shipping quotes are not yet integrated into checkout totals.
- Shipment creation currently supports standard shipping only.
- Delivery estimates use calendar days.
- COD payment collection is not implemented.
- Order cancellation and shipment synchronization need improvement.
- Return and reverse logistics processing require further development.
- Generic order status updates require shipping integration.
- Online payment reconciliation requires further development.
- Production deployment requires additional security and testing.

## Future Enhancements

- Real courier API integrations
- Live delivery tracking
- Automated delivery notifications
- Shipping label generation
- Reverse logistics
- Proof of delivery
- COD reconciliation
- Route optimization
- AI-powered delivery predictions
- Shipping analytics dashboard
- Automated delivery scheduling

## Project Information

- Project: BharatOne Python Full-Stack Development
- Module: Shipping and Delivery Management
- Development milestone: Day 8
- Version: 1.0.0
- Developer: James Alladi
- License: MIT

## Repository

https://github.com/JAMESAlladi/BharatOne-Python-FullStack

---

Built as part of the BharatOne digital super application
portfolio project.
