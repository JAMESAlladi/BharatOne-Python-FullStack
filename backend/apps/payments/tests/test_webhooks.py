"""
Automated payment webhook tests for BharatOne.

Tests webhook signatures, payload validation,
event registration, duplicate prevention,
and payment reconciliation evidence.

External HTTP requests are blocked or mocked.
"""

import hashlib
import hmac
import json

from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings

from apps.orders.models import Order

from apps.payments.models import (
    PaymentTransaction,
    PaymentWebhookEvent,
)

from apps.payments.webhooks import WebhookService

from apps.payments.gateway import (
    PaymentGatewayError,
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
class PaymentWebhookTests(TestCase):
    """Test Razorpay webhook processing."""

    @classmethod
    def setUpTestData(cls):

        cls.customer = User.objects.create_user(
            username="webhook_customer",
            email="webhook.customer@example.com",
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
        }

        self.payload = {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": self.gateway_payment.copy()
                }
            },
        }

        self.raw_body = json.dumps(
            self.payload
        ).encode("utf-8")

        self.signature = self.sign_payload(
            self.raw_body
        )

        self.payload_hash = hashlib.sha256(
            self.raw_body
        ).hexdigest()

    def sign_payload(self, raw_body):

        return hmac.new(
            b"fake_webhook_secret",
            raw_body,
            hashlib.sha256,
        ).hexdigest()

    def register_event(self):

        return WebhookService.register_event(
            "evt_Test123",
            self.payload,
            self.payload_hash,
        )

    # ==========================================
    # WEBHOOK SIGNATURE VALIDATION
    # ==========================================

    def test_valid_webhook_signature(self):

        WebhookService.verify_signature(
            self.raw_body,
            self.signature,
        )

    def test_invalid_webhook_signature(self):

        with self.assertRaises(
            (ValidationError, PaymentGatewayError)
        ):

            WebhookService.verify_signature(
                self.raw_body,
                "0" * 64,
            )

    def test_missing_webhook_signature(self):

        with self.assertRaises(
            (ValidationError, PaymentGatewayError)
        ):

            WebhookService.verify_signature(
                self.raw_body,
                "",
            )

    def test_modified_payload_rejected(self):

        modified_body = (
            b'{"event":"payment.failed"}'
        )

        with self.assertRaises(
            (ValidationError, PaymentGatewayError)
        ):

            WebhookService.verify_signature(
                modified_body,
                self.signature,
            )

    def test_wrong_webhook_secret_rejected(self):

        signature = hmac.new(
            b"incorrect_secret",
            self.raw_body,
            hashlib.sha256,
        ).hexdigest()

        with self.assertRaises(
            (ValidationError, PaymentGatewayError)
        ):

            WebhookService.verify_signature(
                self.raw_body,
                signature,
            )

    # ==========================================
    # WEBHOOK PAYLOAD VALIDATION
    # ==========================================

    def test_parse_valid_payload(self):

        result = WebhookService.parse_payload(
            self.raw_body
        )

        self.assertEqual(
            result["event"],
            "payment.captured",
        )

    def test_invalid_json_payload(self):

        with self.assertRaises(ValidationError):

            WebhookService.parse_payload(
                b"invalid-json"
            )

    def test_non_dictionary_payload_rejected(self):

        with self.assertRaises(ValidationError):

            WebhookService.parse_payload(
                b'["invalid"]'
            )

    def test_missing_event_type_rejected(self):

        with self.assertRaises(ValidationError):

            WebhookService.parse_payload(
                b'{"payload":{}}'
            )

    def test_invalid_event_type_rejected(self):

        with self.assertRaises(ValidationError):

            WebhookService.parse_payload(
                b'{"event":123}'
            )

    def test_oversized_payload_rejected(self):

        oversized_payload = b"x" * (
            WebhookService.MAX_PAYLOAD_SIZE + 1
        )

        with self.assertRaises(
            (ValidationError, PaymentGatewayError)
        ):

            WebhookService.verify_signature(
                oversized_payload,
                self.sign_payload(oversized_payload),
            )

    # ==========================================
    # EVENT IDENTIFIER VALIDATION
    # ==========================================

    def test_valid_event_id(self):

        WebhookService.validate_event_id(
            "evt_Test123"
        )

    def test_empty_event_id_rejected(self):

        with self.assertRaises(ValidationError):

            WebhookService.validate_event_id("")

    def test_long_event_id_rejected(self):

        with self.assertRaises(ValidationError):

            WebhookService.validate_event_id(
                "a" * 151
            )

    # ==========================================
    # WEBHOOK ENTITY EXTRACTION
    # ==========================================

    def test_extract_payment_entity(self):

        result = WebhookService.extract_entity(
            self.payload,
            "payment",
        )

        self.assertEqual(
            result["id"],
            "pay_Test123",
        )

    def test_extract_payment_amount(self):

        result = WebhookService.extract_entity(
            self.payload,
            "payment",
        )

        self.assertEqual(
            result["amount"],
            500000,
        )

    def test_missing_entity_is_empty(self):

        result = WebhookService.extract_entity(
            self.payload,
            "refund",
        )

        self.assertFalse(result)

    # ==========================================
    # SENSITIVE DATA SANITIZATION
    # ==========================================

    def test_sanitized_payload_contains_event(self):

        result = WebhookService.sanitize_payload(
            self.payload
        )

        self.assertEqual(
            result["event"],
            "payment.captured",
        )

    def test_sensitive_card_information_removed(self):

        entity = self.payload["payload"]["payment"]["entity"]

        entity["card"] = {
            "number": "TEST_CARD_PLACEHOLDER",
            "cvv": "TEST_CVV_PLACEHOLDER",
        }

        result = WebhookService.sanitize_payload(
            self.payload
        )

        self.assertNotIn(
            "TEST_CARD_PLACEHOLDER",
            str(result),
        )

        self.assertNotIn(
            "TEST_CVV_PLACEHOLDER",
            str(result),
        )

    def test_customer_email_removed(self):

        self.payload["payload"]["payment"]["entity"][
            "email"
        ] = "private@example.com"

        result = WebhookService.sanitize_payload(
            self.payload
        )

        self.assertNotIn(
            "private@example.com",
            str(result),
        )

    def test_customer_contact_removed(self):

        self.payload["payload"]["payment"]["entity"][
            "contact"
        ] = "PRIVATE_PHONE_PLACEHOLDER"

        result = WebhookService.sanitize_payload(
            self.payload
        )

        self.assertNotIn(
            "PRIVATE_PHONE_PLACEHOLDER",
            str(result),
        )

    # ==========================================
    # WEBHOOK EVENT REGISTRATION
    # ==========================================

    def test_register_webhook_event(self):

        self.register_event()

        event = PaymentWebhookEvent.objects.get(
            event_id="evt_Test123"
        )

        self.assertEqual(
            event.event_type,
            "payment.captured",
        )

    def test_registered_event_signature_verified(self):

        self.register_event()

        event = PaymentWebhookEvent.objects.get(
            event_id="evt_Test123"
        )

        self.assertTrue(
            event.signature_verified
        )

    def test_registered_event_payload_hash(self):

        self.register_event()

        event = PaymentWebhookEvent.objects.get(
            event_id="evt_Test123"
        )

        self.assertEqual(
            event.payload_hash,
            self.payload_hash,
        )

    def test_registered_event_gateway_order_id(self):

        self.register_event()

        event = PaymentWebhookEvent.objects.get(
            event_id="evt_Test123"
        )

        self.assertEqual(
            event.gateway_order_id,
            "order_Test123",
        )

    def test_duplicate_event_not_created(self):

        self.register_event()

        self.register_event()

        self.assertEqual(
            PaymentWebhookEvent.objects.filter(
                event_id="evt_Test123"
            ).count(),
            1,
        )

    def test_conflicting_event_payload_rejected(self):

        self.register_event()

        with self.assertRaises(
            (ValidationError, PaymentGatewayError)
        ):

            WebhookService.register_event(
                "evt_Test123",
                self.payload,
                "b" * 64,
            )

    # ==========================================
    # PAYMENT LOOKUP
    # ==========================================

    def test_find_payment_by_gateway_order(self):

        self.register_event()

        event = PaymentWebhookEvent.objects.get(
            event_id="evt_Test123"
        )

        result = WebhookService.find_payment(event)

        self.assertEqual(
            result.id,
            self.payment.id,
        )

    # ==========================================
    # COMPLETE WEBHOOK PROCESSING
    # ==========================================

    @patch(
        "apps.payments.webhooks."
        "PaymentVerificationService.fetch_verified_payment"
    )
    def test_receive_captured_webhook(self, mock_fetch):

        mock_fetch.return_value = self.gateway_payment

        event = WebhookService.receive_webhook(
            raw_body=self.raw_body,
            signature=self.signature,
            event_id="evt_Test123",
        )

        self.assertEqual(
            event.status,
            PaymentWebhookEvent.EventStatus.PROCESSED,
        )

        self.assertTrue(
            event.signature_verified
        )

    @patch(
        "apps.payments.webhooks."
        "PaymentVerificationService.fetch_verified_payment"
    )
    def test_webhook_records_payment_id(self, mock_fetch):

        mock_fetch.return_value = self.gateway_payment

        WebhookService.receive_webhook(
            raw_body=self.raw_body,
            signature=self.signature,
            event_id="evt_Test123",
        )

        self.payment.refresh_from_db()

        self.assertEqual(
            self.payment.gateway_payment_id,
            "pay_Test123",
        )

    @patch(
        "apps.payments.webhooks."
        "PaymentVerificationService.fetch_verified_payment"
    )
    def test_webhook_requires_reconciliation(self, mock_fetch):

        mock_fetch.return_value = self.gateway_payment

        WebhookService.receive_webhook(
            raw_body=self.raw_body,
            signature=self.signature,
            event_id="evt_Test123",
        )

        self.payment.refresh_from_db()

        self.assertTrue(
            self.payment.metadata["requires_reconciliation"]
        )

    @patch(
        "apps.payments.webhooks."
        "PaymentVerificationService.fetch_verified_payment"
    )
    def test_webhook_does_not_finalize_payment(
        self,
        mock_fetch,
    ):

        mock_fetch.return_value = self.gateway_payment

        WebhookService.receive_webhook(
            raw_body=self.raw_body,
            signature=self.signature,
            event_id="evt_Test123",
        )

        self.payment.refresh_from_db()

        self.assertEqual(
            self.payment.status,
            PaymentTransaction.PaymentStatus.PENDING,
        )

    @patch(
        "apps.payments.webhooks."
        "PaymentVerificationService.fetch_verified_payment"
    )
    def test_webhook_does_not_mark_order_paid(
        self,
        mock_fetch,
    ):

        mock_fetch.return_value = self.gateway_payment

        WebhookService.receive_webhook(
            raw_body=self.raw_body,
            signature=self.signature,
            event_id="evt_Test123",
        )

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.payment_status,
            Order.PaymentStatus.PENDING,
        )

    @patch(
        "apps.payments.webhooks."
        "PaymentVerificationService.fetch_verified_payment"
    )
    def test_duplicate_processed_webhook(self, mock_fetch):

        mock_fetch.return_value = self.gateway_payment

        for _ in range(2):

            WebhookService.receive_webhook(
                raw_body=self.raw_body,
                signature=self.signature,
                event_id="evt_Test123",
            )

        self.assertEqual(
            PaymentWebhookEvent.objects.filter(
                event_id="evt_Test123"
            ).count(),
            1,
        )

        mock_fetch.assert_called_once()

    def test_invalid_signature_does_not_register_event(self):

        with self.assertRaises(
            (ValidationError, GatewayVerificationError)
        ):

            WebhookService.receive_webhook(
                raw_body=self.raw_body,
                signature="0" * 64,
                event_id="evt_Invalid123",
            )

        self.assertFalse(
            PaymentWebhookEvent.objects.filter(
                event_id="evt_Invalid123"
            ).exists()
        )

    def test_unsupported_webhook_event_ignored(self):

        raw_body = json.dumps({
            "event": "unsupported.test.event",
            "payload": {},
        }).encode("utf-8")

        event = WebhookService.receive_webhook(
            raw_body=raw_body,
            signature=self.sign_payload(raw_body),
            event_id="evt_Unsupported123",
        )

        self.assertEqual(
            event.status,
            PaymentWebhookEvent.EventStatus.IGNORED,
        )

    @patch(
        "apps.payments.webhooks."
        "PaymentVerificationService.fetch_verified_payment"
    )
    def test_gateway_failure_marks_webhook_failed(
        self,
        mock_fetch,
    ):

        mock_fetch.side_effect = GatewayRequestError(
            "Simulated gateway timeout"
        )

        WebhookService.receive_webhook(
            raw_body=self.raw_body,
            signature=self.signature,
            event_id="evt_Test123",
        )

        event = PaymentWebhookEvent.objects.get(
            event_id="evt_Test123"
        )

        self.assertEqual(
            event.status,
            PaymentWebhookEvent.EventStatus.FAILED,
        )
