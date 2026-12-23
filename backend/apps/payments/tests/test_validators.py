"""
Automated validator tests for BharatOne Payment Management.

Tests financial validation, payment ownership,
authorization, status transitions and refund restrictions.

No external gateway requests are performed.
"""

import uuid
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings

from apps.orders.models import Order

from apps.payments.models import (
    PaymentTransaction,
    PaymentRefund,
)

from apps.payments.validators import (
    validate_customer,
    validate_administrator,
    validate_currency,
    validate_gateway,
    validate_payment_method,
    validate_decimal_amount,
    validate_payment_amount,
    validate_idempotency_key,
    validate_order_for_payment,
    validate_payment_ownership,
    validate_payment_status_transition,
    validate_gateway_amount,
    validate_gateway_currency,
    validate_gateway_order_id,
    validate_refund_reason,
    validate_refund_amount,
    validate_refund_request,
)


User = get_user_model()


@override_settings(RAZORPAY_ENABLED=False)
class PaymentValidatorTests(TestCase):
    """Test payment business validation rules."""

    @classmethod
    def setUpTestData(cls):

        cls.customer = User.objects.create_user(
            username="validator_customer",
            email="validator.customer@example.com",
            password="TestOnlyPassword123!",
        )

        cls.other_customer = User.objects.create_user(
            username="other_customer",
            email="other.customer@example.com",
            password="TestOnlyPassword123!",
        )

        cls.administrator = User.objects.create_superuser(
            username="payment_admin",
            email="payment.admin@example.com",
            password="AdminTestPassword123!",
        )

        cls.order = Order.objects.create(
            user=cls.customer,
            payment_method=Order.PaymentMethod.UPI,
            currency="INR",
            subtotal=Decimal("5000.00"),
            discount_amount=Decimal("0.00"),
            tax_amount=Decimal("0.00"),
            shipping_charge=Decimal("0.00"),
            total_amount=Decimal("5000.00"),
        )

        cls.payment = PaymentTransaction.objects.create(
            order=cls.order,
            user=cls.customer,
            gateway="razorpay",
            payment_method="upi",
            amount=Decimal("5000.00"),
            currency="INR",
            gateway_order_id="order_Test123",
            is_test_mode=True,
        )

    # ==========================================
    # CUSTOMER AND ADMINISTRATOR VALIDATION
    # ==========================================

    def test_valid_customer(self):

        validate_customer(self.customer)

    def test_anonymous_customer_rejected(self):

        with self.assertRaises(ValidationError):
            validate_customer(AnonymousUser())

    def test_inactive_customer_rejected(self):

        self.customer.is_active = False

        with self.assertRaises(ValidationError):
            validate_customer(self.customer)

    def test_administrator_as_customer_rejected(self):

        with self.assertRaises(ValidationError):
            validate_customer(self.administrator)

    def test_valid_administrator(self):

        validate_administrator(self.administrator)

    def test_customer_as_administrator_rejected(self):

        with self.assertRaises(ValidationError):
            validate_administrator(self.customer)

    def test_inactive_administrator_rejected(self):

        self.administrator.is_active = False

        with self.assertRaises(ValidationError):
            validate_administrator(self.administrator)

    # ==========================================
    # CURRENCY VALIDATION
    # ==========================================

    def test_valid_currency(self):

        validate_currency("INR")

    def test_unsupported_currency(self):

        with self.assertRaises(ValidationError):
            validate_currency("USD")

    def test_empty_currency(self):

        with self.assertRaises(ValidationError):
            validate_currency("")

    # ==========================================
    # PAYMENT GATEWAY VALIDATION
    # ==========================================

    def test_valid_gateway(self):

        validate_gateway("razorpay")

    def test_unsupported_gateway(self):

        with self.assertRaises(ValidationError):
            validate_gateway("unknown_gateway")

    # ==========================================
    # PAYMENT METHOD VALIDATION
    # ==========================================

    def test_supported_payment_methods(self):

        for method in (
            "upi",
            "card",
            "net_banking",
            "wallet",
        ):

            with self.subTest(method=method):
                validate_payment_method(method)

    def test_cod_payment_method_rejected(self):

        with self.assertRaises(ValidationError):
            validate_payment_method("cod")

    def test_unknown_payment_method_rejected(self):

        with self.assertRaises(ValidationError):
            validate_payment_method("unknown")

    # ==========================================
    # DECIMAL AMOUNT VALIDATION
    # ==========================================

    def test_valid_decimal_amount(self):

        validate_decimal_amount(
            Decimal("1500.00")
        )

    def test_valid_string_amount(self):

        validate_decimal_amount("1500.50")

    def test_zero_amount_rejected(self):

        with self.assertRaises(ValidationError):
            validate_decimal_amount("0.00")

    def test_negative_amount_rejected(self):

        with self.assertRaises(ValidationError):
            validate_decimal_amount("-100.00")

    def test_float_amount_rejected(self):

        with self.assertRaises(ValidationError):
            validate_decimal_amount(100.50)

    def test_boolean_amount_rejected(self):

        with self.assertRaises(ValidationError):
            validate_decimal_amount(True)

    def test_invalid_string_amount_rejected(self):

        with self.assertRaises(ValidationError):
            validate_decimal_amount("invalid")

    def test_nan_amount_rejected(self):

        with self.assertRaises(ValidationError):
            validate_decimal_amount("NaN")

    def test_infinite_amount_rejected(self):

        with self.assertRaises(ValidationError):
            validate_decimal_amount("Infinity")

    def test_excessive_decimal_places_rejected(self):

        with self.assertRaises(ValidationError):
            validate_decimal_amount("100.123")

    # ==========================================
    # PAYMENT AMOUNT LIMITS
    # ==========================================

    def test_valid_payment_amount(self):

        validate_payment_amount(
            Decimal("5000.00")
        )

    def test_minimum_payment_amount(self):

        validate_payment_amount(
            Decimal("1.00")
        )

    def test_maximum_payment_amount(self):

        validate_payment_amount(
            Decimal("500000.00")
        )

    def test_below_minimum_payment_amount(self):

        with self.assertRaises(ValidationError):
            validate_payment_amount(
                Decimal("0.50")
            )

    def test_above_maximum_payment_amount(self):

        with self.assertRaises(ValidationError):
            validate_payment_amount(
                Decimal("500001.00")
            )

    # ==========================================
    # IDEMPOTENCY KEY VALIDATION
    # ==========================================

    def test_valid_uuid_idempotency_key(self):

        key = uuid.uuid4()

        self.assertEqual(
            validate_idempotency_key(key),
            key,
        )

    def test_valid_string_idempotency_key(self):

        key = uuid.uuid4()

        self.assertEqual(
            validate_idempotency_key(str(key)),
            key,
        )

    def test_invalid_idempotency_key(self):

        with self.assertRaises(ValidationError):
            validate_idempotency_key("invalid-key")

    def test_zero_uuid_rejected(self):

        with self.assertRaises(ValidationError):
            validate_idempotency_key(
                uuid.UUID(int=0)
            )

    # ==========================================
    # ORDER VALIDATION
    # ==========================================

    def test_valid_order_for_payment(self):

        validate_order_for_payment(
            self.customer,
            self.order,
        )

    def test_other_customer_order_rejected(self):

        with self.assertRaises(ValidationError):
            validate_order_for_payment(
                self.other_customer,
                self.order,
            )

    def test_cancelled_order_rejected(self):

        self.order.status = (
            Order.OrderStatus.CANCELLED
        )

        with self.assertRaises(ValidationError):
            validate_order_for_payment(
                self.customer,
                self.order,
            )

    def test_paid_order_rejected(self):

        self.order.payment_status = (
            Order.PaymentStatus.PAID
        )

        with self.assertRaises(ValidationError):
            validate_order_for_payment(
                self.customer,
                self.order,
            )

    def test_deleted_order_rejected(self):

        self.order.is_deleted = True

        with self.assertRaises(ValidationError):
            validate_order_for_payment(
                self.customer,
                self.order,
            )

    def test_cod_order_rejected(self):

        self.order.payment_method = (
            Order.PaymentMethod.COD
        )

        with self.assertRaises(ValidationError):
            validate_order_for_payment(
                self.customer,
                self.order,
            )

    # ==========================================
    # PAYMENT OWNERSHIP
    # ==========================================

    def test_valid_payment_owner(self):

        validate_payment_ownership(
            self.customer,
            self.payment,
        )

    def test_other_payment_owner_rejected(self):

        with self.assertRaises(ValidationError):
            validate_payment_ownership(
                self.other_customer,
                self.payment,
            )

    def test_deleted_payment_rejected(self):

        self.payment.is_deleted = True

        with self.assertRaises(ValidationError):
            validate_payment_ownership(
                self.customer,
                self.payment,
            )

    # ==========================================
    # PAYMENT STATUS TRANSITIONS
    # ==========================================

    def test_created_to_pending(self):

        validate_payment_status_transition(
            "created",
            "pending",
        )

    def test_pending_to_captured(self):

        validate_payment_status_transition(
            "pending",
            "captured",
        )

    def test_captured_to_partially_refunded(self):

        validate_payment_status_transition(
            "captured",
            "partially_refunded",
        )

    def test_captured_to_refunded(self):

        validate_payment_status_transition(
            "captured",
            "refunded",
        )

    def test_refunded_to_pending_rejected(self):

        with self.assertRaises(ValidationError):
            validate_payment_status_transition(
                "refunded",
                "pending",
            )

    def test_failed_to_captured_rejected(self):

        with self.assertRaises(ValidationError):
            validate_payment_status_transition(
                "failed",
                "captured",
            )

    # ==========================================
    # GATEWAY RESPONSE VALIDATION
    # ==========================================

    def test_matching_gateway_amount(self):

        validate_gateway_amount(
            self.payment,
            500000,
        )

    def test_mismatched_gateway_amount(self):

        with self.assertRaises(ValidationError):
            validate_gateway_amount(
                self.payment,
                100000,
            )

    def test_boolean_gateway_amount_rejected(self):

        with self.assertRaises(ValidationError):
            validate_gateway_amount(
                self.payment,
                True,
            )

    def test_matching_gateway_currency(self):

        validate_gateway_currency(
            self.payment,
            "INR",
        )

    def test_mismatched_gateway_currency(self):

        with self.assertRaises(ValidationError):
            validate_gateway_currency(
                self.payment,
                "USD",
            )

    def test_matching_gateway_order_id(self):

        validate_gateway_order_id(
            self.payment,
            "order_Test123",
        )

    def test_mismatched_gateway_order_id(self):

        with self.assertRaises(ValidationError):
            validate_gateway_order_id(
                self.payment,
                "order_Invalid123",
            )

    # ==========================================
    # REFUND REASON VALIDATION
    # ==========================================

    def test_valid_refund_reason(self):

        validate_refund_reason(
            "Customer return approved"
        )

    def test_empty_refund_reason(self):

        with self.assertRaises(ValidationError):
            validate_refund_reason("")

    def test_whitespace_refund_reason(self):

        with self.assertRaises(ValidationError):
            validate_refund_reason("   ")

    def test_long_refund_reason(self):

        with self.assertRaises(ValidationError):
            validate_refund_reason("a" * 1001)

    # ==========================================
    # REFUND AMOUNT VALIDATION
    # ==========================================

    def test_valid_partial_refund_amount(self):

        self.payment.status = (
            PaymentTransaction.PaymentStatus.CAPTURED
        )

        validate_refund_amount(
            self.payment,
            Decimal("1500.00"),
        )

    def test_valid_full_refund_amount(self):

        self.payment.status = (
            PaymentTransaction.PaymentStatus.CAPTURED
        )

        validate_refund_amount(
            self.payment,
            Decimal("5000.00"),
        )

    def test_excessive_refund_amount(self):

        self.payment.status = (
            PaymentTransaction.PaymentStatus.CAPTURED
        )

        with self.assertRaises(ValidationError):
            validate_refund_amount(
                self.payment,
                Decimal("6000.00"),
            )

    def test_uncaptured_payment_refund_rejected(self):

        with self.assertRaises(ValidationError):
            validate_refund_amount(
                self.payment,
                Decimal("1000.00"),
            )

    def test_pending_refund_reduces_available_amount(self):

        self.payment.status = (
            PaymentTransaction.PaymentStatus.CAPTURED
        )

        PaymentRefund.objects.create(
            payment=self.payment,
            refund_type=PaymentRefund.RefundType.PARTIAL,
            amount=Decimal("3000.00"),
            currency="INR",
            reason="Pending test refund",
        )

        with self.assertRaises(ValidationError):
            validate_refund_amount(
                self.payment,
                Decimal("2500.00"),
            )

    # ==========================================
    # COMPLETE REFUND REQUEST VALIDATION
    # ==========================================

    def test_valid_refund_request(self):

        self.payment.status = (
            PaymentTransaction.PaymentStatus.CAPTURED
        )

        result = validate_refund_request(
            administrator=self.administrator,
            payment=self.payment,
            amount=Decimal("1500.00"),
            reason="Approved customer refund",
            idempotency_key=uuid.uuid4(),
        )

        self.assertEqual(
            result["amount"],
            Decimal("1500.00"),
        )

    def test_unauthorized_refund_request(self):

        self.payment.status = (
            PaymentTransaction.PaymentStatus.CAPTURED
        )

        with self.assertRaises(ValidationError):
            validate_refund_request(
                administrator=self.customer,
                payment=self.payment,
                amount=Decimal("1500.00"),
                reason="Unauthorized refund",
                idempotency_key=uuid.uuid4(),
            )

    def test_live_payment_refund_rejected(self):

        self.payment.status = (
            PaymentTransaction.PaymentStatus.CAPTURED
        )

        self.payment.is_test_mode = False

        with self.assertRaises(ValidationError):
            validate_refund_request(
                administrator=self.administrator,
                payment=self.payment,
                amount=Decimal("1500.00"),
                reason="Live refund test",
                idempotency_key=uuid.uuid4(),
            )
