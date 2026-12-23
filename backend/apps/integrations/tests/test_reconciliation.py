
"""
Automated tests for payment and inventory reconciliation.
"""

import uuid

from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings

from apps.orders.models import Order
from apps.integrations.cod import CODPaymentService
from apps.integrations.reconciliation import (
    PaymentReconciliationService,
)


User = get_user_model()


@override_settings(DEBUG=True, RAZORPAY_ENABLED=False)
class PaymentReconciliationTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(
            username="reconciliation_admin",
            email="reconciliation_admin@example.com",
            password="TestPassword123!",
        )

        cls.customer = User.objects.create_user(
            username="reconciliation_customer",
            email="reconciliation_customer@example.com",
            password="TestPassword123!",
        )

        cls.order = Order.objects.create(
            user=cls.customer,
            idempotency_key=uuid.uuid4(),
            status="pending",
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

    def reconcile(self, actor=None):
        return PaymentReconciliationService.reconcile_order(
            actor=self.admin if actor is None else actor,
            order_id=self.order.id,
        )

    def update_order(self, **changes):
        for field, value in changes.items():
            setattr(self.order, field, value)

        self.order.save(
            update_fields=list(changes)
        )

    def mock_payment(self, **overrides):
        data = {
            "id": uuid.uuid4(),
            "amount": Decimal("1500.00"),
            "refunded_amount": Decimal("0.00"),
            "currency": "INR",
            "status": "captured",
        }

        data.update(overrides)

        return SimpleNamespace(**data)

    def reconcile_with_payments(self, payments):
        with patch(
            "apps.integrations.reconciliation."
            "PaymentTransaction.objects.filter",
            return_value=payments,
        ):
            return self.reconcile()

    def reconcile_with_inventory(
        self,
        items,
        reservations,
    ):
        with patch(
            "apps.integrations.reconciliation."
            "InventoryReservation.objects.filter",
            return_value=reservations,
        ):
            with patch(
                "apps.integrations.reconciliation."
                "Order.objects.get",
                return_value=self.order,
            ):
                with patch.object(
                    type(self.order.items),
                    "filter",
                    return_value=items,
                ):
                    return self.reconcile()

    def test_pending_cod_without_gateway(self):
        result = self.reconcile()

        self.assertTrue(result["is_consistent"])

        self.assertIn(
            "COD_ORDER_WITHOUT_GATEWAY_PAYMENT",
            result["observations"],
        )

    def test_order_reference_returned(self):
        result = self.reconcile()

        self.assertEqual(
            result["order_id"],
            str(self.order.id),
        )

    def test_order_amount_returned(self):
        result = self.reconcile()

        self.assertEqual(
            result["order_amount"],
            "1500.00",
        )

    def test_customer_access_rejected(self):
        with self.assertRaises(ValidationError):
            self.reconcile(actor=self.customer)

    def test_anonymous_access_rejected(self):
        with self.assertRaises(ValidationError):
            self.reconcile(actor=AnonymousUser())

    def test_inactive_administrator_rejected(self):
        self.admin.is_active = False

        with self.assertRaises(ValidationError):
            self.reconcile()

    def test_missing_order_rejected(self):
        with self.assertRaises(ValidationError):
            PaymentReconciliationService.reconcile_order(
                actor=self.admin,
                order_id=uuid.uuid4(),
            )

    def test_inactive_order_rejected(self):
        self.update_order(is_active=False)

        with self.assertRaises(ValidationError):
            self.reconcile()

    def test_deleted_order_rejected(self):
        self.update_order(is_deleted=True)

        with self.assertRaises(ValidationError):
            self.reconcile()

    def test_missing_online_payment(self):
        self.update_order(payment_method="upi")

        result = self.reconcile()

        self.assertIn(
            "PAYMENT_TRANSACTION_MISSING",
            result["issues"],
        )

        self.assertTrue(
            result["requires_manual_review"]
        )

    def test_paid_order_without_evidence(self):
        self.update_order(payment_status="paid")

        result = self.reconcile()

        self.assertIn(
            "PAYMENT_EVIDENCE_REQUIRES_REVIEW",
            result["issues"],
        )

    def test_delivered_cod_collection_pending(self):
        self.update_order(status="delivered")

        result = self.reconcile()

        self.assertIn(
            "COD_COLLECTION_PENDING",
            result["observations"],
        )

    def test_completed_simulated_cod_evidence(self):
        self.update_order(status="delivered")

        CODPaymentService.collect_payment(
            actor=self.admin,
            order_id=self.order.id,
            collected_amount="1500.00",
        )

        result = self.reconcile()

        self.assertIn(
            "SIMULATED_COD_COLLECTION_RECORDED",
            result["observations"],
        )

        self.assertNotIn(
            "PAYMENT_EVIDENCE_REQUIRES_REVIEW",
            result["issues"],
        )

    def test_payment_amount_mismatch(self):
        payment = self.mock_payment(
            amount=Decimal("1000.00"),
        )

        result = self.reconcile_with_payments(
            [payment]
        )

        self.assertIn(
            "PAYMENT_AMOUNT_MISMATCH",
            result["issues"],
        )

    def test_payment_currency_mismatch(self):
        payment = self.mock_payment(currency="USD")

        result = self.reconcile_with_payments(
            [payment]
        )

        self.assertIn(
            "PAYMENT_CURRENCY_MISMATCH",
            result["issues"],
        )

    def test_duplicate_payment_transactions(self):
        result = self.reconcile_with_payments([
            self.mock_payment(),
            self.mock_payment(),
        ])

        self.assertIn(
            "DUPLICATE_PAYMENT_TRANSACTIONS",
            result["issues"],
        )

    def test_refund_exceeds_payment(self):
        payment = self.mock_payment(
            refunded_amount=Decimal("1600.00"),
        )

        result = self.reconcile_with_payments(
            [payment]
        )

        self.assertIn(
            "REFUND_EXCEEDS_PAYMENT",
            result["issues"],
        )

    def test_captured_payment_order_not_paid(self):
        result = self.reconcile_with_payments([
            self.mock_payment(),
        ])

        self.assertIn(
            "CAPTURED_PAYMENT_ORDER_NOT_PAID",
            result["issues"],
        )

    def test_paid_order_payment_not_captured(self):
        self.update_order(payment_status="paid")

        payment = self.mock_payment(status="pending")

        result = self.reconcile_with_payments(
            [payment]
        )

        self.assertIn(
            "PAID_ORDER_PAYMENT_NOT_CAPTURED",
            result["issues"],
        )

    def test_refunded_payment_order_mismatch(self):
        payment = self.mock_payment(
            status="refunded",
            refunded_amount=Decimal("1500.00"),
        )

        result = self.reconcile_with_payments(
            [payment]
        )

        self.assertIn(
            "REFUNDED_PAYMENT_ORDER_MISMATCH",
            result["issues"],
        )

    def test_partial_refund_order_mismatch(self):
        payment = self.mock_payment(
            status="partially_refunded",
            refunded_amount=Decimal("500.00"),
        )

        result = self.reconcile_with_payments(
            [payment]
        )

        self.assertIn(
            "PARTIAL_REFUND_ORDER_MISMATCH",
            result["issues"],
        )

    def test_consistent_captured_payment(self):
        self.update_order(
            payment_method="upi",
            payment_status="paid",
        )

        result = self.reconcile_with_payments([
            self.mock_payment(),
        ])

        self.assertTrue(result["is_consistent"])

    def test_missing_inventory_reservation(self):
        item = SimpleNamespace(
            id=uuid.uuid4(),
            quantity=2,
        )

        result = self.reconcile_with_inventory(
            items=[item],
            reservations=[],
        )

        self.assertIn(
            "ORDER_ITEM_RESERVATION_MISSING",
            result["issues"],
        )

    def test_inventory_quantity_mismatch(self):
        item = SimpleNamespace(
            id=uuid.uuid4(),
            quantity=2,
        )

        reservation = SimpleNamespace(
            order_item_id=item.id,
            quantity=1,
            status="reserved",
        )

        result = self.reconcile_with_inventory(
            items=[item],
            reservations=[reservation],
        )

        self.assertIn(
            "RESERVATION_QUANTITY_MISMATCH",
            result["issues"],
        )

    def test_cancelled_order_has_reserved_stock(self):
        self.update_order(status="cancelled")

        item = SimpleNamespace(
            id=uuid.uuid4(),
            quantity=2,
        )

        reservation = SimpleNamespace(
            order_item_id=item.id,
            quantity=2,
            status="reserved",
        )

        result = self.reconcile_with_inventory(
            items=[item],
            reservations=[reservation],
        )

        self.assertIn(
            "CANCELLED_ORDER_HAS_RESERVED_STOCK",
            result["issues"],
        )

    def test_cancelled_order_has_confirmed_stock(self):
        self.update_order(status="cancelled")

        item = SimpleNamespace(
            id=uuid.uuid4(),
            quantity=2,
        )

        reservation = SimpleNamespace(
            order_item_id=item.id,
            quantity=2,
            status="confirmed",
        )

        result = self.reconcile_with_inventory(
            items=[item],
            reservations=[reservation],
        )

        self.assertIn(
            "CANCELLED_ORDER_HAS_CONFIRMED_STOCK",
            result["issues"],
        )

    def test_confirmed_order_inventory_not_confirmed(self):
        self.update_order(status="confirmed")

        item = SimpleNamespace(
            id=uuid.uuid4(),
            quantity=2,
        )

        reservation = SimpleNamespace(
            order_item_id=item.id,
            quantity=2,
            status="reserved",
        )

        result = self.reconcile_with_inventory(
            items=[item],
            reservations=[reservation],
        )

        self.assertIn(
            "ORDER_INVENTORY_NOT_CONFIRMED",
            result["issues"],
        )

    def test_confirmed_inventory_quantity_mismatch(self):
        self.update_order(status="confirmed")

        item = SimpleNamespace(
            id=uuid.uuid4(),
            quantity=3,
        )

        reservation = SimpleNamespace(
            order_item_id=item.id,
            quantity=2,
            status="confirmed",
        )

        result = self.reconcile_with_inventory(
            items=[item],
            reservations=[reservation],
        )

        self.assertIn(
            "CONFIRMED_INVENTORY_QUANTITY_MISMATCH",
            result["issues"],
        )

    def test_consistent_confirmed_inventory(self):
        self.update_order(status="confirmed")

        item = SimpleNamespace(
            id=uuid.uuid4(),
            quantity=2,
        )

        reservation = SimpleNamespace(
            order_item_id=item.id,
            quantity=2,
            status="confirmed",
        )

        result = self.reconcile_with_inventory(
            items=[item],
            reservations=[reservation],
        )

        self.assertTrue(result["is_consistent"])

        self.assertEqual(
            result["inventory"]["confirmed_quantity"],
            2,
        )

    def test_reconciliation_does_not_modify_order(self):
        previous_status = self.order.status
        previous_payment = self.order.payment_status

        self.reconcile()

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.status,
            previous_status,
        )

        self.assertEqual(
            self.order.payment_status,
            previous_payment,
        )
