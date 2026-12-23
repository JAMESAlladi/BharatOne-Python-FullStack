"""
Automated payment verification tests for BharatOne.

Tests signature verification, gateway payment validation,
payment ownership and reconciliation evidence.

All external HTTP requests are blocked or mocked.
"""

import hashlib
import hmac
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings

from apps.orders.models import Order

from apps.payments.models import PaymentTransaction

from apps.payments.verification import (
    PaymentVerificationService,
)

from apps.payments.gateway import (
    GatewayVerificationError,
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
class PaymentVerificationTests(TestCase):
    """Test secure payment verification behavior."""

    @classmethod
    def setUpTestData(cls):

        cls.customer = User.objects.create_user(
            username="verification_customer",
            email="verification.customer@example.com",
            password="TestOnlyPassword123!",
        )

        cls.other_customer = User.objects.create_user(
            username="verification_other",
            email="verification.other@example.com",
            password="TestOnlyPassword123!",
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

        cls.payment = PaymentTransaction.objects.create(
            order=cls.order,
            user=cls.customer,
            gateway="razorpay",
            payment_method="upi",
            amount=Decimal("5000.00"),
            currency="INR",
            status=PaymentTransaction.PaymentStatus.PENDING,
            gateway_order_id="order_Test123",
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

        self.gateway_payment = {
            "id": "pay_Test123",
            "order_id": "order_Test123",
            "amount": 500000,
            "currency": "INR",
            "status": "captured",
            "captured": True,
            "method": "upi",
            "created_at": 1700000000,
        }

        self.signature = hmac.new(
            b"fake_test_secret",
            b"order_Test123|pay_Test123",
            hashlib.sha256,
        ).hexdigest()

    # ==========================================
    # GATEWAY PAYMENT VALIDATION
    # ==========================================

    def test_valid_gateway_payment(self):

        PaymentVerificationService.validate_gateway_payment(
            self.payment,
            self.gateway_payment,
            "pay_Test123",
        )

    def test_invalid_gateway_payment_type(self):

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            PaymentVerificationService.validate_gateway_payment(
                self.payment,
                [],
                "pay_Test123",
            )

    def test_mismatched_payment_id(self):

        self.gateway_payment["id"] = "pay_Invalid123"

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            PaymentVerificationService.validate_gateway_payment(
                self.payment,
                self.gateway_payment,
                "pay_Test123",
            )

    def test_mismatched_order_id(self):

        self.gateway_payment["order_id"] = (
            "order_Invalid123"
        )

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            PaymentVerificationService.validate_gateway_payment(
                self.payment,
                self.gateway_payment,
                "pay_Test123",
            )

    def test_mismatched_payment_amount(self):

        self.gateway_payment["amount"] = 100000

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            PaymentVerificationService.validate_gateway_payment(
                self.payment,
                self.gateway_payment,
                "pay_Test123",
            )

    def test_mismatched_payment_currency(self):

        self.gateway_payment["currency"] = "USD"

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            PaymentVerificationService.validate_gateway_payment(
                self.payment,
                self.gateway_payment,
                "pay_Test123",
            )

    def test_authorized_payment_not_captured(self):

        self.gateway_payment["status"] = "authorized"

        self.gateway_payment["captured"] = False

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            PaymentVerificationService.validate_gateway_payment(
                self.payment,
                self.gateway_payment,
                "pay_Test123",
            )

    def test_failed_gateway_payment_rejected(self):

        self.gateway_payment["status"] = "failed"

        self.gateway_payment["captured"] = False

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            PaymentVerificationService.validate_gateway_payment(
                self.payment,
                self.gateway_payment,
                "pay_Test123",
            )

    def test_false_capture_flag_rejected(self):

        self.gateway_payment["captured"] = False

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            PaymentVerificationService.validate_gateway_payment(
                self.payment,
                self.gateway_payment,
                "pay_Test123",
            )

    def test_boolean_payment_amount_rejected(self):

        self.gateway_payment["amount"] = True

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            PaymentVerificationService.validate_gateway_payment(
                self.payment,
                self.gateway_payment,
                "pay_Test123",
            )

    # ==========================================
    # SENSITIVE DATA SANITIZATION
    # ==========================================

    def test_sanitized_payment_contains_id(self):

        result = (
            PaymentVerificationService.sanitize_gateway_payment(
                self.gateway_payment
            )
        )

        self.assertEqual(
            result["id"],
            "pay_Test123",
        )

    def test_sanitized_payment_contains_amount(self):

        result = (
            PaymentVerificationService.sanitize_gateway_payment(
                self.gateway_payment
            )
        )

        self.assertEqual(
            result["amount"],
            500000,
        )

    def test_sensitive_card_data_removed(self):

        self.gateway_payment["card"] = {
            "number": "TEST_CARD_PLACEHOLDER",
            "cvv": "TEST_CVV_PLACEHOLDER",
        }

        result = (
            PaymentVerificationService.sanitize_gateway_payment(
                self.gateway_payment
            )
        )

        self.assertNotIn("card", result)

    def test_customer_email_removed(self):

        self.gateway_payment["email"] = (
            "private@example.com"
        )

        result = (
            PaymentVerificationService.sanitize_gateway_payment(
                self.gateway_payment
            )
        )

        self.assertNotIn("email", result)

    def test_customer_contact_removed(self):

        self.gateway_payment["contact"] = (
            "TEST_PHONE_PLACEHOLDER"
        )

        result = (
            PaymentVerificationService.sanitize_gateway_payment(
                self.gateway_payment
            )
        )

        self.assertNotIn("contact", result)

    def test_gateway_secret_removed(self):

        self.gateway_payment["secret"] = (
            "private_test_secret"
        )

        result = (
            PaymentVerificationService.sanitize_gateway_payment(
                self.gateway_payment
            )
        )

        self.assertNotIn("secret", result)

    # ==========================================
    # CHECKOUT SIGNATURE VERIFICATION
    # ==========================================

    def test_valid_checkout_signature(self):

        PaymentVerificationService.verify_checkout_signature(
            self.customer,
            self.payment.id,
            "pay_Test123",
            self.signature,
        )

    def test_invalid_checkout_signature(self):

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            PaymentVerificationService.verify_checkout_signature(
                self.customer,
                self.payment.id,
                "pay_Test123",
                "0" * 64,
            )

    def test_modified_payment_signature_rejected(self):

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            PaymentVerificationService.verify_checkout_signature(
                self.customer,
                self.payment.id,
                "pay_Modified123",
                self.signature,
            )

    def test_other_customer_verification_rejected(self):

        with self.assertRaises(ValidationError):

            PaymentVerificationService.verify_checkout_signature(
                self.other_customer,
                self.payment.id,
                "pay_Test123",
                self.signature,
            )

    def test_missing_gateway_order_rejected(self):

        self.payment.gateway_order_id = None

        self.payment.save()

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            PaymentVerificationService.verify_checkout_signature(
                self.customer,
                self.payment.id,
                "pay_Test123",
                self.signature,
            )

    def test_live_payment_verification_rejected(self):

        self.payment.is_test_mode = False

        self.payment.save()

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            PaymentVerificationService.verify_checkout_signature(
                self.customer,
                self.payment.id,
                "pay_Test123",
                self.signature,
            )

    # ==========================================
    # MOCKED GATEWAY PAYMENT RETRIEVAL
    # ==========================================

    @patch("apps.payments.verification.RazorpayGateway")
    def test_fetch_verified_payment(self, mock_gateway):

        gateway = (
            mock_gateway.return_value.__enter__.return_value
        )

        gateway.fetch_payment.return_value = (
            self.gateway_payment
        )

        result = (
            PaymentVerificationService.fetch_verified_payment(
                self.payment,
                "pay_Test123",
            )
        )

        self.assertEqual(
            result["id"],
            "pay_Test123",
        )

        gateway.fetch_payment.assert_called_once_with(
            "pay_Test123"
        )

    @patch("apps.payments.verification.RazorpayGateway")
    def test_gateway_fetch_failure(self, mock_gateway):

        gateway = (
            mock_gateway.return_value.__enter__.return_value
        )

        gateway.fetch_payment.side_effect = (
            GatewayRequestError("Simulated timeout")
        )

        with self.assertRaisesMessage(
            ValidationError,
            "Unable to verify payment with gateway.",
        ):

            PaymentVerificationService.fetch_verified_payment(
                self.payment,
                "pay_Test123",
            )

    @patch("apps.payments.verification.RazorpayGateway")
    def test_gateway_returns_wrong_amount(self, mock_gateway):

        self.gateway_payment["amount"] = 100000

        gateway = (
            mock_gateway.return_value.__enter__.return_value
        )

        gateway.fetch_payment.return_value = (
            self.gateway_payment
        )

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            PaymentVerificationService.fetch_verified_payment(
                self.payment,
                "pay_Test123",
            )

    # ==========================================
    # RECORD VERIFIED PAYMENT EVIDENCE
    # ==========================================

    def test_record_verified_signature(self):

        PaymentVerificationService.record_verified_signature(
            self.customer,
            self.payment.id,
            self.gateway_payment,
        )

        self.payment.refresh_from_db()

        self.assertTrue(
            self.payment.signature_verified
        )

    def test_record_gateway_payment_id(self):

        PaymentVerificationService.record_verified_signature(
            self.customer,
            self.payment.id,
            self.gateway_payment,
        )

        self.payment.refresh_from_db()

        self.assertEqual(
            self.payment.gateway_payment_id,
            "pay_Test123",
        )

    def test_verified_payment_metadata(self):

        PaymentVerificationService.record_verified_signature(
            self.customer,
            self.payment.id,
            self.gateway_payment,
        )

        self.payment.refresh_from_db()

        self.assertIn(
            "verified_gateway_payment",
            self.payment.metadata,
        )

    def test_payment_requires_reconciliation(self):

        PaymentVerificationService.record_verified_signature(
            self.customer,
            self.payment.id,
            self.gateway_payment,
        )

        self.payment.refresh_from_db()

        self.assertTrue(
            self.payment.metadata["requires_reconciliation"]
        )

    def test_verification_does_not_finalize_payment(self):

        PaymentVerificationService.record_verified_signature(
            self.customer,
            self.payment.id,
            self.gateway_payment,
        )

        self.payment.refresh_from_db()

        self.assertEqual(
            self.payment.status,
            PaymentTransaction.PaymentStatus.PENDING,
        )

    def test_verification_does_not_mark_order_paid(self):

        PaymentVerificationService.record_verified_signature(
            self.customer,
            self.payment.id,
            self.gateway_payment,
        )

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.payment_status,
            Order.PaymentStatus.PENDING,
        )

    def test_verification_does_not_confirm_order(self):

        PaymentVerificationService.record_verified_signature(
            self.customer,
            self.payment.id,
            self.gateway_payment,
        )

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.status,
            Order.OrderStatus.PENDING,
        )

    def test_conflicting_gateway_payment_id_rejected(self):

        self.payment.gateway_payment_id = "pay_Existing123"

        self.payment.save()

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            PaymentVerificationService.record_verified_signature(
                self.customer,
                self.payment.id,
                self.gateway_payment,
            )

    def test_other_customer_cannot_record_verification(self):

        with self.assertRaises(ValidationError):

            PaymentVerificationService.record_verified_signature(
                self.other_customer,
                self.payment.id,
                self.gateway_payment,
            )

    # ==========================================
    # COMPLETE VERIFICATION WORKFLOW
    # ==========================================

    @patch(
        "apps.payments.verification."
        "PaymentVerificationService.fetch_verified_payment"
    )
    def test_complete_verification_workflow(self, mock_fetch):

        mock_fetch.return_value = self.gateway_payment

        result = PaymentVerificationService.verify_payment(
            user=self.customer,
            payment_id=self.payment.id,
            gateway_payment_id="pay_Test123",
            signature=self.signature,
        )

        self.assertTrue(
            result["signature_verified"]
        )

        self.assertTrue(
            result["gateway_capture_verified"]
        )

        self.assertTrue(
            result["requires_reconciliation"]
        )

    @patch(
        "apps.payments.verification."
        "PaymentVerificationService.fetch_verified_payment"
    )
    def test_invalid_signature_prevents_gateway_fetch(
        self,
        mock_fetch,
    ):

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            PaymentVerificationService.verify_payment(
                user=self.customer,
                payment_id=self.payment.id,
                gateway_payment_id="pay_Test123",
                signature="0" * 64,
            )

        mock_fetch.assert_not_called()
