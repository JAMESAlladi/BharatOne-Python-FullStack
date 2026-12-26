"""
Automated refund service tests for BharatOne.

Tests refund requests, authorization, idempotency,
financial validation and gateway refund processing.

All external HTTP requests are blocked or mocked.
"""

import uuid

from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings

from apps.orders.models import Order

from apps.payments.models import (
    PaymentTransaction,
    PaymentRefund,
)

from apps.payments.refunds import RefundService

from apps.payments.gateway import (
    PaymentGatewayError,
    GatewayRequestError,
)


User = get_user_model()


@override_settings(
    RAZORPAY_ENABLED=True,
    RAZORPAY_TEST_MODE=True,
    RAZORPAY_KEY_ID="rzp_test_BharatOneFake",
    RAZORPAY_KEY_SECRET="fake_test_secret",
    RAZORPAY_WEBHOOK_SECRET="fake_webhook_secret",
)
class PaymentRefundServiceTests(TestCase):
    """Test secure payment refund operations."""

    @classmethod
    def setUpTestData(cls):

        cls.customer = User.objects.create_user(
            username="refund_customer",
            email="refund.customer@example.com",
            password="TestOnlyPassword123!",
        )

        cls.other_customer = User.objects.create_user(
            username="refund_other",
            email="refund.other@example.com",
            password="TestOnlyPassword123!",
        )

        cls.administrator = User.objects.create_superuser(
            username="refund_admin",
            email="refund.admin@example.com",
            password="AdminTestPassword123!",
        )

        cls.order = Order.objects.create(
            user=cls.customer,
            payment_method=Order.PaymentMethod.UPI,
            payment_status=Order.PaymentStatus.PAID,
            currency="INR",
            subtotal=Decimal("5000.00"),
            discount_amount=Decimal("0.00"),
            tax_amount=Decimal("0.00"),
            shipping_charge=Decimal("0.00"),
            total_amount=Decimal("5000.00"),
        )

        cls.payment = PaymentTransaction.objects.create(
            order=cls.order,
            user=cls.customer,
            gateway="razorpay",
            payment_method="upi",
            amount=Decimal("5000.00"),
            currency="INR",
            status=PaymentTransaction.PaymentStatus.CAPTURED,
            gateway_order_id="order_Test123",
            gateway_payment_id="pay_Test123",
            signature_verified=True,
            is_test_mode=True,
        )

    def setUp(self):

        network_guard = patch(
            "requests.sessions.Session.request",
            side_effect=AssertionError(
                "External HTTP requests are prohibited."
            ),
        )

        network_guard.start()

        self.addCleanup(network_guard.stop)

    def request_refund(
        self,
        amount="1500.00",
        reason="Approved customer refund",
        idempotency_key=None,
    ):

        return RefundService.request_refund(
            administrator=self.administrator,
            payment_id=self.payment.id,
            amount=Decimal(amount),
            reason=reason,
            idempotency_key=idempotency_key or uuid.uuid4(),
        )

    def gateway_response(self, refund, status="processed"):

        return {
            "id": "rfnd_Test123",
            "payment_id": "pay_Test123",
            "amount": refund.amount_in_paise,
            "currency": "INR",
            "status": status,
            "receipt": refund.refund_reference,
        }

    # ==========================================
    # REFUND REQUESTS
    # ==========================================

    def test_create_refund_request(self):

        refund = self.request_refund()

        self.assertIsNotNone(refund.id)

    def test_refund_payment_relationship(self):

        refund = self.request_refund()

        self.assertEqual(
            refund.payment_id,
            self.payment.id,
        )

    def test_refund_requested_by_administrator(self):

        refund = self.request_refund()

        self.assertEqual(
            refund.requested_by_id,
            self.administrator.id,
        )

    def test_initial_refund_status(self):

        refund = self.request_refund()

        self.assertEqual(
            refund.status,
            PaymentRefund.RefundStatus.REQUESTED,
        )

    def test_partial_refund_type(self):

        refund = self.request_refund("1500.00")

        self.assertEqual(
            refund.refund_type,
            PaymentRefund.RefundType.PARTIAL,
        )

    def test_full_refund_type(self):

        refund = self.request_refund("5000.00")

        self.assertEqual(
            refund.refund_type,
            PaymentRefund.RefundType.FULL,
        )

    def test_refund_currency(self):

        refund = self.request_refund()

        self.assertEqual(refund.currency, "INR")

    def test_refund_amount_in_paise(self):

        refund = self.request_refund()

        self.assertEqual(
            refund.amount_in_paise,
            150000,
        )

    def test_refund_reason(self):

        refund = self.request_refund(
            reason="Product returned"
        )

        self.assertEqual(
            refund.reason,
            "Product returned",
        )

    # ==========================================
    # REFUND FINANCIAL VALIDATION
    # ==========================================

    def test_excessive_refund_rejected(self):

        with self.assertRaises(ValidationError):

            self.request_refund("6000.00")

    def test_zero_refund_rejected(self):

        with self.assertRaises(ValidationError):

            self.request_refund("0.00")

    def test_negative_refund_rejected(self):

        with self.assertRaises(ValidationError):

            self.request_refund("-100.00")

    def test_empty_refund_reason_rejected(self):

        with self.assertRaises(ValidationError):

            self.request_refund(reason="")

    def test_uncaptured_payment_refund_rejected(self):

        self.payment.status = (
            PaymentTransaction.PaymentStatus.PENDING
        )

        self.payment.save()

        with self.assertRaises(ValidationError):

            self.request_refund()

    def test_missing_gateway_payment_id_rejected(self):

        self.payment.gateway_payment_id = None

        self.payment.save()

        with self.assertRaises(ValidationError):

            self.request_refund()

    def test_pending_refund_reduces_available_balance(self):

        self.request_refund("3000.00")

        with self.assertRaises(ValidationError):

            self.request_refund("2500.00")

    def test_previous_refund_reduces_available_balance(self):

        self.payment.refunded_amount = Decimal("2000.00")

        self.payment.status = (
            PaymentTransaction.PaymentStatus.PARTIALLY_REFUNDED
        )

        self.payment.save()

        with self.assertRaises(ValidationError):

            self.request_refund("3500.00")

    # ==========================================
    # ADMINISTRATOR AUTHORIZATION
    # ==========================================

    def test_customer_cannot_request_refund(self):

        with self.assertRaises(ValidationError):

            RefundService.request_refund(
                administrator=self.customer,
                payment_id=self.payment.id,
                amount=Decimal("1500.00"),
                reason="Unauthorized refund",
                idempotency_key=uuid.uuid4(),
            )

    def test_inactive_administrator_rejected(self):

        self.administrator.is_active = False

        self.administrator.save()

        with self.assertRaises(ValidationError):

            self.request_refund()

    def test_live_payment_refund_rejected(self):

        self.payment.is_test_mode = False

        self.payment.save()

        with self.assertRaises(ValidationError):

            self.request_refund()

    def test_deleted_payment_refund_rejected(self):

        self.payment.soft_delete()

        with self.assertRaises(ValidationError):

            self.request_refund()

    # ==========================================
    # REFUND IDEMPOTENCY
    # ==========================================

    def test_idempotent_refund_request(self):

        key = uuid.uuid4()

        first = self.request_refund(
            idempotency_key=key
        )

        second = self.request_refund(
            idempotency_key=key
        )

        self.assertEqual(first.id, second.id)

    def test_duplicate_refund_record_prevented(self):

        key = uuid.uuid4()

        for _ in range(2):

            self.request_refund(
                idempotency_key=key
            )

        self.assertEqual(
            PaymentRefund.objects.filter(
                payment=self.payment
            ).count(),
            1,
        )

    def test_conflicting_refund_amount_rejected(self):

        key = uuid.uuid4()

        self.request_refund(
            "1500.00",
            idempotency_key=key,
        )

        with self.assertRaises(ValidationError):

            self.request_refund(
                "2000.00",
                idempotency_key=key,
            )

    def test_conflicting_refund_reason_rejected(self):

        key = uuid.uuid4()

        self.request_refund(
            reason="Original reason",
            idempotency_key=key,
        )

        with self.assertRaises(ValidationError):

            self.request_refund(
                reason="Different reason",
                idempotency_key=key,
            )

    # ==========================================
    # REFUND RETRIEVAL
    # ==========================================

    def test_customer_can_view_own_refunds(self):

        refund = self.request_refund()

        refunds = RefundService.get_refunds(
            self.customer,
            self.payment.id,
        )

        self.assertIn(refund, refunds)

    def test_customer_can_view_refund_details(self):

        refund = self.request_refund()

        result = RefundService.get_refund(
            self.customer,
            self.payment.id,
            refund.id,
        )

        self.assertEqual(result.id, refund.id)

    def test_other_customer_refund_access_rejected(self):

        refund = self.request_refund()

        with self.assertRaises(ValidationError):

            RefundService.get_refund(
                self.other_customer,
                self.payment.id,
                refund.id,
            )

    # ==========================================
    # GATEWAY REFUND RESPONSE VALIDATION
    # ==========================================

    def test_valid_gateway_refund_response(self):

        refund = self.request_refund()

        RefundService.validate_gateway_refund(
            refund,
            self.gateway_response(refund),
        )

    def test_mismatched_gateway_refund_amount(self):

        refund = self.request_refund()

        response = self.gateway_response(refund)

        response["amount"] = 100

        with self.assertRaises(
            (ValidationError, PaymentGatewayError)
        ):

            RefundService.validate_gateway_refund(
                refund,
                response,
            )

    def test_mismatched_gateway_payment_id(self):

        refund = self.request_refund()

        response = self.gateway_response(refund)

        response["payment_id"] = "pay_Invalid123"

        with self.assertRaises(
            (ValidationError, PaymentGatewayError)
        ):

            RefundService.validate_gateway_refund(
                refund,
                response,
            )

    def test_mismatched_gateway_refund_currency(self):

        refund = self.request_refund()

        response = self.gateway_response(refund)

        response["currency"] = "USD"

        with self.assertRaises(
            (ValidationError, PaymentGatewayError)
        ):

            RefundService.validate_gateway_refund(
                refund,
                response,
            )

    def test_sensitive_gateway_refund_data_removed(self):

        refund = self.request_refund()

        response = self.gateway_response(refund)

        response["secret"] = "PRIVATE_TEST_SECRET"

        response["email"] = "private@example.com"

        result = RefundService.sanitize_gateway_refund(
            response
        )

        self.assertNotIn("secret", result)

        self.assertNotIn("email", result)

    # ==========================================
    # MOCKED REFUND PROCESSING
    # ==========================================

    @patch(
        "apps.payments.refunds.RazorpayGateway",
        **{
            "validate_identifier.side_effect":
                lambda identifier, prefix: identifier,
        },
    )
    def test_process_partial_refund(self, mock_gateway):

        refund = self.request_refund("1500.00")

        gateway = (
            mock_gateway.return_value.__enter__.return_value
        )

        gateway.create_refund.return_value = (
            self.gateway_response(refund)
        )

        RefundService.process_refund(
            self.administrator,
            refund.id,
        )

        refund.refresh_from_db()

        self.payment.refresh_from_db()

        self.assertEqual(
            refund.status,
            PaymentRefund.RefundStatus.PROCESSED,
        )

        self.assertEqual(
            self.payment.refunded_amount,
            Decimal("1500.00"),
        )

        self.assertEqual(
            self.payment.status,
            PaymentTransaction.PaymentStatus.PARTIALLY_REFUNDED,
        )

    @patch(
        "apps.payments.refunds.RazorpayGateway",
        **{
            "validate_identifier.side_effect":
                lambda identifier, prefix: identifier,
        },
    )
    def test_process_full_refund(self, mock_gateway):

        refund = self.request_refund("5000.00")

        gateway = (
            mock_gateway.return_value.__enter__.return_value
        )

        gateway.create_refund.return_value = (
            self.gateway_response(refund)
        )

        RefundService.process_refund(
            self.administrator,
            refund.id,
        )

        self.payment.refresh_from_db()

        self.assertEqual(
            self.payment.status,
            PaymentTransaction.PaymentStatus.REFUNDED,
        )

        self.assertEqual(
            self.payment.refunded_amount,
            self.payment.amount,
        )

    @patch(
        "apps.payments.refunds.RazorpayGateway",
        **{
            "validate_identifier.side_effect":
                lambda identifier, prefix: identifier,
        },
    )
    def test_pending_gateway_refund(self, mock_gateway):

        refund = self.request_refund()

        gateway = (
            mock_gateway.return_value.__enter__.return_value
        )

        gateway.create_refund.return_value = (
            self.gateway_response(
                refund,
                status="pending",
            )
        )

        RefundService.process_refund(
            self.administrator,
            refund.id,
        )

        refund.refresh_from_db()

        self.payment.refresh_from_db()

        self.assertEqual(
            refund.status,
            PaymentRefund.RefundStatus.PROCESSING,
        )

        self.assertEqual(
            self.payment.refunded_amount,
            Decimal("0.00"),
        )

    @patch(
        "apps.payments.refunds.RazorpayGateway",
        **{
            "validate_identifier.side_effect":
                lambda identifier, prefix: identifier,
        },
    )
    def test_failed_gateway_refund(self, mock_gateway):

        refund = self.request_refund()

        gateway = (
            mock_gateway.return_value.__enter__.return_value
        )

        gateway.create_refund.return_value = (
            self.gateway_response(
                refund,
                status="failed",
            )
        )

        RefundService.process_refund(
            self.administrator,
            refund.id,
        )

        refund.refresh_from_db()

        self.payment.refresh_from_db()

        self.assertEqual(
            refund.status,
            PaymentRefund.RefundStatus.FAILED,
        )

        self.assertEqual(
            self.payment.refunded_amount,
            Decimal("0.00"),
        )

    @patch(
        "apps.payments.refunds.RazorpayGateway",
        **{
            "validate_identifier.side_effect":
                lambda identifier, prefix: identifier,
        },
    )
    def test_gateway_timeout_does_not_retry(
        self,
        mock_gateway,
    ):

        refund = self.request_refund()

        gateway = (
            mock_gateway.return_value.__enter__.return_value
        )

        gateway.create_refund.side_effect = (
            GatewayRequestError("Simulated timeout")
        )

        with self.assertRaisesMessage(
            ValidationError,
            "Refund could not be confirmed. Reconcile before retrying.",
        ):

            RefundService.process_refund(
                self.administrator,
                refund.id,
            )

        gateway.create_refund.assert_called_once()

        self.payment.refresh_from_db()

        self.assertEqual(
            self.payment.refunded_amount,
            Decimal("0.00"),
        )

    @patch("apps.payments.refunds.RazorpayGateway")
    def test_refund_failure_preserves_safe_diagnostics(
        self, mock_gateway
    ):
        refund = self.request_refund()
        gateway = mock_gateway.return_value.__enter__.return_value

        gateway.create_refund.side_effect = GatewayRequestError(
            "Gateway request failed.",
            http_status=400,
            provider_code="BAD_REQUEST_ERROR",
        )

        with self.assertRaises(ValidationError):
            RefundService.process_refund(
                self.administrator, refund.id
            )

        refund.refresh_from_db()
        self.payment.refresh_from_db()

        self.assertEqual(refund.status, "processing")
        self.assertEqual(
            refund.failure_code,
            "RECONCILIATION_REQUIRED",
        )
        self.assertIn("HTTP 400", refund.failure_reason)
        self.assertIn(
            "BAD_REQUEST_ERROR",
            refund.failure_reason,
        )
        self.assertEqual(
            self.payment.refunded_amount,
            Decimal("0.00"),
        )

        with self.assertRaises(ValidationError):
            RefundService.process_refund(
                self.administrator, refund.id
            )

        gateway.create_refund.assert_called_once()

    def test_customer_cannot_process_refund(self):

        refund = self.request_refund()

        with self.assertRaises(ValidationError):

            RefundService.process_refund(
                self.customer,
                refund.id,
            )

    # ==========================================
    # REFUND RESULT RECONCILIATION
    # ==========================================

    def test_processed_result_is_idempotent(self):

        refund = self.request_refund()

        refund.status = (
            PaymentRefund.RefundStatus.PROCESSING
        )

        refund.save()

        response = self.gateway_response(refund)

        for _ in range(2):

            RefundService.record_gateway_result(
                refund.id,
                response,
            )

        self.payment.refresh_from_db()

        self.assertEqual(
            self.payment.refunded_amount,
            Decimal("1500.00"),
        )

    @patch(
        "apps.payments.refunds.RazorpayGateway",
        **{
            "validate_identifier.side_effect":
                lambda identifier, prefix: identifier,
        },
    )
    def test_refresh_pending_refund(self, mock_gateway):

        refund = self.request_refund()

        refund.status = (
            PaymentRefund.RefundStatus.PROCESSING
        )

        refund.gateway_refund_id = "rfnd_Test123"

        refund.save()

        gateway = (
            mock_gateway.return_value.__enter__.return_value
        )

        gateway.fetch_refund.return_value = (
            self.gateway_response(refund)
        )

        RefundService.refresh_refund_status(
            self.administrator,
            refund.id,
        )

        refund.refresh_from_db()

        self.assertEqual(
            refund.status,
            PaymentRefund.RefundStatus.PROCESSED,
        )

    # ==========================================
    # REFUND CANCELLATION
    # ==========================================

    def test_cancel_requested_refund(self):

        refund = self.request_refund()

        RefundService.cancel_refund(
            self.administrator,
            refund.id,
        )

        refund.refresh_from_db()

        self.assertEqual(
            refund.status,
            PaymentRefund.RefundStatus.CANCELLED,
        )

    def test_processing_refund_cannot_be_cancelled(self):

        refund = self.request_refund()

        refund.status = (
            PaymentRefund.RefundStatus.PROCESSING
        )

        refund.save()

        with self.assertRaises(ValidationError):

            RefundService.cancel_refund(
                self.administrator,
                refund.id,
            )

    def test_customer_cannot_cancel_refund(self):

        refund = self.request_refund()

        with self.assertRaises(ValidationError):

            RefundService.cancel_refund(
                self.customer,
                refund.id,
            )

    def test_cancelled_refund_releases_available_balance(self):

        refund = self.request_refund("4000.00")

        RefundService.cancel_refund(
            self.administrator,
            refund.id,
        )

        second = self.request_refund("5000.00")

        self.assertEqual(
            second.amount,
            Decimal("5000.00"),
        )

    def prepare_sync_refund(self, amount="1500.00"):
        self.order.status = Order.OrderStatus.CONFIRMED
        self.order.save(update_fields=["status"])

        refund = self.request_refund(amount)
        refund.status = PaymentRefund.RefundStatus.PROCESSING
        refund.processed_by = self.administrator
        refund.save()

        return refund

    def test_sync_partial_refund(self):
        refund = self.prepare_sync_refund()

        RefundService.record_gateway_result(
            refund.id,
            self.gateway_response(refund),
        )

        self.order.refresh_from_db()
        self.payment.refresh_from_db()

        self.assertEqual(
            self.order.payment_status,
            Order.PaymentStatus.PARTIALLY_REFUNDED,
        )
        self.assertEqual(
            self.payment.refunded_amount,
            Decimal("1500.00"),
        )

    def test_sync_full_refund(self):
        refund = self.prepare_sync_refund("5000.00")

        RefundService.record_gateway_result(
            refund.id,
            self.gateway_response(refund),
        )

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.payment_status,
            Order.PaymentStatus.REFUNDED,
        )
        self.assertEqual(
            self.order.status,
            Order.OrderStatus.CONFIRMED,
        )

    def test_sync_cumulative_refunds(self):
        first = self.prepare_sync_refund("1500.00")

        RefundService.record_gateway_result(
            first.id,
            self.gateway_response(first),
        )

        second = self.prepare_sync_refund("3500.00")
        evidence = self.gateway_response(second)
        evidence["id"] = "rfnd_Second123"

        RefundService.record_gateway_result(
            second.id,
            evidence,
        )

        self.order.refresh_from_db()
        self.payment.refresh_from_db()

        self.assertEqual(
            self.order.payment_status,
            Order.PaymentStatus.REFUNDED,
        )
        self.assertEqual(
            self.payment.refunded_amount,
            Decimal("5000.00"),
        )

    def test_sync_duplicate_refund_result(self):
        refund = self.prepare_sync_refund()
        evidence = self.gateway_response(refund)

        RefundService.record_gateway_result(refund.id, evidence)
        RefundService.record_gateway_result(refund.id, evidence)

        self.payment.refresh_from_db()

        self.assertEqual(
            self.payment.refunded_amount,
            Decimal("1500.00"),
        )

    def test_sync_pending_and_failed_refund(self):
        refund = self.prepare_sync_refund()

        for gateway_status in ("pending", "failed"):
            RefundService.record_gateway_result(
                refund.id,
                self.gateway_response(refund, gateway_status),
            )

            self.order.refresh_from_db()
            self.payment.refresh_from_db()

            self.assertEqual(
                self.order.payment_status,
                Order.PaymentStatus.PAID,
            )
            self.assertEqual(
                self.payment.refunded_amount,
                Decimal("0.00"),
            )

    def test_sync_inconsistent_order_payment_status(self):
        refund = self.prepare_sync_refund()

        self.order.payment_status = Order.PaymentStatus.PENDING
        self.order.save(update_fields=["payment_status"])

        RefundService.record_gateway_result(
            refund.id,
            self.gateway_response(refund),
        )

        self.order.refresh_from_db()
        self.payment.refresh_from_db()
        refund.refresh_from_db()

        self.assertEqual(
            self.order.payment_status,
            Order.PaymentStatus.PENDING,
        )
        self.assertEqual(
            refund.status,
            PaymentRefund.RefundStatus.PROCESSED,
        )
        self.assertEqual(
            self.payment.refunded_amount,
            Decimal("1500.00"),
        )

        self.assertTrue(
            self.payment.metadata["requires_reconciliation"]
        )

        self.assertTrue(
            self.payment.metadata[
                "order_refund_reconciliation_required"
            ]
        )
