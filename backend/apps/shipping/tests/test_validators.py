"""
Automated validator tests for BharatOne Shipping.
"""

from decimal import Decimal
from types import SimpleNamespace

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from apps.shipping.models import (
    DeliveryPartner,
    ShippingZone,
)

from apps.shipping.validators import (
    validate_customer,
    validate_administrator,
    validate_postal_code,
    validate_country,
    validate_currency,
    validate_shipping_type,
    validate_shipping_amount,
    validate_delivery_instructions,
    validate_shipping_zone,
    validate_delivery_partner,
    validate_shipment_status_transition,
    validate_assignment_status_transition,
    validate_delivery_attempts,
    validate_reason,
)


# ==================================================
# Postal code validation
# ==================================================


class PostalCodeValidatorTests(SimpleTestCase):

    def test_valid_hyderabad_postal_code(self):

        self.assertEqual(
            validate_postal_code("500001"),
            "500001",
        )

    def test_valid_mumbai_postal_code(self):

        self.assertEqual(
            validate_postal_code("400001"),
            "400001",
        )

    def test_postal_code_with_whitespace(self):

        self.assertEqual(
            validate_postal_code(" 500001 "),
            "500001",
        )

    def test_invalid_postal_codes(self):

        invalid_codes = [
            "",
            "123",
            "1234567",
            "ABCDEF",
            "000001",
            "500-01",
            None,
            500001,
        ]

        for code in invalid_codes:

            with self.subTest(code=code):

                with self.assertRaises(ValidationError):

                    validate_postal_code(code)


# ==================================================
# Country and currency validation
# ==================================================


class CountryCurrencyValidatorTests(SimpleTestCase):

    def test_valid_country(self):

        validate_country("IN")

    def test_invalid_country(self):

        with self.assertRaises(ValidationError):

            validate_country("US")

    def test_valid_currency(self):

        validate_currency("INR")

    def test_invalid_currency(self):

        with self.assertRaises(ValidationError):

            validate_currency("USD")


# ==================================================
# Shipping type validation
# ==================================================


class ShippingTypeValidatorTests(SimpleTestCase):

    def test_standard_shipping(self):

        validate_shipping_type("standard")

    def test_express_shipping(self):

        validate_shipping_type("express")

    def test_same_day_shipping(self):

        validate_shipping_type("same_day")

    def test_invalid_shipping_type(self):

        with self.assertRaises(ValidationError):

            validate_shipping_type("international")

    def test_empty_shipping_type(self):

        with self.assertRaises(ValidationError):

            validate_shipping_type("")


# ==================================================
# Shipping amount validation
# ==================================================


class ShippingAmountValidatorTests(SimpleTestCase):

    def test_valid_decimal_amount(self):

        self.assertEqual(
            validate_shipping_amount(
                Decimal("49.00")
            ),
            Decimal("49.00"),
        )

    def test_valid_integer_amount(self):

        self.assertEqual(
            validate_shipping_amount(100),
            Decimal("100.00"),
        )

    def test_valid_string_amount(self):

        self.assertEqual(
            validate_shipping_amount("99.50"),
            Decimal("99.50"),
        )

    def test_zero_amount(self):

        self.assertEqual(
            validate_shipping_amount(0),
            Decimal("0.00"),
        )

    def test_negative_amount(self):

        with self.assertRaises(ValidationError):

            validate_shipping_amount(
                Decimal("-10.00")
            )

    def test_boolean_amount(self):

        with self.assertRaises(ValidationError):

            validate_shipping_amount(True)

    def test_float_amount(self):

        with self.assertRaises(ValidationError):

            validate_shipping_amount(49.99)

    def test_invalid_string_amount(self):

        with self.assertRaises(ValidationError):

            validate_shipping_amount("invalid")

    def test_excessive_decimal_places(self):

        with self.assertRaises(ValidationError):

            validate_shipping_amount(
                Decimal("49.999")
            )

    def test_non_finite_amounts(self):

        for amount in ["NaN", "Infinity", "-Infinity"]:

            with self.subTest(amount=amount):

                with self.assertRaises(ValidationError):

                    validate_shipping_amount(amount)

    def test_excessive_shipping_amount(self):

        with self.assertRaises(ValidationError):

            validate_shipping_amount(
                Decimal("10000000000.00")
            )


# ==================================================
# Delivery instructions validation
# ==================================================


class DeliveryInstructionsValidatorTests(SimpleTestCase):

    def test_valid_instructions(self):

        self.assertEqual(
            validate_delivery_instructions(
                "Deliver at the main entrance."
            ),
            "Deliver at the main entrance.",
        )

    def test_empty_instructions(self):

        self.assertEqual(
            validate_delivery_instructions(""),
            "",
        )

    def test_whitespace_removed(self):

        self.assertEqual(
            validate_delivery_instructions(
                "  Call before delivery.  "
            ),
            "Call before delivery.",
        )

    def test_maximum_instruction_length(self):

        instructions = "A" * 1000

        self.assertEqual(
            validate_delivery_instructions(instructions),
            instructions,
        )

    def test_excessive_instruction_length(self):

        with self.assertRaises(ValidationError):

            validate_delivery_instructions("A" * 1001)

    def test_invalid_instruction_type(self):

        with self.assertRaises(ValidationError):

            validate_delivery_instructions(123)


# ==================================================
# Customer and administrator validation
# ==================================================


class UserValidatorTests(SimpleTestCase):

    def test_valid_customer(self):

        user = SimpleNamespace(
            is_authenticated=True,
            is_active=True,
            role="customer",
            is_superuser=False,
        )

        validate_customer(user)

    def test_inactive_customer(self):

        user = SimpleNamespace(
            is_authenticated=True,
            is_active=False,
            role="customer",
            is_superuser=False,
        )

        with self.assertRaises(ValidationError):

            validate_customer(user)

    def test_unauthenticated_customer(self):

        user = SimpleNamespace(
            is_authenticated=False,
            is_active=True,
            role="customer",
            is_superuser=False,
        )

        with self.assertRaises(ValidationError):

            validate_customer(user)

    def test_seller_not_customer(self):

        user = SimpleNamespace(
            is_authenticated=True,
            is_active=True,
            role="seller",
            is_superuser=False,
        )

        with self.assertRaises(ValidationError):

            validate_customer(user)

    def test_valid_administrator(self):

        user = SimpleNamespace(
            is_authenticated=True,
            is_active=True,
            role="administrator",
            is_superuser=True,
        )

        validate_administrator(user)

    def test_customer_not_administrator(self):

        user = SimpleNamespace(
            is_authenticated=True,
            is_active=True,
            role="customer",
            is_superuser=False,
        )

        with self.assertRaises(ValidationError):

            validate_administrator(user)

    def test_inactive_administrator(self):

        user = SimpleNamespace(
            is_authenticated=True,
            is_active=False,
            role="administrator",
            is_superuser=True,
        )

        with self.assertRaises(ValidationError):

            validate_administrator(user)


# ==================================================
# Shipping zone validation
# ==================================================


class ShippingZoneValidatorTests(SimpleTestCase):

    def setUp(self):

        self.zone = ShippingZone(
            name="Hyderabad Test Zone",
            code="hyderabad-test",
            country="IN",
            state="Telangana",
            postal_code_prefix="500",
            supports_standard=True,
            supports_express=True,
            supports_same_day=False,
            supports_cod=True,
        )

    def test_valid_shipping_zone(self):

        validate_shipping_zone(
            self.zone,
            "500001",
            "standard",
            "cod",
        )

    def test_inactive_shipping_zone(self):

        self.zone.is_active = False

        with self.assertRaises(ValidationError):

            validate_shipping_zone(
                self.zone,
                "500001",
            )

    def test_deleted_shipping_zone(self):

        self.zone.is_deleted = True

        with self.assertRaises(ValidationError):

            validate_shipping_zone(
                self.zone,
                "500001",
            )

    def test_postal_code_mismatch(self):

        with self.assertRaises(ValidationError):

            validate_shipping_zone(
                self.zone,
                "110001",
            )

    def test_unsupported_shipping_type(self):

        with self.assertRaises(ValidationError):

            validate_shipping_zone(
                self.zone,
                "500001",
                "same_day",
            )

    def test_unsupported_cod(self):

        self.zone.supports_cod = False

        with self.assertRaises(ValidationError):

            validate_shipping_zone(
                self.zone,
                "500001",
                "standard",
                "cod",
            )


# ==================================================
# Delivery partner validation
# ==================================================


class DeliveryPartnerValidatorTests(SimpleTestCase):

    def setUp(self):

        self.partner = DeliveryPartner(
            name="Test Delivery Partner",
            code="test-delivery",
            is_available=True,
            supports_standard=True,
            supports_express=True,
            supports_same_day=False,
            supports_cod=True,
        )

    def test_valid_delivery_partner(self):

        validate_delivery_partner(
            self.partner,
            "standard",
            "cod",
        )

    def test_unavailable_delivery_partner(self):

        self.partner.is_available = False

        with self.assertRaises(ValidationError):

            validate_delivery_partner(self.partner)

    def test_inactive_delivery_partner(self):

        self.partner.is_active = False

        with self.assertRaises(ValidationError):

            validate_delivery_partner(self.partner)

    def test_deleted_delivery_partner(self):

        self.partner.is_deleted = True

        with self.assertRaises(ValidationError):

            validate_delivery_partner(self.partner)

    def test_unsupported_delivery_type(self):

        with self.assertRaises(ValidationError):

            validate_delivery_partner(
                self.partner,
                "same_day",
            )

    def test_partner_without_cod_support(self):

        self.partner.supports_cod = False

        with self.assertRaises(ValidationError):

            validate_delivery_partner(
                self.partner,
                "standard",
                "cod",
            )


# ==================================================
# Shipment status transitions
# ==================================================


class ShipmentTransitionValidatorTests(SimpleTestCase):

    def test_valid_shipment_transitions(self):

        transitions = [
            ("pending", "assigned"),
            ("assigned", "packed"),
            ("packed", "picked_up"),
            ("picked_up", "in_transit"),
            ("in_transit", "out_for_delivery"),
            ("out_for_delivery", "delivered"),
            ("out_for_delivery", "failed"),
            ("failed", "out_for_delivery"),
            ("failed", "returned"),
            ("pending", "cancelled"),
            ("assigned", "pending"),
        ]

        for current, new in transitions:

            with self.subTest(current=current, new=new):

                validate_shipment_status_transition(
                    current,
                    new,
                )

    def test_invalid_shipment_transitions(self):

        transitions = [
            ("pending", "delivered"),
            ("assigned", "delivered"),
            ("packed", "delivered"),
            ("delivered", "pending"),
            ("cancelled", "assigned"),
            ("returned", "in_transit"),
            ("pending", "pending"),
        ]

        for current, new in transitions:

            with self.subTest(current=current, new=new):

                with self.assertRaises(ValidationError):

                    validate_shipment_status_transition(
                        current,
                        new,
                    )


# ==================================================
# Assignment status transitions
# ==================================================


class AssignmentTransitionValidatorTests(SimpleTestCase):

    def test_valid_assignment_transitions(self):

        transitions = [
            ("assigned", "accepted"),
            ("assigned", "rejected"),
            ("assigned", "cancelled"),
            ("accepted", "in_progress"),
            ("accepted", "cancelled"),
            ("in_progress", "completed"),
        ]

        for current, new in transitions:

            with self.subTest(current=current, new=new):

                validate_assignment_status_transition(
                    current,
                    new,
                )

    def test_invalid_assignment_transitions(self):

        transitions = [
            ("assigned", "completed"),
            ("completed", "assigned"),
            ("rejected", "accepted"),
            ("cancelled", "in_progress"),
            ("assigned", "assigned"),
        ]

        for current, new in transitions:

            with self.subTest(current=current, new=new):

                with self.assertRaises(ValidationError):

                    validate_assignment_status_transition(
                        current,
                        new,
                    )


# ==================================================
# Delivery attempt validation
# ==================================================


class DeliveryAttemptsValidatorTests(SimpleTestCase):

    def test_valid_delivery_attempts(self):

        for attempts in range(4):

            with self.subTest(attempts=attempts):

                validate_delivery_attempts(attempts)

    def test_negative_delivery_attempts(self):

        with self.assertRaises(ValidationError):

            validate_delivery_attempts(-1)

    def test_maximum_attempts_exceeded(self):

        with self.assertRaises(ValidationError):

            validate_delivery_attempts(4)

    def test_invalid_delivery_attempt_types(self):

        for attempts in [True, 1.5, "2", None]:

            with self.subTest(attempts=attempts):

                with self.assertRaises(ValidationError):

                    validate_delivery_attempts(attempts)


# ==================================================
# Cancellation and failure reason validation
# ==================================================


class ReasonValidatorTests(SimpleTestCase):

    def test_valid_reason(self):

        self.assertEqual(
            validate_reason("Customer unavailable"),
            "Customer unavailable",
        )

    def test_empty_reason(self):

        with self.assertRaises(ValidationError):

            validate_reason("")

    def test_whitespace_reason(self):

        with self.assertRaises(ValidationError):

            validate_reason("   ")

    def test_excessive_reason_length(self):

        with self.assertRaises(ValidationError):

            validate_reason("A" * 1001)

    def test_invalid_reason_type(self):

        with self.assertRaises(ValidationError):

            validate_reason(None)
