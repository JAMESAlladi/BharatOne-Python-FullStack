"""
Reusable shipping zone fixtures for order tests.
"""

from decimal import Decimal

from apps.shipping.models import ShippingZone


def create_test_shipping_zones():
    """
    Create deterministic shipping zones in the test database.
    """

    zones = [
        {
            "name": "Hyderabad Test Zone",
            "code": "test-hyderabad",
            "state": "Telangana",
            "city": "Hyderabad",
            "postal_code_prefix": "500",
            "standard_shipping_charge": Decimal("49.00"),
        },
        {
            "name": "Mumbai Test Zone",
            "code": "test-mumbai",
            "state": "Maharashtra",
            "city": "Mumbai",
            "postal_code_prefix": "400",
            "standard_shipping_charge": Decimal("69.00"),
        },
        {
            "name": "Bengaluru Test Zone",
            "code": "test-bengaluru",
            "state": "Karnataka",
            "city": "Bengaluru",
            "postal_code_prefix": "560",
            "standard_shipping_charge": Decimal("59.00"),
        },
    ]

    created_zones = []

    for zone in zones:
        prefix = zone["postal_code_prefix"]

        defaults = {
            **zone,
            "country": "IN",
            "express_shipping_charge": Decimal("99.00"),
            "same_day_shipping_charge": Decimal("149.00"),
            "free_shipping_threshold": Decimal("999.00"),
            "minimum_delivery_days": 2,
            "maximum_delivery_days": 5,
            "supports_standard": True,
            "supports_express": True,
            "supports_same_day": True,
            "supports_cod": True,
            "is_active": True,
            "is_deleted": False,
        }

        shipping_zone, _ = (
            ShippingZone.objects.get_or_create(
                postal_code_prefix=prefix,
                defaults=defaults,
            )
        )

        created_zones.append(shipping_zone)

    return created_zones
