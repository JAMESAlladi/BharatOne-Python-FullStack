"""
Razorpay gateway integration for BharatOne.

Supports test-mode payment orders, payment verification,
refund submission and gateway status retrieval.
"""

import hashlib
import hmac
import re

import requests

from django.conf import settings

from .validators import (
    validate_payment_amount,
    validate_decimal_amount,
    validate_currency,
)


class PaymentGatewayError(Exception):
    """Base exception for payment gateway errors."""


class GatewayConfigurationError(PaymentGatewayError):
    """Raised when gateway configuration is invalid."""


class GatewayRequestError(PaymentGatewayError):
    """Raised when a gateway request fails."""

    SAFE_PROVIDER_CODES = {
        "BAD_REQUEST_ERROR",
        "GATEWAY_ERROR",
        "SERVER_ERROR",
    }

    def __init__(
        self,
        message="",
        *,
        http_status=None,
        provider_code=None,
    ):
        super().__init__(message)

        self.http_status = (
            http_status
            if type(http_status) is int
            and 100 <= http_status <= 599
            else None
        )

        self.provider_code = (
            provider_code
            if isinstance(provider_code, str)
            and provider_code in self.SAFE_PROVIDER_CODES
            else None
        )

    def diagnostic_summary(self):
        parts = []

        if self.http_status is not None:
            parts.append(f"HTTP {self.http_status}")

        if self.provider_code is not None:
            parts.append(f"Provider code: {self.provider_code}")

        return "; ".join(parts)


class GatewayVerificationError(PaymentGatewayError):
    """Raised when signature verification fails."""


class RazorpayGateway:
    """Server-side Razorpay test-mode gateway client."""

    BASE_URL = "https://api.razorpay.com/v1"

    def __init__(self):
        self.validate_configuration()

        self.session = requests.Session()

        self.session.auth = (
            settings.RAZORPAY_KEY_ID,
            settings.RAZORPAY_KEY_SECRET,
        )

        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json",
        })

        self.timeout = settings.RAZORPAY_TIMEOUT

    @staticmethod
    def validate_configuration():
        """Ensure only test-mode credentials are used."""

        if not settings.RAZORPAY_ENABLED:
            raise GatewayConfigurationError(
                "Razorpay integration is disabled."
            )

        if not settings.RAZORPAY_TEST_MODE:
            raise GatewayConfigurationError(
                "Live payments are not supported."
            )

        if not settings.RAZORPAY_KEY_ID.startswith(
            "rzp_test_"
        ):
            raise GatewayConfigurationError(
                "Valid test-mode credentials are required."
            )

        if not settings.RAZORPAY_KEY_SECRET:
            raise GatewayConfigurationError(
                "Razorpay API secret is missing."
            )

    @staticmethod
    def validate_identifier(identifier, prefix):
        """Validate a gateway resource identifier."""

        if (
            not isinstance(identifier, str)
            or len(identifier) > 150
            or not re.fullmatch(
                rf"{re.escape(prefix)}[A-Za-z0-9]+",
                identifier,
            )
        ):
            raise GatewayRequestError(
                "Invalid gateway resource identifier."
            )

        return identifier

    def _request(self, method, endpoint, payload=None, headers=None):
        """Execute an authenticated gateway API request."""

        try:
            response = self.session.request(
                method=method,
                url=f"{self.BASE_URL}/{endpoint}",
                json=payload,
                headers=headers,
                timeout=self.timeout,
                allow_redirects=False,
            )

        except requests.exceptions.Timeout as exc:
            raise GatewayRequestError(
                "Gateway request timed out. "
                "Reconcile the transaction before retrying."
            ) from exc

        except requests.exceptions.RequestException as exc:
            raise GatewayRequestError(
                "Unable to communicate with payment gateway."
            ) from exc

        if not 200 <= response.status_code < 300:
            provider_code = None

            try:
                body = response.json()
            except ValueError:
                body = None

            if isinstance(body, dict):
                error = body.get("error")

                if isinstance(error, dict):
                    provider_code = error.get("code")

            raise GatewayRequestError(
                f"Gateway returned HTTP "
                f"{response.status_code}.",
                http_status=response.status_code,
                provider_code=provider_code,
            )

        try:
            result = response.json()

        except ValueError as exc:
            raise GatewayRequestError(
                "Invalid gateway response."
            ) from exc

        if not isinstance(result, dict):
            raise GatewayRequestError(
                "Unexpected gateway response format."
            )

        return result

    def create_order(
        self,
        amount,
        receipt,
        currency="INR",
    ):
        """Create a Razorpay payment order."""

        amount = validate_payment_amount(amount)

        currency = validate_currency(currency)

        if (
            not isinstance(receipt, str)
            or not receipt.strip()
            or len(receipt) > 40
        ):
            raise GatewayRequestError(
                "Invalid payment receipt."
            )

        payload = {
            "amount": int(amount * 100),
            "currency": currency,
            "receipt": receipt,
        }

        return self._request(
            "POST",
            "orders",
            payload,
        )

    def fetch_order(self, gateway_order_id):
        """Retrieve a gateway order."""

        gateway_order_id = self.validate_identifier(
            gateway_order_id,
            "order_",
        )

        return self._request(
            "GET",
            f"orders/{gateway_order_id}",
        )

    def fetch_payment(self, gateway_payment_id):
        """Retrieve a gateway payment."""

        gateway_payment_id = self.validate_identifier(
            gateway_payment_id,
            "pay_",
        )

        return self._request(
            "GET",
            f"payments/{gateway_payment_id}",
        )

    def fetch_order_payments(self, gateway_order_id):
        """Retrieve payments associated with an order."""

        gateway_order_id = self.validate_identifier(
            gateway_order_id,
            "order_",
        )

        return self._request(
            "GET",
            f"orders/{gateway_order_id}/payments",
        )

    def create_refund(
        self,
        gateway_payment_id,
        amount,
        receipt,
    ):
        """Submit a full or partial test-mode refund."""

        gateway_payment_id = self.validate_identifier(
            gateway_payment_id,
            "pay_",
        )

        amount = validate_decimal_amount(amount)

        if (
            not isinstance(receipt, str)
            or not receipt.strip()
            or len(receipt) > 40
        ):
            raise GatewayRequestError(
                "Invalid refund receipt."
            )

        payload = {
            "amount": int(amount * 100),
            "receipt": receipt,
        }

        idempotency_key = hashlib.sha256(
            f"{gateway_payment_id}:{receipt}".encode()
        ).hexdigest()[:40]

        return self._request(
            "POST",
            f"payments/{gateway_payment_id}/refund",
            payload,
            headers={
                "X-Refund-Idempotency": idempotency_key,
            },
        )

    def fetch_refund(self, gateway_refund_id):
        """Retrieve a gateway refund."""

        gateway_refund_id = self.validate_identifier(
            gateway_refund_id,
            "rfnd_",
        )

        return self._request(
            "GET",
            f"refunds/{gateway_refund_id}",
        )

    @staticmethod
    def verify_payment_signature(
        gateway_order_id,
        gateway_payment_id,
        signature,
    ):
        """Verify the checkout signature using HMAC-SHA256."""

        RazorpayGateway.validate_configuration()

        RazorpayGateway.validate_identifier(
            gateway_order_id,
            "order_",
        )

        RazorpayGateway.validate_identifier(
            gateway_payment_id,
            "pay_",
        )

        if (
            not isinstance(signature, str)
            or not re.fullmatch(
                r"[a-fA-F0-9]{64}",
                signature,
            )
        ):
            raise GatewayVerificationError(
                "Invalid payment signature."
            )

        message = (
            f"{gateway_order_id}|{gateway_payment_id}"
        ).encode("utf-8")

        expected_signature = hmac.new(
            settings.RAZORPAY_KEY_SECRET.encode("utf-8"),
            message,
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(
            expected_signature,
            signature.lower(),
        ):
            raise GatewayVerificationError(
                "Payment signature verification failed."
            )

        return True

    @staticmethod
    def verify_webhook_signature(raw_body, signature):
        """Verify a webhook using its original request body."""

        RazorpayGateway.validate_configuration()

        secret = settings.RAZORPAY_WEBHOOK_SECRET

        if not secret:
            raise GatewayConfigurationError(
                "Webhook secret is missing."
            )

        if not isinstance(raw_body, bytes):
            raise GatewayVerificationError(
                "Original webhook request bytes are required."
            )

        if (
            not isinstance(signature, str)
            or not re.fullmatch(
                r"[a-fA-F0-9]{64}",
                signature,
            )
        ):
            raise GatewayVerificationError(
                "Invalid webhook signature."
            )

        expected_signature = hmac.new(
            secret.encode("utf-8"),
            raw_body,
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(
            expected_signature,
            signature.lower(),
        ):
            raise GatewayVerificationError(
                "Webhook signature verification failed."
            )

        return True

    def close(self):
        """Release HTTP connection resources."""

        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
