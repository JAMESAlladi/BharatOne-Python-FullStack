"""
Payment transaction services for BharatOne.

Manages payment initialization, gateway order creation,
payment attempts and customer transaction history.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max

from apps.orders.models import Order

from .models import (
    PaymentTransaction,
    PaymentAttempt,
)

from .gateway import (
    RazorpayGateway,
    PaymentGatewayError,
)

from .validators import (
    validate_customer,
    validate_order_for_payment,
    validate_payment_ownership,
    validate_idempotency_key,
    validate_gateway_amount,
    validate_gateway_currency,
)


class PaymentService:
    """Business logic for payment transactions."""

    @staticmethod
    def get_payments(user):
        """Retrieve the customer's payment history."""

        validate_customer(user)

        return PaymentTransaction.objects.filter(
            user=user,
            order__user=user,
            is_active=True,
            is_deleted=False,
        ).select_related(
            "order",
            "user",
        ).order_by(
            "-created_at"
        )

    @staticmethod
    def get_payment(user, payment_id):
        """Retrieve an individual customer payment."""

        payment = PaymentService.get_payments(
            user
        ).filter(
            id=payment_id
        ).first()

        return validate_payment_ownership(
            user,
            payment,
        )

    @staticmethod
    def get_payment_by_reference(
        user,
        payment_reference,
    ):
        """Retrieve a payment using its reference."""

        payment = PaymentService.get_payments(
            user
        ).filter(
            payment_reference=payment_reference
        ).first()

        return validate_payment_ownership(
            user,
            payment,
        )

    @staticmethod
    @transaction.atomic
    def initialize_payment(
        user,
        order_id,
        idempotency_key,
    ):
        """Create a local payment transaction safely."""

        validate_customer(user)

        idempotency_key = validate_idempotency_key(
            idempotency_key
        )

        order = Order.objects.select_for_update().filter(
            id=order_id,
            user=user,
            is_active=True,
            is_deleted=False,
        ).first()

        if not order:
            raise ValidationError(
                "Order not found."
            )

        existing = PaymentTransaction.objects.filter(
            user=user,
            idempotency_key=idempotency_key,
        ).first()

        if existing:
            if existing.order_id != order.id:
                raise ValidationError(
                    "Idempotency key already used "
                    "for another order."
                )

            return validate_payment_ownership(
                user,
                existing,
            )

        validate_order_for_payment(
            user,
            order,
        )

        existing_payment = (
            PaymentTransaction.objects.filter(
                order=order,
            ).first()
        )

        if existing_payment:
            raise ValidationError(
                "A payment already exists for this order. "
                "Retrieve or reconcile the existing payment."
            )

        return PaymentTransaction.objects.create(
            order=order,
            user=user,
            gateway=PaymentTransaction.Gateway.RAZORPAY,
            payment_method=order.payment_method,
            status=PaymentTransaction.PaymentStatus.CREATED,
            currency=order.currency,
            amount=order.total_amount,
            idempotency_key=idempotency_key,
            is_test_mode=True,
        )

    @staticmethod
    def create_gateway_order(user, payment_id):
        """Create the external Razorpay payment order."""

        with RazorpayGateway() as gateway:

            # Reserve the operation before calling Razorpay.
            with transaction.atomic():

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

                if not payment.is_test_mode:
                    raise ValidationError(
                        "Only test payments are supported."
                    )

                if payment.gateway_order_id:
                    return payment

                if (
                    payment.status
                    != PaymentTransaction.PaymentStatus.CREATED
                ):
                    raise ValidationError(
                        "Payment requires reconciliation."
                    )

                validate_order_for_payment(
                    user,
                    payment.order,
                )

                payment.status = (
                    PaymentTransaction.PaymentStatus.PENDING
                )

                payment.save(
                    update_fields=[
                        "status",
                        "updated_at",
                    ]
                )

                amount = payment.amount
                currency = payment.currency
                receipt = payment.payment_reference

            # External request outside the database lock.
            try:
                gateway_order = gateway.create_order(
                    amount=amount,
                    receipt=receipt,
                    currency=currency,
                )

                gateway_order_id = (
                    gateway.validate_identifier(
                        gateway_order.get("id"),
                        "order_",
                    )
                )

                validate_gateway_amount(
                    payment,
                    gateway_order.get("amount"),
                )

                validate_gateway_currency(
                    payment,
                    gateway_order.get("currency"),
                )

                if gateway_order.get("receipt") != receipt:
                    raise ValidationError(
                        "Gateway receipt mismatch."
                    )

            except (
                PaymentGatewayError,
                ValidationError,
            ) as exc:

                PaymentTransaction.objects.filter(
                    id=payment_id,
                    gateway_order_id__isnull=True,
                ).update(
                    failure_code="RECONCILIATION_REQUIRED",
                    failure_reason=(
                        "Gateway order creation could "
                        "not be confirmed."
                    ),
                )

                raise ValidationError(
                    "Gateway order creation could not "
                    "be confirmed. Reconcile before retrying."
                ) from exc

            with transaction.atomic():

                payment = (
                    PaymentTransaction.objects
                    .select_for_update()
                    .get(id=payment_id)
                )

                validate_payment_ownership(
                    user,
                    payment,
                )

                if (
                    payment.gateway_order_id
                    and payment.gateway_order_id
                    != gateway_order_id
                ):
                    raise ValidationError(
                        "Conflicting gateway order."
                    )

                payment.gateway_order_id = gateway_order_id

                payment.failure_code = ""
                payment.failure_reason = ""

                payment.save(
                    update_fields=[
                        "gateway_order_id",
                        "failure_code",
                        "failure_reason",
                        "updated_at",
                    ]
                )

                return payment

    @staticmethod
    def create_payment(
        user,
        order_id,
        idempotency_key,
    ):
        """Initialize payment and create its gateway order."""

        RazorpayGateway.validate_configuration()

        payment = PaymentService.initialize_payment(
            user=user,
            order_id=order_id,
            idempotency_key=idempotency_key,
        )

        return PaymentService.create_gateway_order(
            user=user,
            payment_id=payment.id,
        )

    @staticmethod
    @transaction.atomic
    def create_payment_attempt(
        user,
        payment_id,
    ):
        """Record a new local payment attempt."""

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

        validate_order_for_payment(
            user,
            payment.order,
        )

        if not payment.gateway_order_id:
            raise ValidationError(
                "Gateway order has not been created."
            )

        if (
            payment.status
            != PaymentTransaction.PaymentStatus.PENDING
        ):
            raise ValidationError(
                "Payment is not eligible for another attempt."
            )

        active_attempt = payment.attempts.filter(
            status__in=[
                PaymentAttempt.AttemptStatus.INITIATED,
                PaymentAttempt.AttemptStatus.PENDING,
                PaymentAttempt.AttemptStatus.AUTHORIZED,
            ]
        ).first()

        if active_attempt:
            return active_attempt

        last_attempt = payment.attempts.aggregate(
            maximum=Max("attempt_number")
        )["maximum"] or 0

        maximum_attempts = settings.PAYMENT_SETTINGS[
            "MAX_PAYMENT_ATTEMPTS"
        ]

        if last_attempt >= maximum_attempts:
            raise ValidationError(
                "Maximum payment attempts reached."
            )

        return PaymentAttempt.objects.create(
            payment=payment,
            attempt_number=last_attempt + 1,
            payment_method=payment.payment_method,
            amount=payment.amount,
            currency=payment.currency,
            status=PaymentAttempt.AttemptStatus.INITIATED,
        )

    @staticmethod
    def get_payment_attempts(user, payment_id):
        """Retrieve payment attempt history."""

        payment = PaymentService.get_payment(
            user,
            payment_id,
        )

        return payment.attempts.filter(
            is_active=True,
            is_deleted=False,
        ).order_by(
            "-attempt_number"
        )

    @staticmethod
    def get_payment_summary(user, payment_id):
        """Return a customer payment summary."""

        payment = PaymentService.get_payment(
            user,
            payment_id,
        )

        return {
            "payment_id": str(payment.id),
            "payment_reference": payment.payment_reference,
            "order_id": str(payment.order_id),
            "order_number": payment.order.order_number,
            "gateway": payment.gateway,
            "payment_method": payment.payment_method,
            "status": payment.status,
            "currency": payment.currency,
            "amount": payment.amount,
            "refunded_amount": payment.refunded_amount,
            "refundable_amount": payment.refundable_amount,
            "signature_verified": payment.signature_verified,
            "is_test_mode": payment.is_test_mode,
            "total_attempts": payment.attempts.count(),
            "is_successful": payment.is_successful,
            "can_refund": payment.can_refund,
            "created_at": payment.created_at,
            "updated_at": payment.updated_at,
        }

    @staticmethod
    def get_checkout_configuration(user, payment_id):
        """Return public gateway checkout configuration."""

        RazorpayGateway.validate_configuration()

        payment = PaymentService.get_payment(
            user,
            payment_id,
        )

        validate_order_for_payment(
            user,
            payment.order,
        )

        if not payment.gateway_order_id:
            raise ValidationError(
                "Gateway order is not available."
            )

        if (
            payment.status
            != PaymentTransaction.PaymentStatus.PENDING
        ):
            raise ValidationError(
                "Payment is not available for checkout."
            )

        if not payment.is_test_mode:
            raise ValidationError(
                "Only test payments are supported."
            )

        return {
            "key": settings.RAZORPAY_KEY_ID,
            "order_id": payment.gateway_order_id,
            "amount": payment.amount_in_paise,
            "currency": payment.currency,
            "name": "BharatOne",
            "description": (
                f"Payment for order "
                f"{payment.order.order_number}"
            ),
            "payment_reference": payment.payment_reference,
            "test_mode": True,
        }
