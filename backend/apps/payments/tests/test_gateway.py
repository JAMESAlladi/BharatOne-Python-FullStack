"""
Automated Razorpay gateway tests for BharatOne.

Tests configuration, gateway requests, payment signatures,
webhook signatures and refund operations.

All HTTP requests are mocked.
"""

import hashlib
import hmac
from decimal import Decimal
from unittest.mock import patch

import requests

from django.test import SimpleTestCase, override_settings

from apps.payments.gateway import (
    RazorpayGateway,
    PaymentGatewayError,
    GatewayConfigurationError,
    GatewayRequestError,
    GatewayVerificationError,
)


@override_settings(
    RAZORPAY_ENABLED=True,
    RAZORPAY_TEST_MODE=True,
    RAZORPAY_KEY_ID="rzp_test_BharatOneFake",
    RAZORPAY_KEY_SECRET="fake_test_secret",
    RAZORPAY_WEBHOOK_SECRET="fake_webhook_secret",
    RAZORPAY_CURRENCY="INR",
    RAZORPAY_TIMEOUT=30,
)
class RazorpayGatewayTests(SimpleTestCase):
    """Test gateway behavior without network access."""

    def setUp(self):

        self.session_patcher = patch(
            "apps.payments.gateway.requests.Session"
        )

        self.mock_session_class = (
            self.session_patcher.start()
        )

        self.addCleanup(
            self.session_patcher.stop
        )

        self.session = (
            self.mock_session_class.return_value
        )

        self.response = (
            self.session.request.return_value
        )

        self.response.status_code = 200
        self.response.ok = True
        self.response.json.return_value = {}

    # ==========================================
    # GATEWAY CONFIGURATION
    # ==========================================

    def test_valid_gateway_configuration(self):

        RazorpayGateway.validate_configuration()

    @override_settings(RAZORPAY_ENABLED=False)
    def test_disabled_gateway_rejected(self):

        with self.assertRaises(
            GatewayConfigurationError
        ):
            RazorpayGateway.validate_configuration()

    @override_settings(RAZORPAY_TEST_MODE=False)
    def test_live_mode_rejected(self):

        with self.assertRaises(
            GatewayConfigurationError
        ):
            RazorpayGateway.validate_configuration()

    @override_settings(
        RAZORPAY_KEY_ID="rzp_live_FakeKey"
    )
    def test_live_key_rejected(self):

        with self.assertRaises(
            GatewayConfigurationError
        ):
            RazorpayGateway.validate_configuration()

    @override_settings(RAZORPAY_KEY_ID="")
    def test_missing_key_id_rejected(self):

        with self.assertRaises(
            GatewayConfigurationError
        ):
            RazorpayGateway.validate_configuration()

    @override_settings(RAZORPAY_KEY_SECRET="")
    def test_missing_key_secret_rejected(self):

        with self.assertRaises(
            GatewayConfigurationError
        ):
            RazorpayGateway.validate_configuration()

    # ==========================================
    # GATEWAY ORDER CREATION
    # ==========================================

    def test_create_gateway_order(self):

        self.response.json.return_value = {
            "id": "order_Test123",
            "amount": 500000,
            "currency": "INR",
            "receipt": "BOPAY-TEST123",
            "status": "created",
        }

        with RazorpayGateway() as gateway:

            result = gateway.create_order(
                amount=Decimal("5000.00"),
                receipt="BOPAY-TEST123",
                currency="INR",
            )

        self.assertEqual(
            result["id"],
            "order_Test123",
        )

        self.assertEqual(
            result["amount"],
            500000,
        )

        self.session.request.assert_called_once()

    def test_order_amount_conversion(self):

        self.response.json.return_value = {
            "id": "order_Test123",
        }

        with RazorpayGateway() as gateway:

            gateway.create_order(
                amount=Decimal("1500.50"),
                receipt="BOPAY-TEST123",
                currency="INR",
            )

        request_kwargs = (
            self.session.request.call_args.kwargs
        )

        self.assertEqual(
            request_kwargs["json"]["amount"],
            150050,
        )

    def test_fetch_gateway_order(self):

        self.response.json.return_value = {
            "id": "order_Test123",
            "status": "created",
        }

        with RazorpayGateway() as gateway:

            result = gateway.fetch_order(
                "order_Test123"
            )

        self.assertEqual(
            result["id"],
            "order_Test123",
        )

    def test_fetch_gateway_payment(self):

        self.response.json.return_value = {
            "id": "pay_Test123",
            "order_id": "order_Test123",
            "amount": 500000,
            "currency": "INR",
            "status": "captured",
            "captured": True,
        }

        with RazorpayGateway() as gateway:

            result = gateway.fetch_payment(
                "pay_Test123"
            )

        self.assertEqual(
            result["status"],
            "captured",
        )

        self.assertTrue(
            result["captured"]
        )

    def test_fetch_order_payments(self):

        self.response.json.return_value = {
            "entity": "collection",
            "count": 1,
            "items": [
                {
                    "id": "pay_Test123",
                    "status": "captured",
                }
            ],
        }

        with RazorpayGateway() as gateway:

            result = gateway.fetch_order_payments(
                "order_Test123"
            )

        self.assertEqual(
            result["count"],
            1,
        )

    # ==========================================
    # PAYMENT SIGNATURE VERIFICATION
    # ==========================================

    def test_valid_payment_signature(self):

        message = (
            "order_Test123|pay_Test123"
        ).encode("utf-8")

        signature = hmac.new(
            b"fake_test_secret",
            message,
            hashlib.sha256,
        ).hexdigest()

        with RazorpayGateway() as gateway:

            result = gateway.verify_payment_signature(
                "order_Test123",
                "pay_Test123",
                signature,
            )

        # Supports successful verification methods
        # that return True or return None.
        self.assertIsNot(result, False)

    def test_invalid_payment_signature(self):

        with RazorpayGateway() as gateway:

            try:
                result = gateway.verify_payment_signature(
                    "order_Test123",
                    "pay_Test123",
                    "0" * 64,
                )

            except GatewayVerificationError:
                return

        self.assertIs(result, False)

    def test_modified_payment_id_signature(self):

        signature = hmac.new(
            b"fake_test_secret",
            b"order_Test123|pay_Test123",
            hashlib.sha256,
        ).hexdigest()

        with RazorpayGateway() as gateway:

            try:
                result = gateway.verify_payment_signature(
                    "order_Test123",
                    "pay_Modified123",
                    signature,
                )

            except GatewayVerificationError:
                return

        self.assertIs(result, False)

    def test_modified_order_id_signature(self):

        signature = hmac.new(
            b"fake_test_secret",
            b"order_Test123|pay_Test123",
            hashlib.sha256,
        ).hexdigest()

        with RazorpayGateway() as gateway:

            try:
                result = gateway.verify_payment_signature(
                    "order_Modified123",
                    "pay_Test123",
                    signature,
                )

            except GatewayVerificationError:
                return

        self.assertIs(result, False)

    # ==========================================
    # WEBHOOK SIGNATURE VERIFICATION
    # ==========================================

    def test_valid_webhook_signature(self):

        payload = b'{"event":"payment.captured"}'

        signature = hmac.new(
            b"fake_webhook_secret",
            payload,
            hashlib.sha256,
        ).hexdigest()

        with RazorpayGateway() as gateway:

            result = gateway.verify_webhook_signature(
                payload,
                signature,
            )

        self.assertIsNot(result, False)

    def test_invalid_webhook_signature(self):

        payload = b'{"event":"payment.captured"}'

        with RazorpayGateway() as gateway:

            try:
                result = gateway.verify_webhook_signature(
                    payload,
                    "0" * 64,
                )

            except GatewayVerificationError:
                return

        self.assertIs(result, False)

    def test_modified_webhook_payload(self):

        original_payload = (
            b'{"event":"payment.captured"}'
        )

        modified_payload = (
            b'{"event":"payment.failed"}'
        )

        signature = hmac.new(
            b"fake_webhook_secret",
            original_payload,
            hashlib.sha256,
        ).hexdigest()

        with RazorpayGateway() as gateway:

            try:
                result = gateway.verify_webhook_signature(
                    modified_payload,
                    signature,
                )

            except GatewayVerificationError:
                return

        self.assertIs(result, False)

    def test_payment_secret_cannot_verify_webhook(self):

        payload = b'{"event":"payment.captured"}'

        signature = hmac.new(
            b"fake_test_secret",
            payload,
            hashlib.sha256,
        ).hexdigest()

        with RazorpayGateway() as gateway:

            try:
                result = gateway.verify_webhook_signature(
                    payload,
                    signature,
                )

            except GatewayVerificationError:
                return

        self.assertIs(result, False)

    # ==========================================
    # REFUND OPERATIONS
    # ==========================================

    def test_create_gateway_refund(self):

        self.response.json.return_value = {
            "id": "rfnd_Test123",
            "payment_id": "pay_Test123",
            "amount": 150000,
            "currency": "INR",
            "status": "processed",
        }

        with RazorpayGateway() as gateway:

            result = gateway.create_refund(
                gateway_payment_id="pay_Test123",
                amount=Decimal("1500.00"),
                receipt="BOREF-TEST123",
            )

        self.assertEqual(
            result["id"],
            "rfnd_Test123",
        )

        self.assertEqual(
            result["amount"],
            150000,
        )

    def test_refund_idempotency_key_is_stable(self):

        with RazorpayGateway() as gateway:
            for _ in range(2):
                gateway.create_refund(
                    gateway_payment_id="pay_Test123",
                    amount=Decimal("10.00"),
                    receipt="BOREF-TEST123",
                )

        calls = self.session.request.call_args_list

        first = calls[0].kwargs["headers"]["X-Refund-Idempotency"]
        second = calls[1].kwargs["headers"]["X-Refund-Idempotency"]

        self.assertEqual(first, second)
        self.assertGreaterEqual(len(first), 10)

    def test_different_refunds_use_different_keys(self):

        with RazorpayGateway() as gateway:
            for receipt in ("BOREF-FIRST123", "BOREF-SECOND123"):
                gateway.create_refund(
                    gateway_payment_id="pay_Test123",
                    amount=Decimal("10.00"),
                    receipt=receipt,
                )

        calls = self.session.request.call_args_list

        first = calls[0].kwargs["headers"]["X-Refund-Idempotency"]
        second = calls[1].kwargs["headers"]["X-Refund-Idempotency"]

        self.assertNotEqual(first, second)

    def test_refund_timeout_does_not_retry(self):

        self.session.request.side_effect = requests.exceptions.Timeout()

        with RazorpayGateway() as gateway:
            with self.assertRaises(GatewayRequestError):
                gateway.create_refund(
                    gateway_payment_id="pay_Test123",
                    amount=Decimal("10.00"),
                    receipt="BOREF-TIMEOUT123",
                )

        self.session.request.assert_called_once()

    def test_fetch_gateway_refund(self):

        self.response.json.return_value = {
            "id": "rfnd_Test123",
            "status": "processed",
        }

        with RazorpayGateway() as gateway:

            result = gateway.fetch_refund(
                "rfnd_Test123"
            )

        self.assertEqual(
            result["status"],
            "processed",
        )

    # ==========================================
    # NETWORK ERROR HANDLING
    # ==========================================

    def test_gateway_timeout(self):

        self.session.request.side_effect = (
            requests.exceptions.Timeout()
        )

        with RazorpayGateway() as gateway:

            with self.assertRaises(
                GatewayRequestError
            ):
                gateway.fetch_order(
                    "order_Test123"
                )

    def test_gateway_connection_error(self):

        self.session.request.side_effect = (
            requests.exceptions.ConnectionError()
        )

        with RazorpayGateway() as gateway:

            with self.assertRaises(
                GatewayRequestError
            ):
                gateway.fetch_payment(
                    "pay_Test123"
                )

    def test_invalid_json_response(self):

        self.response.json.side_effect = ValueError(
            "Invalid JSON"
        )

        with RazorpayGateway() as gateway:

            with self.assertRaises(
                PaymentGatewayError
            ):
                gateway.fetch_order(
                    "order_Test123"
                )

    def test_non_dictionary_response_rejected(self):

        self.response.json.return_value = [
            "invalid_response"
        ]

        with RazorpayGateway() as gateway:

            with self.assertRaises(
                PaymentGatewayError
            ):
                gateway.fetch_order(
                    "order_Test123"
                )

    def test_safe_gateway_http_diagnostics(self):

        self.response.status_code = 400
        self.response.json.return_value = {
            "error": {
                "code": "BAD_REQUEST_ERROR",
                "description": "private-test-marker",
            },
        }

        with RazorpayGateway() as gateway:
            with self.assertRaises(GatewayRequestError) as caught:
                gateway.fetch_payment("pay_Test123")

        error = caught.exception

        self.assertEqual(error.http_status, 400)
        self.assertEqual(error.provider_code, "BAD_REQUEST_ERROR")
        self.assertEqual(
            error.diagnostic_summary(),
            "HTTP 400; Provider code: BAD_REQUEST_ERROR",
        )
        self.assertNotIn(
            "private-test-marker",
            error.diagnostic_summary(),
        )

    def test_unknown_gateway_error_code_is_discarded(self):

        self.response.status_code = 400
        self.response.json.return_value = {
            "error": {"code": "private-test-marker"},
        }

        with RazorpayGateway() as gateway:
            with self.assertRaises(GatewayRequestError) as caught:
                gateway.fetch_payment("pay_Test123")

        self.assertIsNone(caught.exception.provider_code)
        self.assertEqual(
            caught.exception.diagnostic_summary(),
            "HTTP 400",
        )

    def test_non_json_gateway_error_retains_http_status(self):

        self.response.status_code = 502
        self.response.json.side_effect = ValueError("Invalid JSON")

        with RazorpayGateway() as gateway:
            with self.assertRaises(GatewayRequestError) as caught:
                gateway.fetch_payment("pay_Test123")

        self.assertEqual(
            caught.exception.diagnostic_summary(),
            "HTTP 502",
        )

    def test_gateway_session_closed(self):

        with RazorpayGateway():
            pass

        self.session.close.assert_called_once()

    def test_gateway_does_not_retry_timeout(self):

        self.session.request.side_effect = (
            requests.exceptions.Timeout()
        )

        with RazorpayGateway() as gateway:

            with self.assertRaises(
                GatewayRequestError
            ):
                gateway.create_order(
                    amount=Decimal("5000.00"),
                    receipt="BOPAY-TEST123",
                    currency="INR",
                )

        self.session.request.assert_called_once()
