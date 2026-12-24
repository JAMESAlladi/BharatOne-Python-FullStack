# BharatOne — Payment Gateway Management

## 1. Overview

The BharatOne Payment Management module provides a test-mode payment infrastructure for the BharatOne digital super application using Django REST Framework, PostgreSQL and Razorpay.

## 2. Features

- Payment transaction management
- Payment attempt tracking
- Razorpay gateway integration infrastructure
- HMAC-SHA256 signature verification
- Webhook event processing
- Full and partial refund management
- Payment idempotency
- JWT authentication
- Role-based access control
- Customer payment ownership validation
- Administrator webhook monitoring
- Disabled gateway protection
- Automated testing and continuous integration

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Django | Application framework |
| Django REST Framework | REST API development |
| PostgreSQL | Database management |
| Razorpay | Payment gateway |
| Simple JWT | Authentication |
| HMAC-SHA256 | Signature verification |
| GitHub Actions | Continuous integration |

## 4. Application Structure

```text
payments/
├── __init__.py
├── apps.py
├── models.py
├── validators.py
├── gateway.py
├── services.py
├── verification.py
├── webhooks.py
├── refunds.py
├── serializers.py
├── views.py
├── permissions.py
├── urls.py
├── admin.py
├── migrations/
├── tests/
└── README.md
```

## 5. Database Models

| Model | Database Table |
|---|---|
| PaymentTransaction | payment_transactions |
| PaymentAttempt | payment_attempts |
| PaymentRefund | payment_refunds |
| PaymentWebhookEvent | payment_webhook_events |

All four PostgreSQL tables have been verified.

## 6. Payment Methods

The payment infrastructure defines the following methods:

- UPI
- Credit and debit cards
- Net banking
- Digital wallets

Online checkout integration remains pending.

## 7. Payment Lifecycle

```text
Created
   ↓
Pending
   ↓
Authorized
   ↓
Captured
   ↓
Partially Refunded / Refunded
```

Failed and cancelled states are also supported by the data model. End-to-end capture and order reconciliation remain under development.

## 8. Environment Configuration

The gateway is disabled by default.

```env
RAZORPAY_ENABLED=False
RAZORPAY_TEST_MODE=True
RAZORPAY_KEY_ID=
RAZORPAY_KEY_SECRET=
RAZORPAY_WEBHOOK_SECRET=
RAZORPAY_CURRENCY=INR
RAZORPAY_TIMEOUT=30
```

Never commit actual gateway credentials to GitHub.

## 9. REST API Endpoints

Base URL: `/api/v1/payments/`

| Method | Endpoint |
|---|---|
| GET, POST | `/` |
| GET | `reference/{reference}/` |
| GET | `{payment_id}/` |
| GET | `{payment_id}/summary/` |
| GET | `{payment_id}/checkout/` |
| GET, POST | `{payment_id}/attempts/` |
| POST | `{payment_id}/verify/` |
| GET | `{payment_id}/refunds/` |
| GET | `{payment_id}/refunds/{refund_id}/` |
| POST | `admin/{payment_id}/refunds/request/` |
| POST | `admin/refunds/{refund_id}/process/` |
| POST | `admin/refunds/{refund_id}/refresh/` |
| POST | `admin/refunds/{refund_id}/cancel/` |
| GET | `admin/webhooks/` |
| POST | `webhooks/razorpay/` |

## 10. Security

- JWT authentication for customer endpoints
- Administrator authorization for restricted operations
- Payment ownership validation
- Gateway signature verification
- Raw webhook body verification
- Webhook event deduplication
- Payment amount and currency validation
- Idempotency key validation
- Test-mode restrictions
- Sensitive credential protection

Webhook requests do not require customer JWT authentication. When enabled, webhook authenticity is verified using the configured signature secret.

## 11. Database Migrations

```bash
python manage.py showmigrations payments
python manage.py makemigrations payments --check --dry-run
python manage.py check
```

Both payment migrations have been applied successfully.

## 12. Automated Testing

| Test Category | Tests Passed |
|---|---:|
| Models | 55 |
| Validators | 68 |
| Gateway | 27 |
| Services | 47 |
| Verification | 36 |
| Webhooks | 37 |
| Refunds | 45 |
| Serializers | 56 |
| REST API | 44 |
| Permissions | 41 |
| **Total** | **456** |

Run payment tests:

```bash
RAZORPAY_ENABLED=False python manage.py test apps.payments --verbosity=1
```

Run complete backend regression tests:

```bash
RAZORPAY_ENABLED=False python manage.py test apps --verbosity=1
```

## 13. Verified Test Results

| Metric | Result |
|---|---|
| Payment tests passed | 456/456 |
| Backend tests passed | 1363/1363 |
| Failures | 0 |
| Errors | 0 |
| Payment test execution | 13.293 seconds |
| Backend test execution | 126.222 seconds |
| GitHub Actions CI | Passed |
| CI workflow | #145 |
| Correction commit | 5973834 |

## 14. Runtime API Verification

| Test | HTTP Status | Result |
|---|---:|---|
| Anonymous payment access | 401 | Passed |
| Customer authentication | 200 | Passed |
| Customer payment list | 200 | Passed |
| Nonexistent payment | 400 | Passed |
| Disabled payment creation | 403 | Passed |
| Disabled webhook | 503 | Passed |
| Unauthorized administrator access | 403 | Passed |
| Administrator authentication | 200 | Passed |
| Administrator webhook monitoring | 200 | Passed |

## 15. Known Limitations

- Razorpay remains disabled.
- Actual gateway transactions have not been performed.
- Live Razorpay webhook delivery remains unverified.
- Cross-customer ownership has been tested automatically but not against live payment records.
- Online checkout integration remains pending.
- Payment capture and inventory reconciliation require further implementation.
- Refund synchronization with order payment status requires further development.
- Automatic reservation expiration and reconciliation recovery remain pending.
- Production deployment requires additional security and operational testing.

## 16. Future Enhancements

- Razorpay sandbox integration
- Atomic payment and order reconciliation
- Automated refund reconciliation
- Payment analytics dashboard
- Payment failure notifications
- Scheduled reconciliation tasks
- React payment checkout interface
- Transaction monitoring
- Production security hardening

## 17. Development Status

Day 7 — Payment Gateway Infrastructure

Implementation and automated testing completed for the current development scope. Disabled-gateway runtime API checks passed.

Not approved for production payment processing.

## 18. Author

**James Alladi**

BharatOne — Python Full Stack Development Project

GitHub: https://github.com/JAMESAlladi

---

Part of the BharatOne 120-Day Full Stack Development Project.

## Day 9 — Payment Settlement Integration

Implemented:
- Administrator-controlled test-mode settlement.
- Independent gateway capture verification.
- Atomic payment, order and inventory synchronization.
- Payment attempt synchronization.
- Duplicate settlement protection.
- Full and partial refund synchronization.
- Manual reconciliation flags for inconsistent records.
- Transaction audit logging.

Automated verification:
- Settlement tests: 26 passed.
- Refund tests: 51 passed.

Limitations:
- Real payment transactions remain unverified.
- Settlement is an internal service, not a public API.
- Online checkout remains disabled.
- Refund processing does not automatically restock inventory.
- Production payment processing is not approved.
