
"""
Automated tests for checkout shipping integration.
"""

from decimal import Decimal
from types import SimpleNamespace

from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.shipping.models import ShippingZone
from apps.orders.checkout import CheckoutService

from apps.integrations.shipping import (
    ShippingIntegrationService,
)


class ShippingIntegrationTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.hyderabad = ShippingZone.objects.create(
            name="Hyderabad Integration Zone",
            code="integration-hyderabad",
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

        cls.mumbai = ShippingZone.objects.create(
            name="Mumbai Integration Zone",
            code="integration-mumbai",
            country="IN",
            state="Maharashtra",
            city="Mumbai",
            postal_code_prefix="400",
            standard_shipping_charge=Decimal("69.00"),
            free_shipping_threshold=Decimal("999.00"),
            supports_standard=True,
            supports_cod=True,
        )

    def calculate_shipping(self, **overrides):

        data = {
            "shipping_address_snapshot": {
                "country": "IN",
                "postal_code": "500001",
            },
            "subtotal": "500.00",
            "payment_method": "cod",
            "shipping_type": "standard",
        }

        data.update(overrides)

        return (
            ShippingIntegrationService
            .calculate_checkout_shipping(**data)
        )

    def calculate_totals(self, **overrides):

        data = {
            "shipping_address_snapshot": {
                "country": "IN",
                "postal_code": "500001",
            },
            "subtotal": "500.00",
            "tax_amount": "0.00",
            "payment_method": "cod",
            "currency": "INR",
        }

        data.update(overrides)

        return (
            ShippingIntegrationService
            .calculate_checkout_totals(**data)
        )

    def test_hyderabad_shipping_charge(self):

        self.assertEqual(
            self.calculate_shipping(),
            Decimal("49.00"),
        )

    def test_mumbai_shipping_charge(self):

        charge = self.calculate_shipping(
            shipping_address_snapshot={
                "country": "IN",
                "postal_code": "400001",
            },
        )

        self.assertEqual(
            charge,
            Decimal("69.00"),
        )

    def test_below_free_shipping_threshold(self):

        charge = self.calculate_shipping(
            subtotal="998.99",
        )

        self.assertEqual(
            charge,
            Decimal("49.00"),
        )

    def test_exact_free_shipping_threshold(self):

        charge = self.calculate_shipping(
            subtotal="999.00",
        )

        self.assertEqual(
            charge,
            Decimal("0.00"),
        )

    def test_above_free_shipping_threshold(self):

        charge = self.calculate_shipping(
            subtotal="1500.00",
        )

        self.assertEqual(
            charge,
            Decimal("0.00"),
        )

    def test_missing_postal_code(self):

        with self.assertRaises(ValidationError):
            self.calculate_shipping(
                shipping_address_snapshot={
                    "country": "IN",
                },
            )

    def test_invalid_postal_code(self):

        with self.assertRaises(ValidationError):
            self.calculate_shipping(
                shipping_address_snapshot={
                    "country": "IN",
                    "postal_code": "123",
                },
            )

    def test_unsupported_postal_code(self):

        with self.assertRaises(ValidationError):
            self.calculate_shipping(
                shipping_address_snapshot={
                    "country": "IN",
                    "postal_code": "999999",
                },
            )

    def test_unsupported_country(self):

        with self.assertRaises(ValidationError):
            self.calculate_shipping(
                shipping_address_snapshot={
                    "country": "US",
                    "postal_code": "500001",
                },
            )

    def test_missing_country(self):

        with self.assertRaises(ValidationError):
            self.calculate_shipping(
                shipping_address_snapshot={
                    "postal_code": "500001",
                },
            )

    def test_invalid_address_type(self):

        with self.assertRaises(ValidationError):
            self.calculate_shipping(
                shipping_address_snapshot=None,
            )

    def test_express_checkout_rejected(self):

        with self.assertRaises(ValidationError):
            self.calculate_shipping(
                shipping_type="express",
            )

    def test_same_day_checkout_rejected(self):

        with self.assertRaises(ValidationError):
            self.calculate_shipping(
                shipping_type="same_day",
            )

    def test_negative_subtotal_rejected(self):

        with self.assertRaises(ValidationError):
            self.calculate_shipping(
                subtotal="-500.00",
            )

    def test_float_subtotal_rejected(self):

        with self.assertRaises(ValidationError):
            self.calculate_shipping(
                subtotal=500.25,
            )

    def test_invalid_subtotal_precision(self):

        with self.assertRaises(ValidationError):
            self.calculate_shipping(
                subtotal="500.001",
            )

    def test_non_finite_subtotal_rejected(self):

        with self.assertRaises(ValidationError):
            self.calculate_shipping(
                subtotal="NaN",
            )

    def test_inactive_shipping_zone(self):

        self.hyderabad.is_active = False

        self.hyderabad.save(
            update_fields=["is_active"]
        )

        with self.assertRaises(ValidationError):
            self.calculate_shipping()

    def test_deleted_shipping_zone(self):

        self.hyderabad.is_deleted = True

        self.hyderabad.save(
            update_fields=["is_deleted"]
        )

        with self.assertRaises(ValidationError):
            self.calculate_shipping()

    def test_standard_shipping_not_supported(self):

        self.hyderabad.supports_standard = False

        self.hyderabad.save(
            update_fields=["supports_standard"]
        )

        with self.assertRaises(ValidationError):
            self.calculate_shipping()

    def test_cod_not_supported(self):

        self.hyderabad.supports_cod = False

        self.hyderabad.save(
            update_fields=["supports_cod"]
        )

        with self.assertRaises(ValidationError):
            self.calculate_shipping()

    def test_checkout_total_with_shipping(self):

        result = self.calculate_totals()

        self.assertEqual(
            result["subtotal"],
            Decimal("500.00"),
        )

        self.assertEqual(
            result["shipping_charge"],
            Decimal("49.00"),
        )

        self.assertEqual(
            result["total_amount"],
            Decimal("549.00"),
        )

        self.assertFalse(
            result["is_free_shipping"]
        )

    def test_checkout_total_with_free_shipping(self):

        result = self.calculate_totals(
            subtotal="1500.00",
        )

        self.assertEqual(
            result["shipping_charge"],
            Decimal("0.00"),
        )

        self.assertEqual(
            result["total_amount"],
            Decimal("1500.00"),
        )

        self.assertTrue(
            result["is_free_shipping"]
        )

    def test_checkout_total_with_tax(self):

        result = self.calculate_totals(
            subtotal="500.00",
            tax_amount="90.00",
        )

        self.assertEqual(
            result["total_amount"],
            Decimal("639.00"),
        )

    def test_invalid_tax_amount(self):

        with self.assertRaises(ValidationError):
            self.calculate_totals(
                tax_amount="-10.00",
            )

    def test_unsupported_currency(self):

        with self.assertRaises(ValidationError):
            self.calculate_totals(
                currency="USD",
            )

    def test_currency_returned(self):

        result = self.calculate_totals()

        self.assertEqual(
            result["currency"],
            "INR",
        )

    def test_checkout_service_integration(self):

        charge = CheckoutService.calculate_shipping_charge(
            subtotal=Decimal("500.00"),
            shipping_address_snapshot={
                "country": "IN",
                "postal_code": "500001",
            },
            payment_method="cod",
        )

        self.assertEqual(
            charge,
            Decimal("49.00"),
        )

    def test_discounted_subtotal_shipping(self):

        item = SimpleNamespace(
            quantity=1,
            product=SimpleNamespace(
                price=Decimal("1200.00"),
                selling_price=Decimal("900.00"),
            ),
        )

        result = CheckoutService.calculate_order_amounts(
            items=[item],
            shipping_address_snapshot={
                "country": "IN",
                "postal_code": "500001",
            },
            payment_method="cod",
        )

        self.assertEqual(
            result["subtotal"],
            Decimal("1200.00"),
        )

        self.assertEqual(
            result["discount_amount"],
            Decimal("300.00"),
        )

        self.assertEqual(
            result["shipping_charge"],
            Decimal("49.00"),
        )

        self.assertEqual(
            result["total_amount"],
            Decimal("949.00"),
        )

    def test_multiple_item_checkout_amounts(self):

        item = SimpleNamespace(
            quantity=2,
            product=SimpleNamespace(
                price=Decimal("600.00"),
                selling_price=Decimal("500.00"),
            ),
        )

        result = CheckoutService.calculate_order_amounts(
            items=[item],
            shipping_address_snapshot={
                "country": "IN",
                "postal_code": "500001",
            },
            payment_method="cod",
        )

        self.assertEqual(
            result["subtotal"],
            Decimal("1200.00"),
        )

        self.assertEqual(
            result["discount_amount"],
            Decimal("200.00"),
        )

        self.assertEqual(
            result["shipping_charge"],
            Decimal("0.00"),
        )

        self.assertEqual(
            result["total_amount"],
            Decimal("1000.00"),
        )
