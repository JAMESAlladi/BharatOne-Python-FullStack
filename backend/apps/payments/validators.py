"""
Validation utilities for BharatOne Payment Management.
"""

from decimal import Decimal, InvalidOperation
from uuid import UUID

from django.core.exceptions import ValidationError
from django.db.models import Sum

from apps.orders.models import Order

from .models import PaymentTransaction, PaymentRefund


SUPPORTED_CURRENCIES = ("INR",)

SUPPORTED_GATEWAYS = ("razorpay",)

SUPPORTED_PAYMENT_METHODS = (
    "upi",
    "card",
    "net_banking",
    "wallet",
)

MIN_PAYMENT_AMOUNT = Decimal("1.00")

MAX_PAYMENT_AMOUNT = Decimal("500000.00")

MAX_REFUND_REASON_LENGTH = 1000


VALID_PAYMENT_TRANSITIONS = {
    "created": (
        "pending",
        "authorized",
        "captured",
        "failed",
        "cancelled",
    ),
    "pending": (
        "authorized",
        "captured",
        "failed",
        "cancelled",
    ),
    "authorized": (
        "captured",
        "failed",
    ),
    "captured": (
        "partially_refunded",
        "refunded",
    ),
    "partially_refunded": (
        "partially_refunded",
        "refunded",
    ),
    "failed": (),
    "cancelled": (),
    "refunded": (),
}


def validate_customer(user):
    """Ensure the user is an active customer."""

    if not user or not user.is_authenticated:
        raise ValidationError(
            "Authentication is required."
        )

    if not user.is_active:
        raise ValidationError(
            "User account is inactive."
        )

    if user.role != "customer":
        raise ValidationError(
            "Only customers can initiate payments."
        )

    return user


def validate_administrator(user):
    """Ensure the user is an active administrator."""

    if (
        not user
        or not user.is_authenticated
        or not user.is_active
        or not user.is_superuser
    ):
        raise ValidationError(
            "Administrator permission is required."
        )

    return user


def validate_currency(currency):
    """Validate the payment currency."""

    if currency not in SUPPORTED_CURRENCIES:
        raise ValidationError(
            "Unsupported payment currency."
        )

    return currency


def validate_gateway(gateway):
    """Validate the payment gateway."""

    if gateway not in SUPPORTED_GATEWAYS:
        raise ValidationError(
            "Unsupported payment gateway."
        )

    return gateway


def validate_payment_method(payment_method):
    """Validate the online payment method."""

    if payment_method not in SUPPORTED_PAYMENT_METHODS:
        raise ValidationError(
            "Unsupported payment method."
        )

    return payment_method


def validate_decimal_amount(amount):
    """Validate a positive amount with at most two decimals."""

    if isinstance(amount, (bool, float)):
        raise ValidationError(
            "Use a decimal amount or numeric string."
        )

    try:
        amount = Decimal(str(amount))

        if not amount.is_finite() or amount <= 0:
            raise ValidationError(
                "Amount must be positive and finite."
            )

        if amount != amount.quantize(Decimal("0.01")):
            raise ValidationError(
                "Amount cannot exceed two decimal places."
            )

    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError(
            "Invalid payment amount."
        )

    return amount


def validate_payment_amount(amount):
    """Validate the configured payment amount limits."""

    amount = validate_decimal_amount(amount)

    if amount < MIN_PAYMENT_AMOUNT:
        raise ValidationError(
            "Payment amount must be at least INR 1."
        )

    if amount > MAX_PAYMENT_AMOUNT:
        raise ValidationError(
            "Payment exceeds the configured limit."
        )

    return amount


def validate_idempotency_key(key):
    """Validate the unique request identifier."""

    try:
        key = UUID(str(key))

    except (ValueError, TypeError, AttributeError):
        raise ValidationError(
            "Invalid idempotency key."
        )

    if key.int == 0:
        raise ValidationError(
            "Idempotency key cannot be empty."
        )

    return key


def validate_order_for_payment(user, order):
    """Validate order ownership and payment eligibility."""

    validate_customer(user)

    if (
        not order
        or order.user_id != user.pk
        or not order.is_active
        or order.is_deleted
    ):
        raise ValidationError(
            "Order not found."
        )

    if order.status != Order.OrderStatus.PENDING:
        raise ValidationError(
            "Order is not eligible for payment."
        )

    if order.payment_status != Order.PaymentStatus.PENDING:
        raise ValidationError(
            "Order payment is not pending."
        )

    validate_payment_method(order.payment_method)

    validate_currency(order.currency)

    validate_payment_amount(order.total_amount)

    return order


def validate_payment_ownership(user, payment):
    """Ensure customers access only their own payments."""

    validate_customer(user)

    if (
        not payment
        or payment.user_id != user.pk
        or payment.order.user_id != user.pk
        or not payment.is_active
        or payment.is_deleted
    ):
        raise ValidationError(
            "Payment not found."
        )

    return payment


def validate_payment_status_transition(
    current_status,
    new_status,
):
    """Validate payment status changes."""

    allowed_statuses = VALID_PAYMENT_TRANSITIONS.get(
        current_status,
        (),
    )

    if new_status not in allowed_statuses:
        raise ValidationError(
            f"Invalid payment status transition: "
            f"{current_status} to {new_status}."
        )

    return new_status


def validate_gateway_amount(payment, amount_in_paise):
    """Compare gateway amount against the stored amount."""

    if (
        isinstance(amount_in_paise, bool)
        or not isinstance(amount_in_paise, int)
        or amount_in_paise <= 0
    ):
        raise ValidationError(
            "Invalid gateway payment amount."
        )

    if amount_in_paise != payment.amount_in_paise:
        raise ValidationError(
            "Gateway payment amount mismatch."
        )

    return amount_in_paise


def validate_gateway_currency(payment, currency):
    """Verify the gateway currency."""

    validate_currency(currency)

    if currency != payment.currency:
        raise ValidationError(
            "Gateway currency mismatch."
        )

    return currency


def validate_gateway_order_id(payment, gateway_order_id):
    """Verify the gateway order identifier."""

    if (
        not payment.gateway_order_id
        or payment.gateway_order_id != gateway_order_id
    ):
        raise ValidationError(
            "Gateway order identifier mismatch."
        )

    return gateway_order_id


def validate_refund_reason(reason):
    """Validate the refund reason."""

    if not isinstance(reason, str):
        raise ValidationError(
            "Invalid refund reason."
        )

    reason = reason.strip()

    if not reason:
        raise ValidationError(
            "Refund reason is required."
        )

    if len(reason) > MAX_REFUND_REASON_LENGTH:
        raise ValidationError(
            "Refund reason is too long."
        )

    return reason


def validate_refund_amount(payment, amount):
    """Validate the remaining refundable balance."""

    amount = validate_decimal_amount(amount)

    if payment.status not in (
        PaymentTransaction.PaymentStatus.CAPTURED,
        PaymentTransaction.PaymentStatus.PARTIALLY_REFUNDED,
    ):
        raise ValidationError(
            "Payment is not eligible for a refund."
        )

    pending_amount = payment.refunds.filter(
        status__in=[
            PaymentRefund.RefundStatus.REQUESTED,
            PaymentRefund.RefundStatus.PROCESSING,
        ],
    ).aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0.00")

    available_amount = (
        payment.refundable_amount - pending_amount
    )

    if amount > available_amount:
        raise ValidationError(
            "Refund exceeds the available refundable amount."
        )

    return amount


def validate_refund_request(
    administrator,
    payment,
    amount,
    reason,
    idempotency_key,
):
    """Validate a complete refund request."""

    validate_administrator(administrator)

    if (
        not payment
        or not payment.is_active
        or payment.is_deleted
    ):
        raise ValidationError(
            "Payment not found."
        )

    if not payment.is_test_mode:
        raise ValidationError(
            "Only test-mode refunds are supported."
        )

    return {
        "amount": validate_refund_amount(
            payment,
            amount,
        ),
        "reason": validate_refund_reason(reason),
        "idempotency_key": validate_idempotency_key(
            idempotency_key
        ),
        "currency": validate_currency(
            payment.currency
        ),
    }
