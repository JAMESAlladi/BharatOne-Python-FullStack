"""
Automated payment serializer tests for BharatOne.

Tests API input validation, response serialization,
payment signatures, refund requests and data protection.

No external gateway requests are performed.
"""

import uuid

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from apps.orders.models import Order

from apps.payments.models import (
    PaymentTransaction,
    PaymentAttempt,
    PaymentRefund,
    PaymentWebhookEvent,
)

from apps.payments.serializers import (
    PaymentCreateSerializer,
    PaymentVerificationSerializer,
    PaymentListSerializer,
    PaymentDetailSerializer,
    PaymentAttemptSerializer,
    PaymentRefundSerializer,
    RefundRequestSerializer,
    AdminRefundSerializer,
    PaymentWebhookEventSerializer,
    PaymentCheckoutSerializer,
)


User = get_user_model()


@override_settings(RAZORPAY_ENABLED=False)
class PaymentSerializerTests(TestCase):
    """Test payment REST API serializers."""

    @classmethod
    def setUpTestData(cls):

        cls.customer = User.objects.create_user(
            username="serializer_customer",
            email="serializer.customer@example.com",
            password="TestOnlyPassword123!",
        )

        cls.administrator = User.objects.create_superuser(
            username="serializer_admin",
            email="serializer.admin@example.com",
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
            status=PaymentTransaction.PaymentStatus.PENDING,
            gateway_order_id="order_Test123",
            is_test_mode=True,
        )

        cls.attempt = PaymentAttempt.objects.create(
            payment=cls.payment,
            attempt_number=1,
            amount=Decimal("5000.00"),
            currency="INR",
            payment_method="upi",
        )

        cls.refund = PaymentRefund.objects.create(
            payment=cls.payment,
            requested_by=cls.administrator,
            refund_type=PaymentRefund.RefundType.PARTIAL,
            amount=Decimal("1500.00"),
            currency="INR",
            reason="Approved test refund",
        )

        cls.webhook = PaymentWebhookEvent.objects.create(
            gateway="razorpay",
            event_id="evt_Test123",
            event_type="payment.captured",
            payment=cls.payment,
            signature_verified=True,
            payload_hash="a" * 64,
            payload={
                "event": "payment.captured"
            },
        )

    # ==========================================
    # PAYMENT CREATION SERIALIZER
    # ==========================================

    def test_valid_payment_creation(self):

        serializer = PaymentCreateSerializer(
            data={
                "order_id": str(self.order.id),
                "idempotency_key": str(uuid.uuid4()),
            }
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

    def test_missing_order_id(self):

        serializer = PaymentCreateSerializer(
            data={
                "idempotency_key": str(uuid.uuid4()),
            }
        )

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            "order_id",
            serializer.errors,
        )

    def test_invalid_order_uuid(self):

        serializer = PaymentCreateSerializer(
            data={
                "order_id": "invalid-order",
                "idempotency_key": str(uuid.uuid4()),
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_missing_idempotency_key(self):

        serializer = PaymentCreateSerializer(
            data={
                "order_id": str(self.order.id),
            }
        )

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            "idempotency_key",
            serializer.errors,
        )

    def test_invalid_idempotency_key(self):

        serializer = PaymentCreateSerializer(
            data={
                "order_id": str(self.order.id),
                "idempotency_key": "invalid-key",
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_zero_idempotency_key(self):

        serializer = PaymentCreateSerializer(
            data={
                "order_id": str(self.order.id),
                "idempotency_key": str(uuid.UUID(int=0)),
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_client_cannot_override_payment_amount(self):

        serializer = PaymentCreateSerializer(
            data={
                "order_id": str(self.order.id),
                "idempotency_key": str(uuid.uuid4()),
                "amount": "1.00",
            }
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

        self.assertNotIn(
            "amount",
            serializer.validated_data,
        )

    # ==========================================
    # PAYMENT VERIFICATION SERIALIZER
    # ==========================================

    def test_valid_payment_verification(self):

        serializer = PaymentVerificationSerializer(
            data={
                "gateway_payment_id": "pay_Test123",
                "signature": "a" * 64,
            }
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

    def test_missing_gateway_payment_id(self):

        serializer = PaymentVerificationSerializer(
            data={
                "signature": "a" * 64,
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_invalid_gateway_payment_id(self):

        serializer = PaymentVerificationSerializer(
            data={
                "gateway_payment_id": "invalid-payment",
                "signature": "a" * 64,
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_missing_payment_signature(self):

        serializer = PaymentVerificationSerializer(
            data={
                "gateway_payment_id": "pay_Test123",
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_short_payment_signature(self):

        serializer = PaymentVerificationSerializer(
            data={
                "gateway_payment_id": "pay_Test123",
                "signature": "abc123",
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_long_payment_signature(self):

        serializer = PaymentVerificationSerializer(
            data={
                "gateway_payment_id": "pay_Test123",
                "signature": "a" * 65,
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_non_hexadecimal_signature(self):

        serializer = PaymentVerificationSerializer(
            data={
                "gateway_payment_id": "pay_Test123",
                "signature": "z" * 64,
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_signature_is_write_only(self):

        serializer = PaymentVerificationSerializer(
            data={
                "gateway_payment_id": "pay_Test123",
                "signature": "a" * 64,
            }
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

        self.assertNotIn(
            "signature",
            serializer.data,
        )

    # ==========================================
    # PAYMENT LIST SERIALIZER
    # ==========================================

    def test_payment_list_id(self):

        data = PaymentListSerializer(
            self.payment
        ).data

        self.assertEqual(
            data["id"],
            str(self.payment.id),
        )

    def test_payment_list_reference(self):

        data = PaymentListSerializer(
            self.payment
        ).data

        self.assertEqual(
            data["payment_reference"],
            self.payment.payment_reference,
        )

    def test_payment_list_order_number(self):

        data = PaymentListSerializer(
            self.payment
        ).data

        self.assertEqual(
            data["order_number"],
            self.order.order_number,
        )

    def test_payment_list_amount(self):

        data = PaymentListSerializer(
            self.payment
        ).data

        self.assertEqual(
            Decimal(str(data["amount"])),
            Decimal("5000.00"),
        )

    def test_payment_list_currency(self):

        data = PaymentListSerializer(
            self.payment
        ).data

        self.assertEqual(data["currency"], "INR")

    def test_payment_list_status(self):

        data = PaymentListSerializer(
            self.payment
        ).data

        self.assertEqual(data["status"], "pending")

    def test_payment_list_hides_metadata(self):

        data = PaymentListSerializer(
            self.payment
        ).data

        self.assertNotIn("metadata", data)

    def test_payment_list_hides_idempotency_key(self):

        data = PaymentListSerializer(
            self.payment
        ).data

        self.assertNotIn("idempotency_key", data)

    # ==========================================
    # PAYMENT DETAIL SERIALIZER
    # ==========================================

    def test_payment_detail_gateway_order_id(self):

        data = PaymentDetailSerializer(
            self.payment
        ).data

        self.assertEqual(
            data["gateway_order_id"],
            "order_Test123",
        )

    def test_payment_detail_signature_status(self):

        data = PaymentDetailSerializer(
            self.payment
        ).data

        self.assertFalse(
            data["signature_verified"]
        )

    def test_payment_detail_contains_attempts(self):

        data = PaymentDetailSerializer(
            self.payment
        ).data

        self.assertEqual(
            len(data["attempts"]),
            1,
        )

    def test_payment_detail_contains_refunds(self):

        data = PaymentDetailSerializer(
            self.payment
        ).data

        self.assertEqual(
            len(data["refunds"]),
            1,
        )

    def test_deleted_attempt_excluded(self):

        self.attempt.soft_delete()

        data = PaymentDetailSerializer(
            self.payment
        ).data

        self.assertEqual(
            len(data["attempts"]),
            0,
        )

    def test_deleted_refund_excluded(self):

        self.refund.soft_delete()

        data = PaymentDetailSerializer(
            self.payment
        ).data

        self.assertEqual(
            len(data["refunds"]),
            0,
        )

    def test_payment_detail_hides_sensitive_fields(self):

        data = PaymentDetailSerializer(
            self.payment
        ).data

        for field in (
            "metadata",
            "idempotency_key",
            "signature",
            "key_secret",
            "webhook_secret",
        ):

            with self.subTest(field=field):

                self.assertNotIn(field, data)

    # ==========================================
    # PAYMENT ATTEMPT SERIALIZER
    # ==========================================

    def test_attempt_serializer_number(self):

        data = PaymentAttemptSerializer(
            self.attempt
        ).data

        self.assertEqual(
            data["attempt_number"],
            1,
        )

    def test_attempt_serializer_amount(self):

        data = PaymentAttemptSerializer(
            self.attempt
        ).data

        self.assertEqual(
            Decimal(str(data["amount"])),
            Decimal("5000.00"),
        )

    def test_attempt_serializer_status(self):

        data = PaymentAttemptSerializer(
            self.attempt
        ).data

        self.assertEqual(
            data["status"],
            "initiated",
        )

    def test_attempt_hides_gateway_response(self):

        data = PaymentAttemptSerializer(
            self.attempt
        ).data

        self.assertNotIn(
            "gateway_response",
            data,
        )

    # ==========================================
    # REFUND REQUEST SERIALIZER
    # ==========================================

    def test_valid_refund_request(self):

        serializer = RefundRequestSerializer(
            data={
                "amount": "1500.00",
                "reason": "Approved refund",
                "idempotency_key": str(uuid.uuid4()),
            }
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

    def test_missing_refund_amount(self):

        serializer = RefundRequestSerializer(
            data={
                "reason": "Approved refund",
                "idempotency_key": str(uuid.uuid4()),
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_zero_refund_amount(self):

        serializer = RefundRequestSerializer(
            data={
                "amount": "0.00",
                "reason": "Approved refund",
                "idempotency_key": str(uuid.uuid4()),
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_negative_refund_amount(self):

        serializer = RefundRequestSerializer(
            data={
                "amount": "-100.00",
                "reason": "Approved refund",
                "idempotency_key": str(uuid.uuid4()),
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_invalid_refund_decimal_places(self):

        serializer = RefundRequestSerializer(
            data={
                "amount": "100.123",
                "reason": "Approved refund",
                "idempotency_key": str(uuid.uuid4()),
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_empty_refund_reason(self):

        serializer = RefundRequestSerializer(
            data={
                "amount": "1500.00",
                "reason": "",
                "idempotency_key": str(uuid.uuid4()),
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_long_refund_reason(self):

        serializer = RefundRequestSerializer(
            data={
                "amount": "1500.00",
                "reason": "a" * 1001,
                "idempotency_key": str(uuid.uuid4()),
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_invalid_refund_idempotency_key(self):

        serializer = RefundRequestSerializer(
            data={
                "amount": "1500.00",
                "reason": "Approved refund",
                "idempotency_key": "invalid-key",
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_zero_refund_idempotency_key(self):

        serializer = RefundRequestSerializer(
            data={
                "amount": "1500.00",
                "reason": "Approved refund",
                "idempotency_key": str(uuid.UUID(int=0)),
            }
        )

        self.assertFalse(serializer.is_valid())

    # ==========================================
    # REFUND RESPONSE SERIALIZER
    # ==========================================

    def test_refund_reference(self):

        data = PaymentRefundSerializer(
            self.refund
        ).data

        self.assertEqual(
            data["refund_reference"],
            self.refund.refund_reference,
        )

    def test_refund_response_amount(self):

        data = PaymentRefundSerializer(
            self.refund
        ).data

        self.assertEqual(
            Decimal(str(data["amount"])),
            Decimal("1500.00"),
        )

    def test_refund_response_status(self):

        data = PaymentRefundSerializer(
            self.refund
        ).data

        self.assertEqual(
            data["status"],
            "requested",
        )

    def test_refund_hides_internal_fields(self):

        data = PaymentRefundSerializer(
            self.refund
        ).data

        for field in (
            "metadata",
            "idempotency_key",
            "failure_code",
            "failure_reason",
        ):

            with self.subTest(field=field):

                self.assertNotIn(field, data)

    # ==========================================
    # ADMINISTRATOR REFUND SERIALIZER
    # ==========================================

    def test_admin_refund_contains_payment_id(self):

        data = AdminRefundSerializer(
            self.refund
        ).data

        self.assertEqual(
            str(data["payment_id"]),
            str(self.payment.id),
        )

    def test_admin_refund_contains_gateway_refund_id(self):

        data = AdminRefundSerializer(
            self.refund
        ).data

        self.assertIn(
            "gateway_refund_id",
            data,
        )

    def test_admin_refund_hides_metadata(self):

        data = AdminRefundSerializer(
            self.refund
        ).data

        self.assertNotIn("metadata", data)

    # ==========================================
    # WEBHOOK EVENT SERIALIZER
    # ==========================================

    def test_webhook_event_id(self):

        data = PaymentWebhookEventSerializer(
            self.webhook
        ).data

        self.assertEqual(
            data["event_id"],
            "evt_Test123",
        )

    def test_webhook_event_type(self):

        data = PaymentWebhookEventSerializer(
            self.webhook
        ).data

        self.assertEqual(
            data["event_type"],
            "payment.captured",
        )

    def test_webhook_signature_status(self):

        data = PaymentWebhookEventSerializer(
            self.webhook
        ).data

        self.assertTrue(
            data["signature_verified"]
        )

    def test_webhook_hides_raw_payload(self):

        data = PaymentWebhookEventSerializer(
            self.webhook
        ).data

        self.assertNotIn("payload", data)

    # ==========================================
    # CHECKOUT CONFIGURATION SERIALIZER
    # ==========================================

    def test_checkout_configuration(self):

        configuration = {
            "key": "rzp_test_BharatOneFake",
            "order_id": "order_Test123",
            "amount": 500000,
            "currency": "INR",
            "name": "BharatOne",
            "description": "Test payment",
            "payment_reference": (
                self.payment.payment_reference
            ),
            "test_mode": True,
        }

        data = PaymentCheckoutSerializer(
            configuration
        ).data

        self.assertEqual(
            data["amount"],
            500000,
        )

        self.assertTrue(data["test_mode"])

    def test_checkout_configuration_hides_secrets(self):

        configuration = {
            "key": "rzp_test_BharatOneFake",
            "order_id": "order_Test123",
            "amount": 500000,
            "currency": "INR",
            "name": "BharatOne",
            "description": "Test payment",
            "payment_reference": (
                self.payment.payment_reference
            ),
            "test_mode": True,
            "key_secret": "PRIVATE_TEST_SECRET",
            "webhook_secret": "PRIVATE_WEBHOOK_SECRET",
        }

        data = PaymentCheckoutSerializer(
            configuration
        ).data

        self.assertNotIn("key_secret", data)

        self.assertNotIn("webhook_secret", data)
