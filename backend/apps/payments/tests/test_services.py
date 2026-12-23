"""
Automated payment transaction service tests for BharatOne.

Tests payment initialization, ownership, idempotency,
gateway order creation and payment attempts.

External HTTP requests are blocked or mocked.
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
    PaymentAttempt,
)

from apps.payments.services import PaymentService
from apps.payments.gateway import GatewayRequestError


User = get_user_model()


@override_settings(
    RAZORPAY_ENABLED=True,
    RAZORPAY_TEST_MODE=True,
    RAZORPAY_KEY_ID="rzp_test_BharatOneFake",
    RAZORPAY_KEY_SECRET="fake_test_secret",
    RAZORPAY_WEBHOOK_SECRET="fake_webhook_secret",
)
class PaymentServiceTests(TestCase):
    """Test payment transaction business services."""

    @classmethod
    def setUpTestData(cls):

        cls.customer = User.objects.create_user(
            username="service_customer",
            email="service.customer@example.com",
            password="TestOnlyPassword123!",
        )

        cls.other_customer = User.objects.create_user(
            username="service_other_customer",
            email="service.other@example.com",
            password="TestOnlyPassword123!",
        )

        cls.administrator = User.objects.create_superuser(
            username="service_admin",
            email="service.admin@example.com",
            password="AdminTestPassword123!",
        )

        cls.order = Order.objects.create(
            user=cls.customer,
            payment_method=Order.PaymentMethod.UPI,
            currency="INR",
            subtotal=Decimal("5000.00"),
            discount_amount=Decimal("0.00"),
            tax_amount=Decimal("0.00"),
            shipping_charge=Decimal("0.00"),
            total_amount=Decimal("5000.00"),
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

    def initialize_payment(self):

        return PaymentService.initialize_payment(
            user=self.customer,
            order_id=self.order.id,
            idempotency_key=uuid.uuid4(),
        )

    def create_pending_payment(self):

        payment = self.initialize_payment()

        payment.status = (
            PaymentTransaction.PaymentStatus.PENDING
        )

        payment.gateway_order_id = "order_Test123"

        payment.save()

        return payment

    # ==========================================
    # PAYMENT INITIALIZATION
    # ==========================================

    def test_initialize_payment(self):

        payment = self.initialize_payment()

        self.assertEqual(
            payment.order_id,
            self.order.id,
        )

    def test_payment_customer_relationship(self):

        payment = self.initialize_payment()

        self.assertEqual(
            payment.user_id,
            self.customer.id,
        )

    def test_payment_amount_from_order(self):

        payment = self.initialize_payment()

        self.assertEqual(
            payment.amount,
            self.order.total_amount,
        )

    def test_payment_currency(self):

        payment = self.initialize_payment()

        self.assertEqual(payment.currency, "INR")

    def test_payment_method(self):

        payment = self.initialize_payment()

        self.assertEqual(payment.payment_method, "upi")

    def test_initial_payment_status(self):

        payment = self.initialize_payment()

        self.assertEqual(
            payment.status,
            PaymentTransaction.PaymentStatus.CREATED,
        )

    def test_payment_test_mode(self):

        payment = self.initialize_payment()

        self.assertTrue(payment.is_test_mode)

    def test_initial_gateway_order_id(self):

        payment = self.initialize_payment()

        self.assertFalse(payment.gateway_order_id)

    def test_initial_signature_not_verified(self):

        payment = self.initialize_payment()

        self.assertFalse(payment.signature_verified)

    # ==========================================
    # IDEMPOTENCY
    # ==========================================

    def test_idempotent_payment_initialization(self):

        key = uuid.uuid4()

        first = PaymentService.initialize_payment(
            user=self.customer,
            order_id=self.order.id,
            idempotency_key=key,
        )

        second = PaymentService.initialize_payment(
            user=self.customer,
            order_id=self.order.id,
            idempotency_key=key,
        )

        self.assertEqual(first.id, second.id)

    def test_idempotency_prevents_duplicate_records(self):

        key = uuid.uuid4()

        for _ in range(2):

            PaymentService.initialize_payment(
                user=self.customer,
                order_id=self.order.id,
                idempotency_key=key,
            )

        self.assertEqual(
            PaymentTransaction.objects.filter(
                order=self.order,
            ).count(),
            1,
        )

    def test_second_payment_for_same_order_rejected(self):

        self.initialize_payment()

        with self.assertRaises(ValidationError):

            self.initialize_payment()

    def test_invalid_idempotency_key_rejected(self):

        with self.assertRaises(ValidationError):

            PaymentService.initialize_payment(
                user=self.customer,
                order_id=self.order.id,
                idempotency_key="invalid-key",
            )

    # ==========================================
    # PAYMENT AUTHORIZATION
    # ==========================================

    def test_other_customer_order_rejected(self):

        with self.assertRaises(ValidationError):

            PaymentService.initialize_payment(
                user=self.other_customer,
                order_id=self.order.id,
                idempotency_key=uuid.uuid4(),
            )

    def test_administrator_payment_rejected(self):

        with self.assertRaises(ValidationError):

            PaymentService.initialize_payment(
                user=self.administrator,
                order_id=self.order.id,
                idempotency_key=uuid.uuid4(),
            )

    def test_inactive_customer_rejected(self):

        self.customer.is_active = False
        self.customer.save()

        with self.assertRaises(ValidationError):

            self.initialize_payment()

    def test_nonexistent_order_rejected(self):

        with self.assertRaises(ValidationError):

            PaymentService.initialize_payment(
                user=self.customer,
                order_id=uuid.uuid4(),
                idempotency_key=uuid.uuid4(),
            )

    def test_cancelled_order_rejected(self):

        self.order.status = (
            Order.OrderStatus.CANCELLED
        )

        self.order.save()

        with self.assertRaises(ValidationError):

            self.initialize_payment()

    def test_paid_order_rejected(self):

        self.order.payment_status = (
            Order.PaymentStatus.PAID
        )

        self.order.save()

        with self.assertRaises(ValidationError):

            self.initialize_payment()

    def test_cod_order_rejected(self):

        self.order.payment_method = (
            Order.PaymentMethod.COD
        )

        self.order.save()

        with self.assertRaises(ValidationError):

            self.initialize_payment()

    # ==========================================
    # PAYMENT RETRIEVAL
    # ==========================================

    def test_get_customer_payments(self):

        payment = self.initialize_payment()

        payments = PaymentService.get_payments(
            self.customer
        )

        self.assertIn(payment, payments)

    def test_other_customer_payment_list_empty(self):

        self.initialize_payment()

        payments = PaymentService.get_payments(
            self.other_customer
        )

        self.assertEqual(payments.count(), 0)

    def test_get_payment_by_id(self):

        payment = self.initialize_payment()

        result = PaymentService.get_payment(
            self.customer,
            payment.id,
        )

        self.assertEqual(result.id, payment.id)

    def test_get_payment_by_reference(self):

        payment = self.initialize_payment()

        result = PaymentService.get_payment_by_reference(
            self.customer,
            payment.payment_reference,
        )

        self.assertEqual(result.id, payment.id)

    def test_other_customer_payment_access_rejected(self):

        payment = self.initialize_payment()

        with self.assertRaises(ValidationError):

            PaymentService.get_payment(
                self.other_customer,
                payment.id,
            )

    def test_deleted_payment_excluded(self):

        payment = self.initialize_payment()

        payment.soft_delete()

        payments = PaymentService.get_payments(
            self.customer
        )

        self.assertNotIn(payment, payments)

    # ==========================================
    # MOCKED GATEWAY ORDER CREATION
    # ==========================================

    @patch("apps.payments.services.RazorpayGateway")
    def test_create_gateway_order(self, mock_gateway):

        payment = self.initialize_payment()

        gateway = (
            mock_gateway.return_value.__enter__.return_value
        )

        from apps.payments.gateway import RazorpayGateway

        gateway.validate_identifier.side_effect = (
            RazorpayGateway.validate_identifier
        )

        gateway.create_order.return_value = {
            "id": "order_Test123",
            "amount": 500000,
            "currency": "INR",
            "receipt": payment.payment_reference,
            "status": "created",
        }

        PaymentService.create_gateway_order(
            self.customer,
            payment.id,
        )

        payment.refresh_from_db()

        self.assertEqual(
            payment.gateway_order_id,
            "order_Test123",
        )

        self.assertEqual(
            payment.status,
            PaymentTransaction.PaymentStatus.PENDING,
        )

    @patch("apps.payments.services.RazorpayGateway")
    def test_existing_gateway_order_not_recreated(
        self,
        mock_gateway,
    ):

        payment = self.create_pending_payment()

        PaymentService.create_gateway_order(
            self.customer,
            payment.id,
        )

        gateway = (
            mock_gateway.return_value.__enter__.return_value
        )

        gateway.create_order.assert_not_called()

    @patch("apps.payments.services.RazorpayGateway")
    def test_gateway_failure_requires_reconciliation(
        self,
        mock_gateway,
    ):

        payment = self.initialize_payment()

        gateway = (
            mock_gateway.return_value.__enter__.return_value
        )

        gateway.create_order.side_effect = (
            GatewayRequestError("Simulated timeout")
        )

        with self.assertRaisesMessage(
            ValidationError,
            "Gateway order creation could not be confirmed. Reconcile before retrying.",
        ):

            PaymentService.create_gateway_order(
                self.customer,
                payment.id,
            )

        payment.refresh_from_db()

        self.assertEqual(
            payment.failure_code,
            "RECONCILIATION_REQUIRED",
        )

        gateway.create_order.assert_called_once()

    # ==========================================
    # PAYMENT ATTEMPTS
    # ==========================================

    def test_create_payment_attempt(self):

        payment = self.create_pending_payment()

        attempt = PaymentService.create_payment_attempt(
            self.customer,
            payment.id,
        )

        self.assertEqual(
            attempt.payment_id,
            payment.id,
        )

    def test_first_attempt_number(self):

        payment = self.create_pending_payment()

        attempt = PaymentService.create_payment_attempt(
            self.customer,
            payment.id,
        )

        self.assertEqual(attempt.attempt_number, 1)

    def test_attempt_amount(self):

        payment = self.create_pending_payment()

        attempt = PaymentService.create_payment_attempt(
            self.customer,
            payment.id,
        )

        self.assertEqual(
            attempt.amount,
            payment.amount,
        )

    def test_initial_attempt_status(self):

        payment = self.create_pending_payment()

        attempt = PaymentService.create_payment_attempt(
            self.customer,
            payment.id,
        )

        self.assertEqual(
            attempt.status,
            PaymentAttempt.AttemptStatus.INITIATED,
        )

    def test_active_attempt_reused(self):

        payment = self.create_pending_payment()

        first = PaymentService.create_payment_attempt(
            self.customer,
            payment.id,
        )

        second = PaymentService.create_payment_attempt(
            self.customer,
            payment.id,
        )

        self.assertEqual(first.id, second.id)

    def test_failed_attempt_allows_next_attempt(self):

        payment = self.create_pending_payment()

        first = PaymentService.create_payment_attempt(
            self.customer,
            payment.id,
        )

        first.status = PaymentAttempt.AttemptStatus.FAILED

        first.save()

        second = PaymentService.create_payment_attempt(
            self.customer,
            payment.id,
        )

        self.assertEqual(second.attempt_number, 2)

    def test_attempt_without_gateway_order_rejected(self):

        payment = self.initialize_payment()

        with self.assertRaises(ValidationError):

            PaymentService.create_payment_attempt(
                self.customer,
                payment.id,
            )

    def test_other_customer_attempt_rejected(self):

        payment = self.create_pending_payment()

        with self.assertRaises(ValidationError):

            PaymentService.create_payment_attempt(
                self.other_customer,
                payment.id,
            )

    def test_payment_attempt_limit(self):

        payment = self.create_pending_payment()

        for number in range(1, 6):

            PaymentAttempt.objects.create(
                payment=payment,
                attempt_number=number,
                amount=payment.amount,
                currency="INR",
                status=PaymentAttempt.AttemptStatus.FAILED,
            )

        with self.assertRaises(ValidationError):

            PaymentService.create_payment_attempt(
                self.customer,
                payment.id,
            )

    def test_get_payment_attempts(self):

        payment = self.create_pending_payment()

        attempt = PaymentService.create_payment_attempt(
            self.customer,
            payment.id,
        )

        attempts = PaymentService.get_payment_attempts(
            self.customer,
            payment.id,
        )

        self.assertIn(attempt, attempts)

    # ==========================================
    # PAYMENT SUMMARY
    # ==========================================

    def test_payment_summary(self):

        payment = self.initialize_payment()

        summary = PaymentService.get_payment_summary(
            self.customer,
            payment.id,
        )

        self.assertEqual(
            summary["payment_reference"],
            payment.payment_reference,
        )

    def test_payment_summary_amount(self):

        payment = self.initialize_payment()

        summary = PaymentService.get_payment_summary(
            self.customer,
            payment.id,
        )

        self.assertEqual(
            Decimal(str(summary["amount"])),
            Decimal("5000.00"),
        )

    def test_payment_summary_attempt_count(self):

        payment = self.create_pending_payment()

        PaymentService.create_payment_attempt(
            self.customer,
            payment.id,
        )

        summary = PaymentService.get_payment_summary(
            self.customer,
            payment.id,
        )

        self.assertEqual(
            summary["total_attempts"],
            1,
        )

    # ==========================================
    # CHECKOUT CONFIGURATION
    # ==========================================

    def test_checkout_configuration(self):

        payment = self.create_pending_payment()

        configuration = (
            PaymentService.get_checkout_configuration(
                self.customer,
                payment.id,
            )
        )

        self.assertEqual(
            configuration["order_id"],
            "order_Test123",
        )

    def test_checkout_amount_in_paise(self):

        payment = self.create_pending_payment()

        configuration = (
            PaymentService.get_checkout_configuration(
                self.customer,
                payment.id,
            )
        )

        self.assertEqual(
            configuration["amount"],
            500000,
        )

    def test_checkout_test_mode(self):

        payment = self.create_pending_payment()

        configuration = (
            PaymentService.get_checkout_configuration(
                self.customer,
                payment.id,
            )
        )

        self.assertTrue(
            configuration["test_mode"]
        )

    def test_checkout_does_not_expose_secrets(self):

        payment = self.create_pending_payment()

        configuration = (
            PaymentService.get_checkout_configuration(
                self.customer,
                payment.id,
            )
        )

        self.assertNotIn(
            "fake_test_secret",
            str(configuration),
        )

        self.assertNotIn(
            "fake_webhook_secret",
            str(configuration),
        )

    def test_other_customer_checkout_rejected(self):

        payment = self.create_pending_payment()

        with self.assertRaises(ValidationError):

            PaymentService.get_checkout_configuration(
                self.other_customer,
                payment.id,
            )
