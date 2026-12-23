
"""
Automated tests for simulated COD payment collection.
"""

import uuid

from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings

from apps.orders.models import Order

from apps.integrations.cod import CODPaymentService
from apps.integrations.models import (
    IntegrationEvent,
    TransactionAuditLog,
)


User = get_user_model()


@override_settings(DEBUG=True, RAZORPAY_ENABLED=False)
class CODPaymentTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.admin = User.objects.create_superuser(
            username="cod_admin",
            email="cod_admin@example.com",
            password="TestPassword123!",
        )

        cls.customer = User.objects.create_user(
            username="cod_customer",
            email="cod_customer@example.com",
            password="TestPassword123!",
        )

        cls.order = Order.objects.create(
            user=cls.customer,
            idempotency_key=uuid.uuid4(),
            status="delivered",
            payment_status="pending",
            payment_method="cod",
            currency="INR",
            subtotal=Decimal("1500.00"),
            discount_amount=Decimal("0.00"),
            tax_amount=Decimal("0.00"),
            shipping_charge=Decimal("0.00"),
            total_amount=Decimal("1500.00"),
            shipping_address_snapshot={
                "country": "IN",
                "postal_code": "500001",
            },
        )

    def collect(self, **overrides):

        data = {
            "actor": self.admin,
            "order_id": self.order.id,
            "collected_amount": "1500.00",
        }

        data.update(overrides)

        return CODPaymentService.collect_payment(
            **data
        )

    def test_successful_cod_collection(self):

        result = self.collect()

        self.assertEqual(
            result["payment_status"],
            "paid",
        )

        self.assertEqual(
            result["collected_amount"],
            "1500.00",
        )

        self.assertTrue(result["simulation"])

    def test_order_payment_status_updated(self):

        self.collect()

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.payment_status,
            "paid",
        )

    def test_order_delivery_status_unchanged(self):

        self.collect()

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.status,
            "delivered",
        )

    def test_order_total_unchanged(self):

        self.collect()

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.total_amount,
            Decimal("1500.00"),
        )

    def test_integration_event_created(self):

        self.collect()

        event = IntegrationEvent.objects.get(
            order=self.order,
            event_type="cod_payment_collected",
        )

        self.assertEqual(
            event.status,
            "completed",
        )

        self.assertTrue(
            event.result["simulation"]
        )

    def test_audit_log_created(self):

        self.collect()

        log = TransactionAuditLog.objects.get(
            order=self.order,
            module="payments",
        )

        self.assertEqual(log.outcome, "success")

        self.assertEqual(
            log.actor_id,
            self.admin.id,
        )

    def test_audit_previous_payment_status(self):

        self.collect()

        log = TransactionAuditLog.objects.get(
            order=self.order,
        )

        self.assertEqual(
            log.previous_state["payment_status"],
            "pending",
        )

    def test_audit_new_payment_status(self):

        self.collect()

        log = TransactionAuditLog.objects.get(
            order=self.order,
        )

        self.assertEqual(
            log.new_state["payment_status"],
            "paid",
        )

    def test_duplicate_collection_is_idempotent(self):

        first = self.collect()
        second = self.collect()

        self.assertEqual(first, second)

        self.assertEqual(
            IntegrationEvent.objects.filter(
                order=self.order,
            ).count(),
            1,
        )

        self.assertEqual(
            TransactionAuditLog.objects.filter(
                order=self.order,
            ).count(),
            1,
        )

    def test_duplicate_collection_wrong_amount(self):

        self.collect()

        with self.assertRaises(ValidationError):
            self.collect(
                collected_amount="1600.00",
            )

    def test_customer_cannot_collect_payment(self):

        with self.assertRaises(ValidationError):
            self.collect(actor=self.customer)

    def test_anonymous_user_rejected(self):

        with self.assertRaises(ValidationError):
            self.collect(actor=AnonymousUser())

    def test_inactive_administrator_rejected(self):

        self.admin.is_active = False

        with self.assertRaises(ValidationError):
            self.collect(actor=self.admin)

    def test_missing_order_rejected(self):

        with self.assertRaises(ValidationError):
            self.collect(order_id=uuid.uuid4())

    def test_inactive_order_rejected(self):

        self.order.is_active = False
        self.order.save(update_fields=["is_active"])

        with self.assertRaises(ValidationError):
            self.collect()

    def test_deleted_order_rejected(self):

        self.order.is_deleted = True
        self.order.save(update_fields=["is_deleted"])

        with self.assertRaises(ValidationError):
            self.collect()

    def test_pending_order_rejected(self):

        self.order.status = "pending"
        self.order.save(update_fields=["status"])

        with self.assertRaises(ValidationError):
            self.collect()

    def test_cancelled_order_rejected(self):

        self.order.status = "cancelled"
        self.order.save(update_fields=["status"])

        with self.assertRaises(ValidationError):
            self.collect()

    def test_shipped_order_rejected(self):

        self.order.status = "shipped"
        self.order.save(update_fields=["status"])

        with self.assertRaises(ValidationError):
            self.collect()

    def test_non_cod_order_rejected(self):

        self.order.payment_method = "upi"
        self.order.save(
            update_fields=["payment_method"]
        )

        with self.assertRaises(ValidationError):
            self.collect()

    def test_incorrect_amount_rejected(self):

        with self.assertRaises(ValidationError):
            self.collect(
                collected_amount="1400.00",
            )

    def test_negative_amount_rejected(self):

        with self.assertRaises(ValidationError):
            self.collect(
                collected_amount="-1500.00",
            )

    def test_zero_amount_rejected(self):

        with self.assertRaises(ValidationError):
            self.collect(collected_amount="0.00")

    def test_float_amount_rejected(self):

        with self.assertRaises(ValidationError):
            self.collect(collected_amount=1500.00)

    def test_invalid_precision_rejected(self):

        with self.assertRaises(ValidationError):
            self.collect(
                collected_amount="1500.001",
            )

    def test_non_finite_amount_rejected(self):

        with self.assertRaises(ValidationError):
            self.collect(collected_amount="NaN")

    def test_paid_order_without_event_rejected(self):

        self.order.payment_status = "paid"

        self.order.save(
            update_fields=["payment_status"]
        )

        with self.assertRaises(ValidationError):
            self.collect()

    def test_refunded_order_rejected(self):

        self.order.payment_status = "refunded"

        self.order.save(
            update_fields=["payment_status"]
        )

        with self.assertRaises(ValidationError):
            self.collect()

    @override_settings(DEBUG=False)
    def test_production_mode_rejected(self):

        with self.assertRaises(ValidationError):
            self.collect()

    def test_gateway_payment_conflict_rejected(self):

        with patch(
            "apps.integrations.cod."
            "PaymentTransaction.objects.filter"
        ) as mocked_filter:

            mocked_filter.return_value.exists.return_value = True

            with self.assertRaises(ValidationError):
                self.collect()

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.payment_status,
            "pending",
        )

    def test_failed_collection_creates_no_records(self):

        with self.assertRaises(ValidationError):
            self.collect(
                collected_amount="100.00",
            )

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.payment_status,
            "pending",
        )

        self.assertEqual(
            IntegrationEvent.objects.count(),
            0,
        )

        self.assertEqual(
            TransactionAuditLog.objects.count(),
            0,
        )

    def test_atomic_rollback_on_audit_failure(self):

        with patch(
            "apps.integrations.cod."
            "TransactionAuditService.create_log",
            side_effect=ValidationError(
                "Simulated audit failure."
            ),
        ):

            with self.assertRaises(ValidationError):
                self.collect()

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.payment_status,
            "pending",
        )

        self.assertEqual(
            IntegrationEvent.objects.count(),
            0,
        )

        self.assertEqual(
            TransactionAuditLog.objects.count(),
            0,
        )

    def test_atomic_rollback_on_event_failure(self):

        with patch(
            "apps.integrations.cod."
            "IntegrationEventService.complete_event",
            side_effect=ValidationError(
                "Simulated event failure."
            ),
        ):

            with self.assertRaises(ValidationError):
                self.collect()

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.payment_status,
            "pending",
        )

        self.assertEqual(
            IntegrationEvent.objects.count(),
            0,
        )

        self.assertEqual(
            TransactionAuditLog.objects.count(),
            0,
        )

    def test_completed_event_order_mismatch(self):

        self.collect()

        self.order.refresh_from_db()

        self.order.payment_status = "pending"

        self.order.save(
            update_fields=["payment_status"]
        )

        with self.assertRaises(ValidationError):
            self.collect()
