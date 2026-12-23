"""
BharatOne - Order Management Validator Tests.
"""

from decimal import Decimal
from uuid import UUID, uuid4

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError
from django.test import TestCase, SimpleTestCase

from apps.orders.models import Order

from apps.orders.validators import (
    validate_customer,
    validate_payment_method,
    validate_currency,
    validate_idempotency_key,
    validate_customer_notes,
    validate_order_amounts,
    validate_status_transition,
)


User = get_user_model()


class CustomerValidatorTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        from apps.orders.tests.shipping_fixtures import create_test_shipping_zones
        create_test_shipping_zones()

        cls.customer = User.objects.create_user(
            username="validator_customer",
            email="validator.customer@example.com",
            password="TestPassword123!",
        )

        cls.seller = User.objects.create_user(
            username="validator_seller",
            email="validator.seller@example.com",
            password="TestPassword123!",
        )

        cls.seller.role = "seller"
        cls.seller.save(update_fields=["role"])

    def test_valid_customer(self):
        validate_customer(self.customer)

    def test_anonymous_customer(self):
        with self.assertRaises(ValidationError):
            validate_customer(AnonymousUser())

    def test_seller_not_allowed(self):
        with self.assertRaises(ValidationError):
            validate_customer(self.seller)

    def test_inactive_customer(self):
        self.customer.is_active = False

        with self.assertRaises(ValidationError):
            validate_customer(self.customer)


class PaymentMethodValidatorTests(SimpleTestCase):

    def test_valid_cod_payment(self):
        validate_payment_method("cod")

    def test_upi_not_supported(self):
        with self.assertRaises(ValidationError):
            validate_payment_method("upi")

    def test_card_not_supported(self):
        with self.assertRaises(ValidationError):
            validate_payment_method("card")

    def test_wallet_not_supported(self):
        with self.assertRaises(ValidationError):
            validate_payment_method("wallet")

    def test_net_banking_not_supported(self):
        with self.assertRaises(ValidationError):
            validate_payment_method("net_banking")

    def test_invalid_payment_method(self):
        with self.assertRaises(ValidationError):
            validate_payment_method("invalid")

    def test_empty_payment_method(self):
        with self.assertRaises(ValidationError):
            validate_payment_method("")


class CurrencyValidatorTests(SimpleTestCase):

    def test_valid_inr_currency(self):
        validate_currency("INR")

    def test_invalid_usd_currency(self):
        with self.assertRaises(ValidationError):
            validate_currency("USD")

    def test_invalid_eur_currency(self):
        with self.assertRaises(ValidationError):
            validate_currency("EUR")

    def test_invalid_gbp_currency(self):
        with self.assertRaises(ValidationError):
            validate_currency("GBP")

    def test_empty_currency(self):
        with self.assertRaises(ValidationError):
            validate_currency("")


class IdempotencyKeyValidatorTests(SimpleTestCase):

    def test_valid_uuid_object(self):
        key = uuid4()

        result = validate_idempotency_key(key)

        self.assertEqual(result, key)

    def test_valid_uuid_string(self):
        key = uuid4()

        result = validate_idempotency_key(str(key))

        self.assertEqual(result, key)

    def test_invalid_uuid_string(self):
        with self.assertRaises(ValidationError):
            validate_idempotency_key("invalid-key")

    def test_empty_uuid(self):
        with self.assertRaises(ValidationError):
            validate_idempotency_key("")

    def test_zero_uuid(self):
        with self.assertRaises(ValidationError):
            validate_idempotency_key(UUID(int=0))

    def test_none_uuid(self):
        with self.assertRaises(ValidationError):
            validate_idempotency_key(None)


class CustomerNotesValidatorTests(SimpleTestCase):

    def test_valid_customer_notes(self):
        validate_customer_notes(
            "Please deliver before evening."
        )

    def test_empty_customer_notes(self):
        validate_customer_notes("")

    def test_maximum_length_notes(self):
        validate_customer_notes("A" * 1000)

    def test_excessive_length_notes(self):
        with self.assertRaises(ValidationError):
            validate_customer_notes("A" * 1001)

    def test_invalid_notes_type(self):
        with self.assertRaises(ValidationError):
            validate_customer_notes(12345)


class OrderAmountValidatorTests(SimpleTestCase):

    def setUp(self):

        self.amounts = {
            "subtotal": Decimal("2000.00"),
            "discount_amount": Decimal("200.00"),
            "tax_amount": Decimal("100.00"),
            "shipping_charge": Decimal("50.00"),
            "total_amount": Decimal("1950.00"),
        }

    def test_valid_order_amounts(self):
        validate_order_amounts(**self.amounts)

    def test_negative_subtotal(self):
        self.amounts["subtotal"] = Decimal("-100")

        with self.assertRaises(ValidationError):
            validate_order_amounts(**self.amounts)

    def test_negative_discount(self):
        self.amounts["discount_amount"] = Decimal("-10")

        with self.assertRaises(ValidationError):
            validate_order_amounts(**self.amounts)

    def test_negative_tax(self):
        self.amounts["tax_amount"] = Decimal("-10")

        with self.assertRaises(ValidationError):
            validate_order_amounts(**self.amounts)

    def test_negative_shipping_charge(self):
        self.amounts["shipping_charge"] = Decimal("-10")

        with self.assertRaises(ValidationError):
            validate_order_amounts(**self.amounts)

    def test_negative_total(self):
        self.amounts["total_amount"] = Decimal("-100")

        with self.assertRaises(ValidationError):
            validate_order_amounts(**self.amounts)

    def test_discount_exceeds_subtotal(self):
        self.amounts["discount_amount"] = Decimal("3000")

        with self.assertRaises(ValidationError):
            validate_order_amounts(**self.amounts)

    def test_incorrect_total(self):
        self.amounts["total_amount"] = Decimal("999")

        with self.assertRaises(ValidationError):
            validate_order_amounts(**self.amounts)

    def test_zero_total(self):

        amounts = {
            "subtotal": Decimal("0"),
            "discount_amount": Decimal("0"),
            "tax_amount": Decimal("0"),
            "shipping_charge": Decimal("0"),
            "total_amount": Decimal("0"),
        }

        with self.assertRaises(ValidationError):
            validate_order_amounts(**amounts)

    def test_non_finite_amount(self):
        self.amounts["subtotal"] = Decimal("NaN")

        with self.assertRaises(ValidationError):
            validate_order_amounts(**self.amounts)

    def test_infinite_amount(self):
        self.amounts["subtotal"] = Decimal("Infinity")

        with self.assertRaises(ValidationError):
            validate_order_amounts(**self.amounts)


class OrderStatusTransitionTests(SimpleTestCase):

    def test_pending_to_confirmed(self):
        validate_status_transition(
            Order.OrderStatus.PENDING,
            Order.OrderStatus.CONFIRMED,
        )

    def test_pending_to_cancelled(self):
        validate_status_transition(
            Order.OrderStatus.PENDING,
            Order.OrderStatus.CANCELLED,
        )

    def test_confirmed_to_processing(self):
        validate_status_transition(
            Order.OrderStatus.CONFIRMED,
            Order.OrderStatus.PROCESSING,
        )

    def test_confirmed_to_cancelled(self):
        validate_status_transition(
            Order.OrderStatus.CONFIRMED,
            Order.OrderStatus.CANCELLED,
        )

    def test_processing_to_packed(self):
        validate_status_transition(
            Order.OrderStatus.PROCESSING,
            Order.OrderStatus.PACKED,
        )

    def test_processing_to_cancelled(self):
        validate_status_transition(
            Order.OrderStatus.PROCESSING,
            Order.OrderStatus.CANCELLED,
        )

    def test_packed_to_shipped(self):
        validate_status_transition(
            Order.OrderStatus.PACKED,
            Order.OrderStatus.SHIPPED,
        )

    def test_shipped_to_out_for_delivery(self):
        validate_status_transition(
            Order.OrderStatus.SHIPPED,
            Order.OrderStatus.OUT_FOR_DELIVERY,
        )

    def test_out_for_delivery_to_delivered(self):
        validate_status_transition(
            Order.OrderStatus.OUT_FOR_DELIVERY,
            Order.OrderStatus.DELIVERED,
        )

    def test_delivered_to_returned(self):
        validate_status_transition(
            Order.OrderStatus.DELIVERED,
            Order.OrderStatus.RETURNED,
        )

    def test_pending_to_delivered_invalid(self):
        with self.assertRaises(ValidationError):
            validate_status_transition(
                Order.OrderStatus.PENDING,
                Order.OrderStatus.DELIVERED,
            )

    def test_shipped_to_cancelled_invalid(self):
        with self.assertRaises(ValidationError):
            validate_status_transition(
                Order.OrderStatus.SHIPPED,
                Order.OrderStatus.CANCELLED,
            )

    def test_cancelled_to_confirmed_invalid(self):
        with self.assertRaises(ValidationError):
            validate_status_transition(
                Order.OrderStatus.CANCELLED,
                Order.OrderStatus.CONFIRMED,
            )

    def test_returned_to_pending_invalid(self):
        with self.assertRaises(ValidationError):
            validate_status_transition(
                Order.OrderStatus.RETURNED,
                Order.OrderStatus.PENDING,
            )

    def test_same_status_invalid(self):
        with self.assertRaises(ValidationError):
            validate_status_transition(
                Order.OrderStatus.PENDING,
                Order.OrderStatus.PENDING,
            )
