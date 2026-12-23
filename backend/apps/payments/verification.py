"""
Payment verification services for BharatOne.

Verifies checkout signatures and retrieves authoritative
payment information from the Razorpay test gateway.
"""

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.orders.models import Order

from .models import PaymentTransaction

from .services import PaymentService

from .gateway import (
    RazorpayGateway,
    PaymentGatewayError,
)

from .validators import (
    validate_payment_ownership,
    validate_gateway_amount,
    validate_gateway_currency,
    validate_gateway_order_id,
)


class PaymentVerificationService:
    """Secure server-side payment verification."""

    @staticmethod
    def validate_gateway_payment(
        payment,
        gateway_payment,
        gateway_payment_id,
    ):
        """Validate authoritative gateway payment details."""

        if not isinstance(gateway_payment, dict):
            raise ValidationError(
                "Invalid gateway payment response."
            )

        if gateway_payment.get("id") != gateway_payment_id:
            raise ValidationError(
                "Gateway payment identifier mismatch."
            )

        validate_gateway_order_id(
            payment,
            gateway_payment.get("order_id"),
        )

        validate_gateway_amount(
            payment,
            gateway_payment.get("amount"),
        )

        validate_gateway_currency(
            payment,
            gateway_payment.get("currency"),
        )

        if gateway_payment.get("status") != "captured":
            raise ValidationError(
                "Payment has not been captured."
            )

        if gateway_payment.get("captured") is not True:
            raise ValidationError(
                "Payment capture could not be confirmed."
            )

        return True

    @staticmethod
    def sanitize_gateway_payment(gateway_payment):
        """Return only permitted payment response fields."""

        allowed_fields = (
            "id",
            "order_id",
            "amount",
            "currency",
            "status",
            "captured",
            "method",
            "created_at",
            "amount_refunded",
            "refund_status",
        )

        return {
            field: gateway_payment.get(field)
            for field in allowed_fields
            if field in gateway_payment
        }

    @staticmethod
    def verify_checkout_signature(
        user,
        payment_id,
        gateway_payment_id,
        signature,
    ):
        """Verify checkout signature using the stored order ID."""

        payment = PaymentService.get_payment(
            user,
            payment_id,
        )

        if not payment.is_test_mode:
            raise ValidationError(
                "Only test-mode payments are supported."
            )

        if not payment.gateway_order_id:
            raise ValidationError(
                "Gateway order is not available."
            )

        try:
            RazorpayGateway.verify_payment_signature(
                gateway_order_id=payment.gateway_order_id,
                gateway_payment_id=gateway_payment_id,
                signature=signature,
            )

        except PaymentGatewayError as exc:
            raise ValidationError(
                "Payment signature verification failed."
            ) from exc

        return payment

    @staticmethod
    def fetch_verified_payment(
        payment,
        gateway_payment_id,
    ):
        """Retrieve and verify captured gateway payment."""

        if not payment.is_test_mode:
            raise ValidationError(
                "Only test-mode payments are supported."
            )

        try:
            with RazorpayGateway() as gateway:

                gateway_payment = gateway.fetch_payment(
                    gateway_payment_id
                )

        except PaymentGatewayError as exc:
            raise ValidationError(
                "Unable to verify payment with gateway."
            ) from exc

        PaymentVerificationService.validate_gateway_payment(
            payment,
            gateway_payment,
            gateway_payment_id,
        )

        return (
            PaymentVerificationService
            .sanitize_gateway_payment(gateway_payment)
        )

    @staticmethod
    @transaction.atomic
    def record_verified_signature(
        user,
        payment_id,
        gateway_payment,
    ):
        """Record verified evidence without finalizing the order."""

        payment = (
            PaymentTransaction.objects
            .select_for_update()
            .filter(id=payment_id)
            .first()
        )

        validate_payment_ownership(
            user,
            payment,
        )

        gateway_payment_id = gateway_payment.get("id")

        PaymentVerificationService.validate_gateway_payment(
            payment,
            gateway_payment,
            gateway_payment_id,
        )

        if (
            payment.gateway_payment_id
            and payment.gateway_payment_id
            != gateway_payment_id
        ):
            raise ValidationError(
                "Conflicting gateway payment identifier."
            )

        duplicate = PaymentTransaction.objects.filter(
            gateway_payment_id=gateway_payment_id,
        ).exclude(
            id=payment.id,
        ).exists()

        if duplicate:
            raise ValidationError(
                "Gateway payment is already associated "
                "with another transaction."
            )

        payment.gateway_payment_id = gateway_payment_id

        payment.signature_verified = True

        metadata = dict(payment.metadata or {})

        metadata["verified_gateway_payment"] = (
            PaymentVerificationService
            .sanitize_gateway_payment(gateway_payment)
        )

        metadata["requires_reconciliation"] = True

        payment.metadata = metadata

        payment.save(
            update_fields=[
                "gateway_payment_id",
                "signature_verified",
                "metadata",
                "updated_at",
            ]
        )

        return payment

    @staticmethod
    def verify_payment(
        user,
        payment_id,
        gateway_payment_id,
        signature,
    ):
        """Execute the complete verification workflow."""

        payment = (
            PaymentVerificationService
            .verify_checkout_signature(
                user=user,
                payment_id=payment_id,
                gateway_payment_id=gateway_payment_id,
                signature=signature,
            )
        )

        gateway_payment = (
            PaymentVerificationService
            .fetch_verified_payment(
                payment=payment,
                gateway_payment_id=gateway_payment_id,
            )
        )

        payment = (
            PaymentVerificationService
            .record_verified_signature(
                user=user,
                payment_id=payment.id,
                gateway_payment=gateway_payment,
            )
        )

        return {
            "payment_id": str(payment.id),
            "payment_reference": payment.payment_reference,
            "gateway_payment_id": payment.gateway_payment_id,
            "gateway_order_id": payment.gateway_order_id,
            "signature_verified": payment.signature_verified,
            "gateway_capture_verified": True,
            "amount": payment.amount,
            "currency": payment.currency,
            "status": payment.status,
            "requires_reconciliation": True,
            "is_test_mode": payment.is_test_mode,
        }
