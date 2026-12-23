"""
Automated shipping pricing and serviceability tests.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.shipping.models import ShippingZone
from apps.shipping.pricing import ShippingPricingService


class ShippingPricingTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.zone = ShippingZone.objects.create(
            name="Hyderabad Test Zone",
            code="hyderabad-test",
            country="IN",
            state="Telangana",
            city="Hyderabad",
            postal_code_prefix="500",
            standard_shipping_charge=Decimal("49.00"),
            express_shipping_charge=Decimal("99.00"),
            same_day_shipping_charge=Decimal("149.00"),
            free_shipping_threshold=Decimal("999.00"),
            minimum_delivery_days=2,
            maximum_delivery_days=5,
            supports_standard=True,
            supports_express=True,
            supports_same_day=True,
            supports_cod=True,
        )

    # ==============================================
    # Shipping zone lookup
    # ==============================================

    def test_get_shipping_zone(self):

        zone = ShippingPricingService.get_shipping_zone(
            "500001"
        )

        self.assertEqual(zone.pk, self.zone.pk)

    def test_unknown_shipping_zone(self):

        with self.assertRaises(ValidationError):

            ShippingPricingService.get_shipping_zone(
                "110001"
            )

    def test_invalid_postal_code(self):

        with self.assertRaises(ValidationError):

            ShippingPricingService.get_shipping_zone(
                "INVALID"
            )

    def test_inactive_shipping_zone(self):

        self.zone.is_active = False
        self.zone.save()

        with self.assertRaises(ValidationError):

            ShippingPricingService.get_shipping_zone(
                "500001"
            )

    def test_deleted_shipping_zone(self):

        self.zone.is_deleted = True
        self.zone.save()

        with self.assertRaises(ValidationError):

            ShippingPricingService.get_shipping_zone(
                "500001"
            )

    def test_longest_postal_code_prefix(self):

        specific_zone = ShippingZone.objects.create(
            name="Hyderabad Specific Zone",
            code="hyderabad-specific",
            country="IN",
            state="Telangana",
            city="Hyderabad",
            postal_code_prefix="500001",
            standard_shipping_charge=Decimal("25.00"),
        )

        result = ShippingPricingService.get_shipping_zone(
            "500001"
        )

        self.assertEqual(
            result.pk,
            specific_zone.pk,
        )

    def test_inactive_specific_zone_blocks_fallback(self):

        ShippingZone.objects.create(
            name="Unavailable Specific Zone",
            code="unavailable-specific",
            country="IN",
            state="Telangana",
            postal_code_prefix="500001",
            is_active=False,
        )

        with self.assertRaises(ValidationError):

            ShippingPricingService.get_shipping_zone(
                "500001"
            )

    # ==============================================
    # Standard shipping charges
    # ==============================================

    def test_standard_shipping_charge(self):

        charge = (
            ShippingPricingService.calculate_shipping_charge(
                postal_code="500001",
                subtotal=Decimal("500.00"),
                shipping_type="standard",
            )
        )

        self.assertEqual(charge, Decimal("49.00"))

    def test_free_standard_shipping(self):

        charge = (
            ShippingPricingService.calculate_shipping_charge(
                postal_code="500001",
                subtotal=Decimal("1500.00"),
                shipping_type="standard",
            )
        )

        self.assertEqual(charge, Decimal("0.00"))

    def test_exact_free_shipping_threshold(self):

        charge = (
            ShippingPricingService.calculate_shipping_charge(
                postal_code="500001",
                subtotal=Decimal("999.00"),
                shipping_type="standard",
            )
        )

        self.assertEqual(charge, Decimal("0.00"))

    def test_below_free_shipping_threshold(self):

        charge = (
            ShippingPricingService.calculate_shipping_charge(
                postal_code="500001",
                subtotal=Decimal("998.99"),
                shipping_type="standard",
            )
        )

        self.assertEqual(charge, Decimal("49.00"))

    # ==============================================
    # Express and same-day shipping
    # ==============================================

    def test_express_shipping_charge(self):

        charge = (
            ShippingPricingService.calculate_shipping_charge(
                postal_code="500001",
                subtotal=Decimal("500.00"),
                shipping_type="express",
            )
        )

        self.assertEqual(charge, Decimal("99.00"))

    def test_same_day_shipping_charge(self):

        charge = (
            ShippingPricingService.calculate_shipping_charge(
                postal_code="500001",
                subtotal=Decimal("500.00"),
                shipping_type="same_day",
            )
        )

        self.assertEqual(charge, Decimal("149.00"))

    def test_express_shipping_not_free(self):

        charge = (
            ShippingPricingService.calculate_shipping_charge(
                postal_code="500001",
                subtotal=Decimal("5000.00"),
                shipping_type="express",
            )
        )

        self.assertEqual(charge, Decimal("99.00"))

    def test_same_day_shipping_not_free(self):

        charge = (
            ShippingPricingService.calculate_shipping_charge(
                postal_code="500001",
                subtotal=Decimal("5000.00"),
                shipping_type="same_day",
            )
        )

        self.assertEqual(charge, Decimal("149.00"))

    def test_unsupported_express_shipping(self):

        self.zone.supports_express = False
        self.zone.save()

        with self.assertRaises(ValidationError):

            ShippingPricingService.calculate_shipping_charge(
                postal_code="500001",
                subtotal=Decimal("500.00"),
                shipping_type="express",
            )

    def test_unsupported_same_day_shipping(self):

        self.zone.supports_same_day = False
        self.zone.save()

        with self.assertRaises(ValidationError):

            ShippingPricingService.calculate_shipping_charge(
                postal_code="500001",
                subtotal=Decimal("500.00"),
                shipping_type="same_day",
            )

    # ==============================================
    # Invalid pricing requests
    # ==============================================

    def test_negative_subtotal(self):

        with self.assertRaises(ValidationError):

            ShippingPricingService.calculate_shipping_charge(
                postal_code="500001",
                subtotal=Decimal("-100.00"),
            )

    def test_invalid_shipping_type(self):

        with self.assertRaises(ValidationError):

            ShippingPricingService.calculate_shipping_charge(
                postal_code="500001",
                subtotal=Decimal("500.00"),
                shipping_type="international",
            )

    def test_unsupported_cash_on_delivery(self):

        self.zone.supports_cod = False
        self.zone.save()

        with self.assertRaises(ValidationError):

            ShippingPricingService.calculate_shipping_charge(
                postal_code="500001",
                subtotal=Decimal("500.00"),
                payment_method="cod",
            )

    # ==============================================
    # Shipping quote tests
    # ==============================================

    def test_shipping_quote(self):

        quote = ShippingPricingService.get_shipping_quote(
            postal_code="500001",
            subtotal=Decimal("500.00"),
            shipping_type="standard",
        )

        self.assertEqual(
            quote["shipping_charge"],
            Decimal("49.00"),
        )

        self.assertEqual(
            quote["total_before_tax"],
            Decimal("549.00"),
        )

        self.assertEqual(quote["currency"], "INR")

    def test_free_shipping_quote(self):

        quote = ShippingPricingService.get_shipping_quote(
            postal_code="500001",
            subtotal=Decimal("1500.00"),
            shipping_type="standard",
        )

        self.assertTrue(quote["is_free_shipping"])

        self.assertEqual(
            quote["shipping_charge"],
            Decimal("0.00"),
        )

    def test_remaining_for_free_shipping(self):

        quote = ShippingPricingService.get_shipping_quote(
            postal_code="500001",
            subtotal=Decimal("500.00"),
            shipping_type="standard",
        )

        self.assertEqual(
            quote["remaining_for_free_standard_shipping"],
            Decimal("499.00"),
        )

    def test_quote_zone_information(self):

        quote = ShippingPricingService.get_shipping_quote(
            postal_code="500001",
            subtotal=Decimal("500.00"),
        )

        self.assertEqual(
            quote["zone_name"],
            self.zone.name,
        )

        self.assertEqual(
            quote["postal_code"],
            "500001",
        )

    # ==============================================
    # Serviceability tests
    # ==============================================

    def test_serviceable_postal_code(self):

        result = ShippingPricingService.check_serviceability(
            "500001"
        )

        self.assertTrue(result["is_serviceable"])

    def test_unserviceable_postal_code(self):

        result = ShippingPricingService.check_serviceability(
            "110001"
        )

        self.assertFalse(result["is_serviceable"])

    def test_zone_without_shipping_methods(self):

        self.zone.supports_standard = False
        self.zone.supports_express = False
        self.zone.supports_same_day = False
        self.zone.save()

        result = ShippingPricingService.check_serviceability(
            "500001"
        )

        self.assertFalse(result["is_serviceable"])
