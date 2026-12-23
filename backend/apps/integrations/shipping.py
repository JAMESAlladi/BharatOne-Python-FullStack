
from django.core.exceptions import ValidationError

from apps.shipping.pricing import ShippingPricingService

from .validators import (
    validate_amount,
    validate_currency,
)


class ShippingIntegrationService:
    """
    Connects checkout operations with shipping pricing.
    """

    @staticmethod
    def calculate_checkout_shipping(
        shipping_address_snapshot,
        subtotal,
        payment_method="cod",
        shipping_type="standard",
    ):
        if not isinstance(shipping_address_snapshot, dict):
            raise ValidationError(
                "Invalid shipping address."
            )

        country = shipping_address_snapshot.get("country")

        if country != "IN":
            raise ValidationError(
                "Shipping is currently available only in India."
            )

        postal_code = shipping_address_snapshot.get(
            "postal_code"
        )

        if not postal_code:
            raise ValidationError(
                "Shipping postal code is required."
            )

        if shipping_type != "standard":
            raise ValidationError(
                "Checkout currently supports standard shipping only."
            )

        subtotal = validate_amount(subtotal)

        shipping_charge = (
            ShippingPricingService.calculate_shipping_charge(
                postal_code=postal_code,
                subtotal=subtotal,
                shipping_type=shipping_type,
                payment_method=payment_method,
            )
        )

        return validate_amount(shipping_charge)

    @classmethod
    def calculate_checkout_totals(
        cls,
        shipping_address_snapshot,
        subtotal,
        tax_amount="0.00",
        payment_method="cod",
        currency="INR",
    ):
        validate_currency(currency)

        subtotal = validate_amount(subtotal)

        tax_amount = validate_amount(tax_amount)

        shipping_charge = cls.calculate_checkout_shipping(
            shipping_address_snapshot=shipping_address_snapshot,
            subtotal=subtotal,
            payment_method=payment_method,
        )

        total_amount = validate_amount(
            subtotal + shipping_charge + tax_amount
        )

        return {
            "currency": currency,
            "subtotal": subtotal,
            "shipping_charge": shipping_charge,
            "tax_amount": tax_amount,
            "total_amount": total_amount,
            "is_free_shipping": shipping_charge == 0,
        }
