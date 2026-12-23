"""
Shipping pricing and serviceability for BharatOne.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError

from .models import ShippingZone

from .validators import (
    validate_postal_code,
    validate_shipping_type,
    validate_shipping_amount,
    validate_shipping_zone,
)


class ShippingPricingService:
    """Calculate shipping charges and delivery eligibility."""

    @staticmethod
    def get_shipping_zone(postal_code):
        """Find the most specific configured shipping zone."""

        postal_code = validate_postal_code(postal_code)

        prefixes = [
            postal_code[:length]
            for length in range(6, 0, -1)
        ]

        zones = ShippingZone.objects.filter(
            country="IN",
            postal_code_prefix__in=prefixes,
        )

        zone_map = {
            zone.postal_code_prefix: zone
            for zone in zones
        }

        for prefix in prefixes:
            zone = zone_map.get(prefix)

            if zone:
                if not zone.is_serviceable:
                    raise ValidationError(
                        "Shipping is unavailable in this zone."
                    )

                return zone

        raise ValidationError(
            "Shipping is unavailable for this PIN code."
        )

    @staticmethod
    def calculate_shipping_charge(
        postal_code,
        subtotal,
        shipping_type="standard",
        payment_method="cod",
    ):
        """Calculate the shipping charge."""

        subtotal = validate_shipping_amount(subtotal)

        shipping_type = validate_shipping_type(
            shipping_type
        )

        zone = ShippingPricingService.get_shipping_zone(
            postal_code
        )

        validate_shipping_zone(
            zone=zone,
            postal_code=postal_code,
            shipping_type=shipping_type,
            payment_method=payment_method,
        )

        charges = {
            "standard": zone.standard_shipping_charge,
            "express": zone.express_shipping_charge,
            "same_day": zone.same_day_shipping_charge,
        }

        shipping_charge = charges[shipping_type]

        if (
            shipping_type == "standard"
            and subtotal >= zone.free_shipping_threshold
        ):
            shipping_charge = Decimal("0.00")

        return validate_shipping_amount(
            shipping_charge
        )

    @staticmethod
    def get_available_shipping_methods(
        postal_code,
        payment_method="cod",
    ):
        """Return delivery methods available in a zone."""

        zone = ShippingPricingService.get_shipping_zone(
            postal_code
        )

        if payment_method == "cod" and not zone.supports_cod:
            return []

        methods = []

        if zone.supports_standard:
            methods.append("standard")

        if zone.supports_express:
            methods.append("express")

        if zone.supports_same_day:
            methods.append("same_day")

        return methods

    @staticmethod
    def get_shipping_quote(
        postal_code,
        subtotal,
        shipping_type="standard",
        payment_method="cod",
    ):
        """Generate an estimated shipping quote."""

        postal_code = validate_postal_code(postal_code)

        subtotal = validate_shipping_amount(subtotal)

        zone = ShippingPricingService.get_shipping_zone(
            postal_code
        )

        shipping_charge = (
            ShippingPricingService.calculate_shipping_charge(
                postal_code=postal_code,
                subtotal=subtotal,
                shipping_type=shipping_type,
                payment_method=payment_method,
            )
        )

        remaining_for_free_shipping = max(
            Decimal("0.00"),
            zone.free_shipping_threshold - subtotal,
        )

        return {
            "zone_id": str(zone.id),
            "zone_name": zone.name,
            "postal_code": postal_code,
            "city": zone.city,
            "state": zone.state,
            "country": zone.country,
            "currency": "INR",
            "shipping_type": shipping_type,
            "subtotal": subtotal,
            "shipping_charge": shipping_charge,
            "total_before_tax": subtotal + shipping_charge,
            "is_free_shipping": (
                shipping_charge == Decimal("0.00")
            ),
            "free_standard_shipping_threshold": (
                zone.free_shipping_threshold
            ),
            "remaining_for_free_standard_shipping": (
                remaining_for_free_shipping
            ),
            "supports_cod": zone.supports_cod,
        }

    @staticmethod
    def get_all_shipping_quotes(
        postal_code,
        subtotal,
        payment_method="cod",
    ):
        """Generate quotes for all available methods."""

        subtotal = validate_shipping_amount(subtotal)

        methods = (
            ShippingPricingService.get_available_shipping_methods(
                postal_code=postal_code,
                payment_method=payment_method,
            )
        )

        return [
            ShippingPricingService.get_shipping_quote(
                postal_code=postal_code,
                subtotal=subtotal,
                shipping_type=method,
                payment_method=payment_method,
            )
            for method in methods
        ]

    @staticmethod
    def check_serviceability(postal_code):
        """Check whether a PIN code supports delivery."""

        postal_code = validate_postal_code(postal_code)

        try:
            zone = ShippingPricingService.get_shipping_zone(
                postal_code
            )

        except ValidationError:
            return {
                "postal_code": postal_code,
                "is_serviceable": False,
                "message": "Delivery is unavailable.",
            }

        return {
            "postal_code": postal_code,
            "is_serviceable": any([
                zone.supports_standard,
                zone.supports_express,
                zone.supports_same_day,
            ]),
            "zone_name": zone.name,
            "city": zone.city,
            "state": zone.state,
            "supports_standard": zone.supports_standard,
            "supports_express": zone.supports_express,
            "supports_same_day": zone.supports_same_day,
            "supports_cod": zone.supports_cod,
        }
