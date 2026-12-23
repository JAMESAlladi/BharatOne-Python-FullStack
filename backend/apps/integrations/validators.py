
import json
import uuid

from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError

from .models import IntegrationEvent, TransactionAuditLog


SUPPORTED_MODULES = {
    "accounts",
    "products",
    "cart",
    "orders",
    "payments",
    "shipping",
    "integrations",
}

SUPPORTED_CURRENCIES = {"INR"}

MAX_PAYLOAD_BYTES = 65536
MAX_RETRIES = 3
MAX_TEXT_LENGTH = 1000
MAX_AMOUNT = Decimal("99999999999999.99")

SENSITIVE_FIELDS = {
    "password",
    "password_confirmation",
    "access_token",
    "refresh_token",
    "authorization",
    "token",
    "secret_key",
    "api_key",
    "key_secret",
    "webhook_secret",
    "signature",
    "card_number",
    "card_details",
    "cvv",
    "cvc",
    "otp",
    "pin",
    "bank_account",
    "account_number",
    "razorpay_signature",
    "razorpay_key_secret",
    "client_secret",
    "credentials",
    "email",
    "phone_number",
    "shipping_address",
    "shipping_address_snapshot",
}

VALID_EVENT_TRANSITIONS = {
    "pending": {"processing"},
    "processing": {"completed", "failed"},
    "completed": set(),
    "failed": {"processing"},
}


def validate_administrator(actor):
    """
    Validate administrator permissions.
    """
    if (
        actor is None
        or not actor.is_authenticated
        or not actor.is_active
        or not actor.is_superuser
    ):
        raise ValidationError(
            "Administrator access is required."
        )

    return actor


def validate_customer(user):
    """
    Validate an authenticated customer.
    """
    if (
        user is None
        or not user.is_authenticated
        or not user.is_active
        or getattr(user, "role", None) != "customer"
    ):
        raise ValidationError(
            "An active customer account is required."
        )

    return user


def validate_module(module):
    if (
        not isinstance(module, str)
        or module not in SUPPORTED_MODULES
    ):
        raise ValidationError(
            "Unsupported integration module."
        )

    return module


def validate_event_type(event_type):
    if event_type not in IntegrationEvent.EventType.values:
        raise ValidationError(
            "Invalid integration event type."
        )

    return event_type


def validate_event_status(status):
    if status not in IntegrationEvent.EventStatus.values:
        raise ValidationError(
            "Invalid integration event status."
        )

    return status


def validate_event_transition(current_status, new_status):
    validate_event_status(current_status)
    validate_event_status(new_status)

    allowed = VALID_EVENT_TRANSITIONS[current_status]

    if new_status not in allowed:
        raise ValidationError(
            f"Invalid event transition: "
            f"{current_status} to {new_status}."
        )

    return new_status


def validate_idempotency_key(value):
    """
    Validate a stable operation identifier.
    """
    try:
        key = uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError):
        raise ValidationError(
            "Invalid idempotency key."
        )

    if key.int == 0:
        raise ValidationError(
            "Idempotency key cannot be an empty UUID."
        )

    return key


def validate_currency(currency):
    if currency not in SUPPORTED_CURRENCIES:
        raise ValidationError(
            "Unsupported transaction currency."
        )

    return currency


def validate_amount(value, allow_zero=True):
    """
    Validate monetary amounts without float arithmetic.
    """
    if isinstance(value, (bool, float)):
        raise ValidationError(
            "Use a decimal value or decimal string."
        )

    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError(
            "Invalid monetary amount."
        )

    if not amount.is_finite():
        raise ValidationError(
            "Amount must be finite."
        )

    if amount < 0 or amount > MAX_AMOUNT:
        raise ValidationError(
            "Amount is outside the permitted range."
        )

    if not allow_zero and amount == 0:
        raise ValidationError(
            "Amount must be greater than zero."
        )

    if amount != amount.quantize(Decimal("0.01")):
        raise ValidationError(
            "Amount cannot exceed two decimal places."
        )

    return amount.quantize(Decimal("0.01"))


def validate_order(order):
    if order is None:
        raise ValidationError(
            "Order not found."
        )

    if not order.is_active or order.is_deleted:
        raise ValidationError(
            "Order not found."
        )

    validate_currency(order.currency)

    return order


def validate_order_ownership(user, order):
    validate_customer(user)
    validate_order(order)

    if order.user_id != user.id:
        raise ValidationError(
            "Order not found."
        )

    return order


def validate_order_status(order, allowed_statuses):
    validate_order(order)

    if order.status not in allowed_statuses:
        raise ValidationError(
            "Order status does not permit this operation."
        )

    return order


def validate_payment_order(payment, order):
    validate_order(order)

    if payment is None:
        raise ValidationError(
            "Payment transaction not found."
        )

    if not payment.is_active or payment.is_deleted:
        raise ValidationError(
            "Payment transaction not found."
        )

    if payment.order_id != order.id:
        raise ValidationError(
            "Payment does not belong to this order."
        )

    if payment.currency != order.currency:
        raise ValidationError(
            "Payment currency mismatch."
        )

    payment_amount = validate_amount(
        payment.amount,
        allow_zero=False,
    )

    order_amount = validate_amount(
        order.total_amount,
        allow_zero=False,
    )

    if payment_amount != order_amount:
        raise ValidationError(
            "Payment amount does not match order total."
        )

    return payment


def validate_shipment_order(shipment, order):
    validate_order(order)

    if shipment is None:
        raise ValidationError(
            "Shipment not found."
        )

    if not shipment.is_active or shipment.is_deleted:
        raise ValidationError(
            "Shipment not found."
        )

    if shipment.order_id != order.id:
        raise ValidationError(
            "Shipment does not belong to this order."
        )

    if shipment.currency != order.currency:
        raise ValidationError(
            "Shipment currency mismatch."
        )

    return shipment


def validate_retry_count(retry_count, max_retries=MAX_RETRIES):
    if (
        isinstance(retry_count, bool)
        or not isinstance(retry_count, int)
        or isinstance(max_retries, bool)
        or not isinstance(max_retries, int)
        or not 0 <= max_retries <= MAX_RETRIES
        or not 0 <= retry_count <= max_retries
    ):
        raise ValidationError(
            "Invalid integration retry configuration."
        )

    return retry_count


def validate_text(value, field_name="Description", required=False):
    if not isinstance(value, str):
        raise ValidationError(
            f"{field_name} must be a string."
        )

    value = value.strip()

    if required and not value:
        raise ValidationError(
            f"{field_name} is required."
        )

    if len(value) > MAX_TEXT_LENGTH:
        raise ValidationError(
            f"{field_name} cannot exceed "
            f"{MAX_TEXT_LENGTH} characters."
        )

    return value


def validate_payload(payload):
    """
    Validate JSON payloads and reject known sensitive keys.

    Services must still use explicitly allowed fields.
    """
    if not isinstance(payload, dict):
        raise ValidationError(
            "Integration payload must be a dictionary."
        )

    def inspect(value, depth=0):
        if depth > 10:
            raise ValidationError(
                "Payload nesting limit exceeded."
            )

        if isinstance(value, dict):
            for key, item in value.items():
                if not isinstance(key, str):
                    raise ValidationError(
                        "Payload keys must be strings."
                    )

                normalized = (
                    key.lower()
                    .strip()
                    .replace("-", "_")
                    .replace(" ", "_")
                )

                if normalized in SENSITIVE_FIELDS:
                    raise ValidationError(
                        "Sensitive payload field is not allowed."
                    )

                inspect(item, depth + 1)

        elif isinstance(value, list):
            for item in value:
                inspect(item, depth + 1)

    inspect(payload)

    try:
        encoded = json.dumps(
            payload,
            allow_nan=False,
        ).encode("utf-8")

    except (TypeError, ValueError, OverflowError):
        raise ValidationError(
            "Payload must contain valid JSON data."
        )

    if len(encoded) > MAX_PAYLOAD_BYTES:
        raise ValidationError(
            "Integration payload exceeds the size limit."
        )

    return payload


def validate_audit_action(action):
    if action not in TransactionAuditLog.Action.values:
        raise ValidationError(
            "Invalid transaction audit action."
        )

    return action


def validate_audit_outcome(outcome):
    if outcome not in TransactionAuditLog.Outcome.values:
        raise ValidationError(
            "Invalid transaction audit outcome."
        )

    return outcome


def validate_retry_eligibility(event):
    """
    Check local event retry eligibility.

    Never automatically retry uncertain external
    payment or refund operations.
    """
    if not event.can_retry:
        raise ValidationError(
            "Integration event is not eligible for retry."
        )

    validate_retry_count(
        event.retry_count,
        event.max_retries,
    )

    if event.event_type in {
        "payment_captured",
        "payment_failed",
        "refund_processed",
        "cod_payment_collected",
    }:
        raise ValidationError(
            "Payment-related events require reconciliation."
        )

    return event
