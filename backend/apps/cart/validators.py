"""
BharatOne Shopping Cart Validators.

Provides reusable validation functions for product
availability, quantity, inventory, pricing and currency.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError


MIN_CART_QUANTITY = 1

MAX_CART_QUANTITY = 100

SUPPORTED_CURRENCIES = ("INR",)


def validate_quantity(quantity):
    """
    Validates the requested product quantity.
    """

    if isinstance(quantity, bool) or not isinstance(
        quantity, int
    ):
        raise ValidationError(
            "Quantity must be an integer."
        )

    if quantity < MIN_CART_QUANTITY:
        raise ValidationError(
            "Quantity must be at least 1."
        )

    if quantity > MAX_CART_QUANTITY:
        raise ValidationError(
            f"Maximum allowed quantity is "
            f"{MAX_CART_QUANTITY}."
        )

    return quantity


def validate_product_availability(product):
    """
    Validates whether a product is visible
    and eligible for purchase.
    """

    if not product.is_active or product.is_deleted:
        raise ValidationError(
            "This product is no longer available."
        )

    if product.status != "published":
        raise ValidationError(
            "This product is not published."
        )

    if (
        not product.category.is_active
        or product.category.is_deleted
    ):
        raise ValidationError(
            "The product category is unavailable."
        )

    if (
        not product.seller.is_active
        or product.seller.role != "seller"
    ):
        raise ValidationError(
            "The product seller is unavailable."
        )

    if product.brand is not None:
        if (
            not product.brand.is_active
            or product.brand.is_deleted
        ):
            raise ValidationError(
                "The product brand is unavailable."
            )

    return product


def get_available_stock(product):
    """
    Calculates the currently available inventory.
    """

    inventory = getattr(
        product,
        "inventory",
        None,
    )

    if inventory is None:
        return 0

    if not inventory.is_active or inventory.is_deleted:
        return 0

    return max(
        inventory.quantity
        - inventory.reserved_quantity,
        0,
    )


def validate_stock(product, quantity):
    """
    Validates requested quantity against
    available inventory.
    """

    validate_quantity(quantity)

    available_stock = get_available_stock(product)

    if available_stock == 0:
        raise ValidationError(
            "This product is out of stock."
        )

    if quantity > available_stock:
        raise ValidationError(
            "The requested quantity exceeds "
            "available stock."
        )

    return True


def validate_currency(product, cart_currency):
    """
    Ensures the product and cart use
    the same supported currency.
    """

    if cart_currency not in SUPPORTED_CURRENCIES:
        raise ValidationError(
            "Unsupported shopping cart currency."
        )

    if product.currency != cart_currency:
        raise ValidationError(
            "Product currency does not match "
            "the shopping cart currency."
        )

    return True


def validate_product_price(product):
    """
    Validates original and discounted product prices.
    """

    if product.price <= Decimal("0.00"):
        raise ValidationError(
            "Product price must be greater than zero."
        )

    if product.discount_price is not None:

        if product.discount_price <= Decimal("0.00"):
            raise ValidationError(
                "Discount price must be greater than zero."
            )

        if product.discount_price > product.price:
            raise ValidationError(
                "Discount price cannot exceed "
                "the original price."
            )

    return True


def validate_cart_item(
    product,
    quantity,
    cart_currency="INR",
):
    """
    Performs all validations required before
    adding or updating a shopping cart item.
    """

    validate_quantity(quantity)

    validate_product_availability(product)

    validate_product_price(product)

    validate_currency(
        product,
        cart_currency,
    )

    validate_stock(
        product,
        quantity,
    )

    return True
