from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import override_settings

from apps.orders.tests.test_inventory import InventoryServiceTestCase
from apps.integrations.models import TransactionAuditLog
from apps.payments.models import PaymentTransaction, PaymentWebhookEvent
from apps.payments.settlement import PaymentSettlementService


@override_settings(
    DEBUG=True,
    RAZORPAY_ENABLED=True,
    RAZORPAY_TEST_MODE=True,
)
class PaymentSettlementTests(InventoryServiceTestCase):

    def setUp(self):
        super().setUp()

        # Convert the isolated test order into an online-payment fixture.
        self.order.payment_method = "upi"
        self.order.save(update_fields=["payment_method"])

        self.payment = PaymentTransaction.objects.create(
            order=self.order,
            user=self.customer,
            payment_method="upi",
            amount=self.order.total_amount,
            currency=self.order.currency,
            status="pending",
            is_test_mode=True,
            signature_verified=True,
            gateway_order_id="order_Settlement123",
            gateway_payment_id="pay_Settlement123",
        )

        self.evidence = {
            "id": self.payment.gateway_payment_id,
            "order_id": self.payment.gateway_order_id,
            "amount": self.payment.amount_in_paise,
            "currency": self.payment.currency,
            "status": "captured",
            "captured": True,
            "method": "upi",
            "amount_refunded": 0,
            "refund_status": None,
        }

        self.payment.metadata = {
            "verified_gateway_payment": self.evidence,
            "requires_reconciliation": True,
        }

        self.payment.save(update_fields=["metadata"])

        gateway_patch = patch(
            "apps.payments.settlement."
            "PaymentVerificationService.fetch_verified_payment",
            return_value=self.evidence.copy(),
        )

        self.gateway_fetch = gateway_patch.start()
        self.addCleanup(gateway_patch.stop)

    def settle(self):
        return PaymentSettlementService.settle(
            self.admin, self.payment.id
        )

    def assert_unsettled(self):
        self.payment.refresh_from_db()
        self.order.refresh_from_db()
        self.inventory.refresh_from_db()

        self.assertEqual(self.payment.status, "pending")
        self.assertEqual(self.order.payment_status, "pending")
        self.assertEqual(self.inventory.quantity, 100)

    def test_successful_settlement(self):
        payment = self.settle()

        self.order.refresh_from_db()
        self.reservation.refresh_from_db()
        self.inventory.refresh_from_db()

        self.assertEqual(payment.status, "captured")
        self.assertEqual(self.order.payment_status, "paid")
        self.assertEqual(self.order.status, "confirmed")
        self.assertEqual(self.reservation.status, "confirmed")
        self.assertEqual(self.inventory.quantity, 95)
        self.assertEqual(self.inventory.reserved_quantity, 0)

        self.assertTrue(
            TransactionAuditLog.objects.filter(
                order=self.order,
                module="payments",
                entity_type="payment_transaction",
                outcome="success",
            ).exists()
        )

    def test_duplicate_settlement_is_idempotent(self):
        self.settle()
        self.settle()

        self.inventory.refresh_from_db()

        self.assertEqual(self.inventory.quantity, 95)
        self.gateway_fetch.assert_called_once()

        self.assertEqual(
            TransactionAuditLog.objects.filter(
                order=self.order,
                module="payments",
                entity_type="payment_transaction",
            ).count(),
            1
        )

    def test_customer_cannot_settle(self):
        with self.assertRaises(ValidationError):
            PaymentSettlementService.settle(
                self.customer, self.payment.id
            )

        self.gateway_fetch.assert_not_called()

    @override_settings(RAZORPAY_ENABLED=False)
    def test_disabled_gateway_rejected(self):
        with self.assertRaises(ValidationError):
            self.settle()

        self.gateway_fetch.assert_not_called()

    @override_settings(DEBUG=False)
    def test_production_mode_rejected(self):
        with self.assertRaises(ValidationError):
            self.settle()

    @override_settings(RAZORPAY_TEST_MODE=False)
    def test_live_mode_rejected(self):
        with self.assertRaises(ValidationError):
            self.settle()

    def test_live_payment_record_rejected(self):
        self.payment.is_test_mode = False
        self.payment.save(update_fields=["is_test_mode"])

        with self.assertRaises(ValidationError):
            self.settle()

    def test_unverified_payment_rejected(self):
        self.payment.signature_verified = False
        self.payment.save(update_fields=["signature_verified"])

        with self.assertRaises(ValidationError):
            self.settle()

        self.gateway_fetch.assert_not_called()

    def test_local_amount_mismatch_rejected(self):
        self.payment.amount += 1
        self.payment.save(update_fields=["amount"])

        with self.assertRaises(ValidationError):
            self.settle()

    def test_gateway_amount_mismatch_rejected(self):
        self.gateway_fetch.return_value["amount"] += 100

        with self.assertRaises(ValidationError):
            self.settle()

        self.assert_unsettled()

    def test_refunded_gateway_payment_rejected(self):
        self.gateway_fetch.return_value["amount_refunded"] = 100

        with self.assertRaises(ValidationError):
            self.settle()

        self.assert_unsettled()

    def test_gateway_method_mismatch_rejected(self):
        self.gateway_fetch.return_value["method"] = "card"

        with self.assertRaises(ValidationError):
            self.settle()

        self.assert_unsettled()

    def test_expired_inventory_rejected(self):
        self.expire_reservation()

        with self.assertRaises(ValidationError):
            self.settle()

        self.assert_unsettled()

    def test_missing_reservation_rejected(self):
        self.reservation.delete()

        with self.assertRaises(ValidationError):
            self.settle()

        self.assert_unsettled()

    def test_cancelled_order_rejected(self):
        self.order.status = "cancelled"
        self.order.save(update_fields=["status"])

        with self.assertRaises(ValidationError):
            self.settle()

        self.gateway_fetch.assert_not_called()

    def test_gateway_failure_leaves_records_unchanged(self):
        self.gateway_fetch.side_effect = ValidationError(
            "Simulated gateway failure."
        )

        with self.assertRaises(ValidationError):
            self.settle()

        self.assert_unsettled()

    def test_verified_webhook_evidence_accepted(self):
        self.payment.signature_verified = False

        self.payment.metadata["webhook_capture_verified"] = True
        self.payment.save(update_fields=[
            "signature_verified", "metadata"
        ])

        PaymentWebhookEvent.objects.create(
            payment=self.payment,
            event_id="evt_Settlement123",
            event_type="payment.captured",
            status="processed",
            signature_verified=True,
            gateway_order_id=self.payment.gateway_order_id,
            gateway_payment_id=self.payment.gateway_payment_id,
        )

        payment = self.settle()

        self.assertEqual(payment.status, "captured")

    def test_webhook_flag_without_event_rejected(self):
        self.payment.signature_verified = False
        self.payment.metadata["webhook_capture_verified"] = True

        self.payment.save(update_fields=[
            "signature_verified", "metadata"
        ])

        with self.assertRaises(ValidationError):
            self.settle()

        self.gateway_fetch.assert_not_called()

    def create_attempt(self, number=1, **changes):
        from apps.payments.models import PaymentAttempt

        values = {
            "payment": self.payment,
            "attempt_number": number,
            "status": "initiated",
            "payment_method": self.payment.payment_method,
            "amount": self.payment.amount,
            "currency": self.payment.currency,
        }

        values.update(changes)

        return PaymentAttempt.objects.create(**values)

    def test_active_attempt_synchronized(self):
        attempt = self.create_attempt()

        self.settle()

        attempt.refresh_from_db()

        self.assertEqual(attempt.status, "success")
        self.assertEqual(
            attempt.gateway_payment_id,
            self.payment.gateway_payment_id,
        )
        self.assertIsNotNone(attempt.completed_at)

    def test_multiple_active_attempts_rejected(self):
        self.create_attempt(number=1)
        self.create_attempt(number=2)

        with self.assertRaises(ValidationError):
            self.settle()

        self.assert_unsettled()

    def test_conflicting_attempt_identifier_rejected(self):
        self.create_attempt(
            gateway_payment_id="pay_Different123"
        )

        with self.assertRaises(ValidationError):
            self.settle()

        self.assert_unsettled()

    def test_attempt_amount_mismatch_rejected(self):
        self.create_attempt(amount=self.payment.amount + 1)

        with self.assertRaises(ValidationError):
            self.settle()

        self.assert_unsettled()

    def test_audit_failure_rolls_back_settlement(self):
        attempt = self.create_attempt()

        with patch(
            "apps.payments.settlement."
            "TransactionAuditService.create_log",
            side_effect=ValidationError("Simulated audit failure."),
        ):
            with self.assertRaises(ValidationError):
                self.settle()

        attempt.refresh_from_db()

        self.assertEqual(attempt.status, "initiated")
        self.assert_unsettled()

    def test_invalid_metadata_rejected(self):
        self.payment.metadata = []
        self.payment.save(update_fields=["metadata"])

        with self.assertRaises(ValidationError):
            self.settle()

    def test_missing_order_item_product_rejected(self):
        self.order.items.update(product=None)

        with self.assertRaises(ValidationError):
            self.settle()

        self.assert_unsettled()

    def test_inactive_inventory_rejected(self):
        self.inventory.is_active = False
        self.inventory.save(update_fields=["is_active"])

        with self.assertRaises(ValidationError):
            self.settle()

        self.assert_unsettled()
