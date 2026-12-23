"""
Automated model tests for BharatOne Payment Management.

Tests payment transactions, attempts, refunds,
webhook events and database constraints.

No external payment gateway requests are performed.
"""

import uuid
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.orders.models import Order

from apps.payments.models import (
    PaymentTransaction,
    PaymentAttempt,
    PaymentRefund,
    PaymentWebhookEvent,
)


User = get_user_model()


@override_settings(RAZORPAY_ENABLED=False)
class PaymentModelTestCase(TestCase):
    """Shared payment model test fixtures."""

    @classmethod
    def setUpTestData(cls):

        cls.customer = User.objects.create_user(
            username="payment_customer",
            email="payment.customer@example.com",
            password="TestOnlyPassword123!",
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
            is_test_mode=True,
        )


class PaymentTransactionTests(PaymentModelTestCase):
    """Test payment transaction behavior."""

    def test_payment_creation(self):

        self.assertIsNotNone(self.payment.id)

        self.assertEqual(
            self.payment.user,
            self.customer,
        )

    def test_payment_reference(self):

        self.assertTrue(
            self.payment.payment_reference.startswith("BOPAY-")
        )

    def test_payment_uuid(self):

        self.assertIsInstance(
            self.payment.id,
            uuid.UUID,
        )

    def test_default_status(self):

        self.assertEqual(
            self.payment.status,
            PaymentTransaction.PaymentStatus.CREATED,
        )

    def test_default_currency(self):

        self.assertEqual(
            self.payment.currency,
            "INR",
        )

    def test_test_mode_enabled(self):

        self.assertTrue(
            self.payment.is_test_mode
        )

    def test_amount_in_paise(self):

        self.assertEqual(
            self.payment.amount_in_paise,
            500000,
        )

    def test_initial_signature_not_verified(self):

        self.assertFalse(
            self.payment.signature_verified
        )

    def test_initial_payment_not_successful(self):

        self.assertFalse(
            self.payment.is_successful
        )

    def test_captured_payment_successful(self):

        self.payment.status = (
            PaymentTransaction.PaymentStatus.CAPTURED
        )

        self.assertTrue(
            self.payment.is_successful
        )

    def test_failed_payment(self):

        self.payment.status = (
            PaymentTransaction.PaymentStatus.FAILED
        )

        self.assertTrue(
            self.payment.is_failed
        )

    def test_initial_refunded_amount(self):

        self.assertEqual(
            self.payment.refunded_amount,
            Decimal("0.00"),
        )

    def test_refundable_amount_before_capture(self):

        self.assertEqual(
            self.payment.refundable_amount,
            Decimal("0.00"),
        )

    def test_refundable_amount_after_capture(self):

        self.payment.status = (
            PaymentTransaction.PaymentStatus.CAPTURED
        )

        self.assertEqual(
            self.payment.refundable_amount,
            Decimal("5000.00"),
        )

    def test_partial_refundable_amount(self):

        self.payment.status = (
            PaymentTransaction.PaymentStatus.PARTIALLY_REFUNDED
        )

        self.payment.refunded_amount = Decimal("1500.00")

        self.assertEqual(
            self.payment.refundable_amount,
            Decimal("3500.00"),
        )

    def test_fully_refunded_payment(self):

        self.payment.status = (
            PaymentTransaction.PaymentStatus.REFUNDED
        )

        self.payment.refunded_amount = self.payment.amount

        self.assertTrue(
            self.payment.is_fully_refunded
        )

        self.assertFalse(
            self.payment.can_refund
        )

    def test_captured_payment_can_refund(self):

        self.payment.status = (
            PaymentTransaction.PaymentStatus.CAPTURED
        )

        self.assertTrue(
            self.payment.can_refund
        )

    def test_unique_payment_per_order(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                PaymentTransaction.objects.create(
                    order=self.order,
                    user=self.customer,
                    amount=Decimal("5000.00"),
                    currency="INR",
                )

    def test_negative_payment_amount_rejected(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                PaymentTransaction.objects.filter(
                    id=self.payment.id
                ).update(
                    amount=Decimal("-100.00")
                )

    def test_excessive_refunded_amount_rejected(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                PaymentTransaction.objects.filter(
                    id=self.payment.id
                ).update(
                    refunded_amount=Decimal("6000.00")
                )


class PaymentAttemptTests(PaymentModelTestCase):
    """Test payment attempt behavior."""

    def setUp(self):

        self.attempt = PaymentAttempt.objects.create(
            payment=self.payment,
            attempt_number=1,
            amount=Decimal("5000.00"),
            currency="INR",
            payment_method="upi",
        )

    def test_attempt_creation(self):

        self.assertIsNotNone(
            self.attempt.id
        )

    def test_attempt_reference(self):

        self.assertIsInstance(
            self.attempt.attempt_reference,
            uuid.UUID,
        )

    def test_default_attempt_status(self):

        self.assertEqual(
            self.attempt.status,
            PaymentAttempt.AttemptStatus.INITIATED,
        )

    def test_attempt_payment_relationship(self):

        self.assertEqual(
            self.attempt.payment,
            self.payment,
        )

    def test_pending_attempt(self):

        self.assertTrue(
            self.attempt.is_pending
        )

    def test_successful_attempt(self):

        self.attempt.status = (
            PaymentAttempt.AttemptStatus.SUCCESS
        )

        self.assertTrue(
            self.attempt.is_successful
        )

    def test_failed_attempt(self):

        self.attempt.status = (
            PaymentAttempt.AttemptStatus.FAILED
        )

        self.assertTrue(
            self.attempt.is_failed
        )

    def test_completed_attempt(self):

        self.attempt.status = (
            PaymentAttempt.AttemptStatus.SUCCESS
        )

        self.assertTrue(
            self.attempt.is_completed
        )

    def test_incomplete_attempt_duration(self):

        self.assertIsNone(
            self.attempt.duration_seconds
        )

    def test_completed_attempt_duration(self):

        self.attempt.completed_at = timezone.now()

        self.assertGreaterEqual(
            self.attempt.duration_seconds,
            0,
        )

    def test_duplicate_attempt_number_rejected(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                PaymentAttempt.objects.create(
                    payment=self.payment,
                    attempt_number=1,
                    amount=Decimal("5000.00"),
                    currency="INR",
                )

    def test_multiple_successful_attempts_rejected(self):

        self.attempt.status = (
            PaymentAttempt.AttemptStatus.SUCCESS
        )

        self.attempt.save()

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                PaymentAttempt.objects.create(
                    payment=self.payment,
                    attempt_number=2,
                    amount=Decimal("5000.00"),
                    currency="INR",
                    status=PaymentAttempt.AttemptStatus.SUCCESS,
                )


class PaymentRefundTests(PaymentModelTestCase):
    """Test payment refund behavior."""

    def setUp(self):

        self.refund = PaymentRefund.objects.create(
            payment=self.payment,
            refund_type=PaymentRefund.RefundType.PARTIAL,
            amount=Decimal("1500.00"),
            currency="INR",
            reason="Automated test refund",
        )

    def test_refund_creation(self):

        self.assertIsNotNone(
            self.refund.id
        )

    def test_refund_reference(self):

        self.assertTrue(
            self.refund.refund_reference.startswith("BOREF-")
        )

    def test_default_refund_status(self):

        self.assertEqual(
            self.refund.status,
            PaymentRefund.RefundStatus.REQUESTED,
        )

    def test_refund_amount_in_paise(self):

        self.assertEqual(
            self.refund.amount_in_paise,
            150000,
        )

    def test_partial_refund(self):

        self.assertTrue(
            self.refund.is_partial_refund
        )

    def test_full_refund(self):

        self.refund.refund_type = (
            PaymentRefund.RefundType.FULL
        )

        self.refund.amount = self.payment.amount

        self.assertTrue(
            self.refund.is_full_refund
        )

    def test_pending_refund(self):

        self.assertTrue(
            self.refund.is_pending
        )

    def test_processed_refund(self):

        self.refund.status = (
            PaymentRefund.RefundStatus.PROCESSED
        )

        self.assertTrue(
            self.refund.is_processed
        )

    def test_failed_refund(self):

        self.refund.status = (
            PaymentRefund.RefundStatus.FAILED
        )

        self.assertTrue(
            self.refund.is_failed
        )

    def test_requested_refund_can_cancel(self):

        self.assertTrue(
            self.refund.can_cancel
        )

    def test_processed_refund_cannot_cancel(self):

        self.refund.status = (
            PaymentRefund.RefundStatus.PROCESSED
        )

        self.assertFalse(
            self.refund.can_cancel
        )

    def test_negative_refund_amount_rejected(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                PaymentRefund.objects.filter(
                    id=self.refund.id
                ).update(
                    amount=Decimal("-100.00")
                )


class PaymentWebhookEventTests(PaymentModelTestCase):
    """Test webhook event behavior."""

    def setUp(self):

        self.event = PaymentWebhookEvent.objects.create(
            gateway="razorpay",
            event_id="evt_test_001",
            event_type="payment.captured",
            payment=self.payment,
            signature_verified=True,
            payload_hash="a" * 64,
        )

    def test_webhook_creation(self):

        self.assertIsNotNone(
            self.event.id
        )

    def test_default_webhook_status(self):

        self.assertEqual(
            self.event.status,
            PaymentWebhookEvent.EventStatus.RECEIVED,
        )

    def test_webhook_signature_verified(self):

        self.assertTrue(
            self.event.is_verified
        )

    def test_processed_webhook(self):

        self.event.status = (
            PaymentWebhookEvent.EventStatus.PROCESSED
        )

        self.assertTrue(
            self.event.is_processed
        )

    def test_failed_webhook(self):

        self.event.status = (
            PaymentWebhookEvent.EventStatus.FAILED
        )

        self.assertTrue(
            self.event.is_failed
        )

    def test_failed_webhook_can_retry(self):

        self.event.status = (
            PaymentWebhookEvent.EventStatus.FAILED
        )

        self.event.processing_attempts = 2

        self.assertTrue(
            self.event.can_retry
        )

    def test_webhook_retry_limit(self):

        self.event.status = (
            PaymentWebhookEvent.EventStatus.FAILED
        )

        self.event.processing_attempts = 5

        self.assertFalse(
            self.event.can_retry
        )

    def test_unverified_webhook_cannot_retry(self):

        self.event.status = (
            PaymentWebhookEvent.EventStatus.FAILED
        )

        self.event.signature_verified = False

        self.assertFalse(
            self.event.can_retry
        )

    def test_duplicate_webhook_event_rejected(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                PaymentWebhookEvent.objects.create(
                    gateway="razorpay",
                    event_id="evt_test_001",
                    event_type="payment.captured",
                )

    def test_empty_webhook_event_id_rejected(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                PaymentWebhookEvent.objects.create(
                    gateway="razorpay",
                    event_id="",
                    event_type="payment.captured",
                )

    def test_unverified_processed_event_rejected(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                PaymentWebhookEvent.objects.create(
                    gateway="razorpay",
                    event_id="evt_test_002",
                    event_type="payment.captured",
                    signature_verified=False,
                    status=PaymentWebhookEvent.EventStatus.PROCESSED,
                )
