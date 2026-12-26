from unittest.mock import patch
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, override_settings

from apps.orders.models import Order, InventoryReservation
from apps.orders.serializers import CheckoutSerializer
from apps.orders.validators import validate_payment_method
from apps.orders.tests.test_checkout import CheckoutServiceTestCase
from apps.payments.models import PaymentTransaction


SANDBOX_SETTINGS = {
    "DEBUG": True,
    "RAZORPAY_ENABLED": True,
    "RAZORPAY_TEST_MODE": True,
    "RAZORPAY_SANDBOX_CHECKOUT_ENABLED": True,
    "RAZORPAY_KEY_ID": "rzp_test_fixture",
    "RAZORPAY_KEY_SECRET": "dummy-test-secret",
    "RAZORPAY_WEBHOOK_SECRET": "dummy-webhook-secret",
}


@override_settings(**SANDBOX_SETTINGS)
class SandboxValidationTests(SimpleTestCase):

    def serializer(self, method="card"):
        return CheckoutSerializer(data={
            "shipping_address_id": uuid4(),
            "idempotency_key": uuid4(),
            "payment_method": method,
        })

    def test_card_allowed_in_sandbox(self):
        self.assertTrue(validate_payment_method("card"))

    def test_card_serializer_accepts_sandbox(self):
        serializer = self.serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_unsafe_configurations_rejected(self):
        configurations = [
            ("DEBUG", False),
            ("RAZORPAY_ENABLED", False),
            ("RAZORPAY_TEST_MODE", False),
            ("RAZORPAY_SANDBOX_CHECKOUT_ENABLED", False),
            ("RAZORPAY_KEY_ID", "rzp_live_fixture"),
            ("RAZORPAY_KEY_SECRET", ""),
            ("RAZORPAY_WEBHOOK_SECRET", ""),
            ("PAYMENT_SECURITY", {"ALLOW_LIVE_PAYMENTS": True}),
        ]

        for name, value in configurations:
            with self.subTest(setting=name):
                with override_settings(**{name: value}):
                    with self.assertRaises(ValidationError):
                        validate_payment_method("card")

                    self.assertFalse(
                        self.serializer().is_valid()
                    )

    @override_settings(
        RAZORPAY_SANDBOX_CHECKOUT_ENABLED=False
    )
    def test_cod_remains_available(self):
        self.assertTrue(validate_payment_method("cod"))
        self.assertTrue(self.serializer("cod").is_valid())

    def test_other_payment_methods_rejected(self):
        for method in ("upi", "wallet", "net_banking"):
            with self.assertRaises(ValidationError):
                validate_payment_method(method)


@override_settings(**SANDBOX_SETTINGS)
class SandboxCheckoutTests(CheckoutServiceTestCase):

    def test_pending_card_order_created(self):
        with patch(
            "requests.sessions.Session.request",
            side_effect=AssertionError("Unexpected gateway call"),
        ):
            order = self.create_order(payment_method="card")

        self.assertEqual(order.payment_method, "card")
        self.assertEqual(order.status, Order.OrderStatus.PENDING)
        self.assertEqual(
            order.payment_status,
            Order.PaymentStatus.PENDING,
        )

        self.inventory.refresh_from_db()

        self.assertEqual(self.inventory.quantity, 100)
        self.assertEqual(self.inventory.reserved_quantity, 2)

        reservation = InventoryReservation.objects.get(order=order)
        self.assertTrue(reservation.is_reserved)

        self.assertFalse(
            PaymentTransaction.objects.filter(order=order).exists()
        )

    @override_settings(
        RAZORPAY_SANDBOX_CHECKOUT_ENABLED=False
    )
    def test_disabled_checkout_creates_no_order(self):
        with self.assertRaises(ValidationError):
            self.create_order(payment_method="card")

        self.assertFalse(
            Order.objects.filter(user=self.customer).exists()
        )
