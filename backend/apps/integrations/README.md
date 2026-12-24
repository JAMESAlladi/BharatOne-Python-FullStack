# Day 9 — Commerce integration

BharatOne connects checkout, inventory, payments and shipping through
transactional Django services. These are backend services, not public APIs.

## Components

- `shipping.py`: checkout shipping quotes and standard shipping integration.
- `reconciliation.py`: read-only payment/order reconciliation.
- `events.py`: integration event records and controlled local retry policy.
- `audit.py`: transaction audit records.
- `cod.py`: development-only simulated COD settlement; never real collection.
- `synchronization.py`: administrator-only order/shipment consistency reports.
- `cancellation.py`: cancellation of eligible shipments and their assignments.

## Order and shipment lifecycle

| Order transition | Required shipment status |
| --- | --- |
| Processing to packed | Packed |
| Packed to shipped | Picked up |
| Shipped to out for delivery | Out for delivery |
| Out for delivery to delivered | Delivered |

Use the shipping delivery-status service to advance fulfilment. It updates
the shipment and the order in a single transaction. Direct updates to an
order cannot bypass the matching active shipment requirement.

The order cancellation service releases inventory, records order history,
and cancels an eligible shipment and assignment atomically. An incompatible
delivery stage, inactive shipment or in-progress assignment requires manual
review; changes roll back on failure. Reservation expiry also synchronizes
any eligible existing shipment. Repeated cancellation does not release stock
or create a second cancellation tracking event. Legacy cancelled orders
can be explicitly reconciled using the cancellation service.

## Verification

Run from the repository root, using the configured development or isolated
test database (never the production database):

```bash
cd backend
export RAZORPAY_ENABLED=False
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test apps.integrations apps.orders apps.shipping --verbosity=1
python manage.py test apps --verbosity=1
```

The backend GitHub Actions workflow runs Django checks, verifies and applies
migrations, executes the full test suite against PostgreSQL, and produces
coverage reports. No live payment keys or gateway calls are required.

## Scope and limitations

- Standard shipping is supported; premium shipping checkout remains separate.
- Razorpay remains disabled unless explicitly configured with test-mode keys.
- Reconciliation is read-only. Uncertain gateway operations require manual
  review rather than automatic retries.
- COD simulation is development-only; it does not represent cash collected.
- Returns and real carrier/payment settlement require their dedicated workflows.
