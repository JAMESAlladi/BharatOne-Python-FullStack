"""
Business validators for BharatOne Order Management
and Checkout System.
"""

from decimal import Decimal
from uuid import UUID

from django.conf import settings
from django.core.exceptions import ValidationError

from apps.cart.validators import validate_cart_item

from .models import Order


MIN_ORDER_QUANTITY = 1
MAX_ORDER_QUANTITY = 100
MAX_CUSTOMER_NOTES_LENGTH = 1000
MAX_CANCELLATION_REASON_LENGTH = 1000

SUPPORTED_CURRENCIES = ("INR",)

SUPPORTED_PAYMENT_METHODS = (
    Order.PaymentMethod.COD,
)


VALID_STATUS_TRANSITIONS = {
    Order.OrderStatus.PENDING: (
        Order.OrderStatus.CONFIRMED,
        Order.OrderStatus.CANCELLED,
    ),
    Order.OrderStatus.CONFIRMED: (
        Order.OrderStatus.PROCESSING,
        Order.OrderStatus.CANCELLED,
    ),
    Order.OrderStatus.PROCESSING: (
        Order.OrderStatus.PACKED,
        Order.OrderStatus.CANCELLED,
    ),
    Order.OrderStatus.PACKED: (
        Order.OrderStatus.SHIPPED,
    ),
    Order.OrderStatus.SHIPPED: (
        Order.OrderStatus.OUT_FOR_DELIVERY,
    ),
    Order.OrderStatus.OUT_FOR_DELIVERY: (
        Order.OrderStatus.DELIVERED,
    ),
    Order.OrderStatus.DELIVERED: (
        Order.OrderStatus.RETURNED,
    ),
    Order.OrderStatus.CANCELLED: (),
    Order.OrderStatus.RETURNED: (),
}


def validate_customer(user):
    """
    Allow checkout only for active customers.
    """

    if not user or not user.is_authenticated:
        raise ValidationError(
            "Authentication is required."
        )

    if not user.is_active:
        raise ValidationError(
            "This customer account is inactive."
        )

    if user.role != "customer":
        raise ValidationError(
            "Only customers can place orders."
        )

    return True


def validate_shipping_address(user, address):
    """
    Validate shipping address ownership and availability.
    """

    if address is None:
        raise ValidationError(
            "A shipping address is required."
        )

    if address.user_id != user.id:
        raise ValidationError(
            "Shipping address not found."
        )

    if not address.is_active or address.is_deleted:
        raise ValidationError(
            "Shipping address not found."
        )

    if address.country != "IN":
        raise ValidationError(
            "Delivery is currently available only in India."
        )

    address.full_clean(
        validate_unique=False,
        validate_constraints=False,
    )

    return True


def validate_payment_method(payment_method):
    """
    Validate currently supported payment methods.
    """

    if (
        payment_method == Order.PaymentMethod.CARD
        and settings.DEBUG
        and settings.RAZORPAY_ENABLED
        and settings.RAZORPAY_TEST_MODE
        and settings.RAZORPAY_SANDBOX_CHECKOUT_ENABLED
        and settings.RAZORPAY_KEY_ID.startswith("rzp_test_")
        and settings.RAZORPAY_KEY_SECRET
        and settings.RAZORPAY_WEBHOOK_SECRET
        and settings.PAYMENT_SECURITY.get(
            "ALLOW_LIVE_PAYMENTS", True
        ) is False
    ):
        return True

    if payment_method not in SUPPORTED_PAYMENT_METHODS:
        raise ValidationError(
            "This payment method is not currently supported."
        )

    return True


def validate_currency(currency):
    """
    Validate order currency.
    """

    if currency not in SUPPORTED_CURRENCIES:
        raise ValidationError(
            "Unsupported order currency."
        )

    return True


def validate_idempotency_key(idempotency_key):
    """
    Validate the client-provided checkout identifier.
    """

    try:
        key = UUID(str(idempotency_key))

    except (ValueError, TypeError, AttributeError):
        raise ValidationError(
            "A valid checkout idempotency key is required."
        )

    if key.int == 0:
        raise ValidationError(
            "The checkout idempotency key cannot be empty."
        )

    return key


def validate_customer_notes(notes):
    """
    Validate optional customer checkout notes.
    """

    if not isinstance(notes, str):
        raise ValidationError(
            "Customer notes must be text."
        )

    if len(notes) > MAX_CUSTOMER_NOTES_LENGTH:
        raise ValidationError(
            "Customer notes cannot exceed 1000 characters."
        )

    return True


def validate_cart_for_checkout(user, cart):
    """
    Validate the shopping cart before checkout.
    """

    validate_customer(user)

    if cart is None or cart.user_id != user.id:
        raise ValidationError(
            "Shopping cart not found."
        )

    if not cart.is_active or cart.is_deleted:
        raise ValidationError(
            "Shopping cart is unavailable."
        )

    validate_currency(cart.currency)

    items = list(
        cart.items.filter(
            is_active=True,
            is_deleted=False,
        ).select_related(
            "product",
            "product__category",
            "product__brand",
            "product__seller",
            "product__inventory",
        )
    )

    if not items:
        raise ValidationError(
            "Cannot checkout an empty shopping cart."
        )

    for item in items:
        validate_cart_item(
            product=item.product,
            quantity=item.quantity,
            cart_currency=cart.currency,
        )

    return items


def validate_order_amounts(
    subtotal,
    discount_amount,
    tax_amount,
    shipping_charge,
    total_amount,
):
    """
    Validate order pricing consistency.
    """

    amounts = (
        subtotal,
        discount_amount,
        tax_amount,
        shipping_charge,
        total_amount,
    )

    for amount in amounts:
        if not isinstance(amount, Decimal):
            raise ValidationError(
                "Order amounts must use Decimal values."
            )

        if not amount.is_finite():
            raise ValidationError(
                "Order amounts must be finite."
            )

        if amount < Decimal("0.00"):
            raise ValidationError(
                "Order amounts cannot be negative."
            )

    if discount_amount > subtotal:
        raise ValidationError(
            "Discount cannot exceed the subtotal."
        )

    expected_total = (
        subtotal
        - discount_amount
        + tax_amount
        + shipping_charge
    )

    if total_amount != expected_total:
        raise ValidationError(
            "Order total calculation is invalid."
        )

    if total_amount <= Decimal("0.00"):
        raise ValidationError(
            "Order total must be greater than zero."
        )

    return True


def validate_status_transition(
    current_status,
    new_status,
):
    """
    Prevent invalid order status changes.
    """

    allowed_statuses = VALID_STATUS_TRANSITIONS.get(
        current_status,
        (),
    )

    if new_status not in allowed_statuses:
        raise ValidationError(
            f"Invalid order status transition: "
            f"{current_status} -> {new_status}."
        )

    return True


def validate_order_ownership(user, order):
    """
    Prevent access to another customer's order.
    """

    validate_customer(user)

    if order is None or order.user_id != user.id:
        raise ValidationError(
            "Order not found."
        )

    if not order.is_active or order.is_deleted:
        raise ValidationError(
            "Order not found."
        )

    return True


def validate_order_cancellation(order, reason):
    """
    Validate customer order cancellation.
    """

    if not order.can_cancel:
        raise ValidationError(
            "This order cannot be cancelled."
        )

    if not isinstance(reason, str):
        raise ValidationError(
            "Cancellation reason must be text."
        )

    if not reason.strip():
        raise ValidationError(
            "Cancellation reason is required."
        )

    if len(reason) > MAX_CANCELLATION_REASON_LENGTH:
        raise ValidationError(
            "Cancellation reason cannot exceed "
            "1000 characters."
        )

    return True


def validate_checkout(
    user,
    cart,
    shipping_address,
    payment_method,
    idempotency_key,
    customer_notes="",
):
    """
    Execute preliminary checkout validation.
    """

    validate_customer(user)

    validate_shipping_address(
        user,
        shipping_address,
    )

    validate_payment_method(payment_method)

    validate_customer_notes(customer_notes)

    checkout_key = validate_idempotency_key(
        idempotency_key
    )

    items = validate_cart_for_checkout(
        user,
        cart,
    )

    return {
        "items": items,
        "idempotency_key": checkout_key,
        "currency": cart.currency,
        "payment_method": payment_method,
    }
