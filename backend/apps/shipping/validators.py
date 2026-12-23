"""
Business validation rules for BharatOne Shipping.
"""

import re
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError

from apps.orders.models import Order

from .models import Shipment, DeliveryAssignment


SUPPORTED_COUNTRIES = ("IN",)

SUPPORTED_CURRENCIES = ("INR",)

SUPPORTED_SHIPPING_TYPES = (
    "standard",
    "express",
    "same_day",
)

MAX_DELIVERY_INSTRUCTIONS = 1000

MAX_DELIVERY_ATTEMPTS = 3


# Shipment status transition rules

VALID_SHIPMENT_TRANSITIONS = {
    "pending": {"assigned", "cancelled"},
    "assigned": {"packed", "cancelled", "pending"},
    "packed": {"picked_up", "cancelled"},
    "picked_up": {"in_transit"},
    "in_transit": {"out_for_delivery"},
    "out_for_delivery": {"delivered", "failed"},
    "failed": {"out_for_delivery", "returned"},
    "delivered": set(),
    "cancelled": set(),
    "returned": set(),
}


# Delivery assignment transition rules

VALID_ASSIGNMENT_TRANSITIONS = {
    "assigned": {"accepted", "rejected", "cancelled"},
    "accepted": {"in_progress", "cancelled"},
    "in_progress": {"completed"},
    "completed": set(),
    "rejected": set(),
    "cancelled": set(),
}


def validate_customer(user):
    """Validate an authenticated customer."""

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
            "Customer privileges are required."
        )

    return user


def validate_administrator(user):
    """Validate administrator privileges."""

    if (
        not user
        or not user.is_authenticated
        or not user.is_active
        or not user.is_superuser
    ):
        raise ValidationError(
            "Administrator privileges are required."
        )

    return user


def validate_postal_code(postal_code):
    """Validate a six-digit Indian PIN code."""

    if not isinstance(postal_code, str):
        raise ValidationError(
            "Postal code must be a string."
        )

    postal_code = postal_code.strip()

    if not re.fullmatch(
        r"[1-9][0-9]{5}",
        postal_code,
    ):
        raise ValidationError(
            "Enter a valid six-digit Indian PIN code."
        )

    return postal_code


def validate_country(country):
    """Validate the shipping destination country."""

    if country not in SUPPORTED_COUNTRIES:
        raise ValidationError(
            "Shipping country is not supported."
        )

    return country


def validate_currency(currency):
    """Validate the shipping currency."""

    if currency not in SUPPORTED_CURRENCIES:
        raise ValidationError(
            "Shipping currency is not supported."
        )

    return currency


def validate_shipping_type(shipping_type):
    """Validate the requested delivery method."""

    if shipping_type not in SUPPORTED_SHIPPING_TYPES:
        raise ValidationError(
            "Invalid shipping type."
        )

    return shipping_type


def validate_shipping_amount(amount):
    """Validate a non-negative monetary amount."""

    if isinstance(amount, (bool, float)):
        raise ValidationError(
            "Use a decimal value for shipping amounts."
        )

    try:
        amount = Decimal(str(amount))
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError(
            "Invalid shipping amount."
        )

    if not amount.is_finite():
        raise ValidationError(
            "Shipping amount must be finite."
        )

    if amount < Decimal("0.00"):
        raise ValidationError(
            "Shipping amount cannot be negative."
        )

    if amount > Decimal("9999999999.99"):
        raise ValidationError(
            "Shipping amount exceeds the allowed limit."
        )

    if amount != amount.quantize(Decimal("0.01")):
        raise ValidationError(
            "Shipping amount must have at most two decimal places."
        )

    return amount.quantize(Decimal("0.01"))


def validate_delivery_instructions(instructions):
    """Validate optional delivery instructions."""

    if not isinstance(instructions, str):
        raise ValidationError(
            "Delivery instructions must be text."
        )

    instructions = instructions.strip()

    if len(instructions) > MAX_DELIVERY_INSTRUCTIONS:
        raise ValidationError(
            "Delivery instructions cannot exceed "
            "1000 characters."
        )

    return instructions


def validate_shipping_zone(
    zone,
    postal_code,
    shipping_type="standard",
    payment_method="cod",
):
    """Validate shipping zone serviceability."""

    postal_code = validate_postal_code(postal_code)

    validate_shipping_type(shipping_type)

    if not zone or not zone.is_serviceable:
        raise ValidationError(
            "Shipping zone is unavailable."
        )

    validate_country(zone.country)

    if not zone.matches_postal_code(postal_code):
        raise ValidationError(
            "Postal code is outside the shipping zone."
        )

    supported = {
        "standard": zone.supports_standard,
        "express": zone.supports_express,
        "same_day": zone.supports_same_day,
    }

    if not supported[shipping_type]:
        raise ValidationError(
            "Shipping method is unavailable in this zone."
        )

    if payment_method == "cod" and not zone.supports_cod:
        raise ValidationError(
            "Cash on delivery is unavailable in this zone."
        )

    return zone


def validate_delivery_partner(
    partner,
    shipping_type="standard",
    payment_method="cod",
):
    """Validate delivery partner availability."""

    validate_shipping_type(shipping_type)

    if not partner or not partner.can_accept_shipments:
        raise ValidationError(
            "Delivery partner is unavailable."
        )

    if shipping_type not in partner.supported_shipping_types:
        raise ValidationError(
            "Delivery partner does not support "
            "the requested shipping method."
        )

    if (
        payment_method == "cod"
        and not partner.supports_cod
    ):
        raise ValidationError(
            "Delivery partner does not support COD."
        )

    return partner


def validate_order_for_shipping(order):
    """Validate whether an order can enter shipping."""

    if not order:
        raise ValidationError(
            "Order not found."
        )

    if not order.is_active or order.is_deleted:
        raise ValidationError(
            "Order is unavailable."
        )

    allowed_statuses = (
        Order.OrderStatus.CONFIRMED,
        Order.OrderStatus.PROCESSING,
        Order.OrderStatus.PACKED,
    )

    if order.status not in allowed_statuses:
        raise ValidationError(
            "Order is not ready for shipping."
        )

    validate_currency(order.currency)

    if order.payment_method != Order.PaymentMethod.COD:
        if order.payment_status != Order.PaymentStatus.PAID:
            raise ValidationError(
                "Online payment must be completed "
                "before shipping."
            )

    address = order.shipping_address_snapshot

    if not isinstance(address, dict) or not address:
        raise ValidationError(
            "Order shipping address is missing."
        )

    validate_country(address.get("country"))

    validate_postal_code(address.get("postal_code"))

    return order


def validate_shipment_ownership(user, shipment):
    """Prevent unauthorized shipment access."""

    validate_customer(user)

    if (
        not shipment
        or not shipment.is_active
        or shipment.is_deleted
        or shipment.order.user_id != user.pk
        or not shipment.order.is_active
        or shipment.order.is_deleted
    ):
        raise ValidationError(
            "Shipment not found."
        )

    return shipment


def validate_shipment_status_transition(
    current_status,
    new_status,
):
    """Validate shipment lifecycle transitions."""

    valid_statuses = Shipment.ShipmentStatus.values

    if current_status not in valid_statuses:
        raise ValidationError(
            "Invalid current shipment status."
        )

    if new_status not in valid_statuses:
        raise ValidationError(
            "Invalid new shipment status."
        )

    allowed = VALID_SHIPMENT_TRANSITIONS.get(
        current_status,
        set(),
    )

    if new_status not in allowed:
        raise ValidationError(
            f"Shipment cannot move from "
            f"{current_status} to {new_status}."
        )

    return new_status


def validate_assignment_status_transition(
    current_status,
    new_status,
):
    """Validate delivery assignment transitions."""

    valid_statuses = (
        DeliveryAssignment.AssignmentStatus.values
    )

    if current_status not in valid_statuses:
        raise ValidationError(
            "Invalid current assignment status."
        )

    if new_status not in valid_statuses:
        raise ValidationError(
            "Invalid new assignment status."
        )

    allowed = VALID_ASSIGNMENT_TRANSITIONS.get(
        current_status,
        set(),
    )

    if new_status not in allowed:
        raise ValidationError(
            f"Assignment cannot move from "
            f"{current_status} to {new_status}."
        )

    return new_status


def validate_delivery_attempts(attempts):
    """Validate the number of delivery attempts."""

    if isinstance(attempts, bool):
        raise ValidationError(
            "Invalid delivery attempt count."
        )

    if not isinstance(attempts, int):
        raise ValidationError(
            "Delivery attempts must be an integer."
        )

    if attempts < 0:
        raise ValidationError(
            "Delivery attempts cannot be negative."
        )

    if attempts > MAX_DELIVERY_ATTEMPTS:
        raise ValidationError(
            "Maximum delivery attempts exceeded."
        )

    return attempts


def validate_reason(reason):
    """Validate failure or cancellation reasons."""

    if not isinstance(reason, str):
        raise ValidationError(
            "Reason must be text."
        )

    reason = reason.strip()

    if not reason:
        raise ValidationError(
            "A reason is required."
        )

    if len(reason) > 1000:
        raise ValidationError(
            "Reason cannot exceed 1000 characters."
        )

    return reason
