"""
Automated payment REST API tests for BharatOne.

Tests authentication, authorization, payment endpoints,
refund endpoints, gateway restrictions and webhook security.

External HTTP requests are blocked or mocked.
"""

import uuid
import json
import hashlib
import hmac

from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse
from django.core.cache import cache

from rest_framework import status
from rest_framework.test import APITestCase

from apps.orders.models import Order

from apps.payments.models import (
    PaymentTransaction,
    PaymentAttempt,
    PaymentRefund,
    PaymentWebhookEvent,
)


User = get_user_model()


@override_settings(
    RAZORPAY_ENABLED=True,
    RAZORPAY_TEST_MODE=True,
    RAZORPAY_KEY_ID="rzp_test_BharatOneFake",
    RAZORPAY_KEY_SECRET="fake_test_secret",
    RAZORPAY_WEBHOOK_SECRET="fake_webhook_secret",
)
class PaymentAPITests(APITestCase):
    """Test BharatOne payment REST API endpoints."""

    @classmethod
    def setUpTestData(cls):

        cls.customer = User.objects.create_user(
            username="api_payment_customer",
            email="api.payment@example.com",
            password="TestOnlyPassword123!",
        )

        cls.other_customer = User.objects.create_user(
            username="api_other_customer",
            email="api.other@example.com",
            password="TestOnlyPassword123!",
        )

        cls.administrator = User.objects.create_superuser(
            username="api_payment_admin",
            email="api.admin@example.com",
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

    def setUp(self):

        cache.clear()

        self.addCleanup(cache.clear)

        network_guard = patch(
            "requests.sessions.Session.request",
            side_effect=AssertionError(
                "External HTTP requests are prohibited."
            ),
        )

        network_guard.start()

        self.addCleanup(network_guard.stop)

        self.client.force_authenticate(
            user=self.customer
        )

    def payment_url(self, name, **kwargs):

        return reverse(
            f"payments:{name}",
            kwargs=kwargs or None,
        )

    # ==========================================
    # AUTHENTICATION
    # ==========================================

    def test_anonymous_payment_list_rejected(self):

        self.client.force_authenticate(user=None)

        response = self.client.get(
            self.payment_url("payment-list-create")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_anonymous_payment_detail_rejected(self):

        self.client.force_authenticate(user=None)

        response = self.client.get(
            self.payment_url(
                "payment-detail",
                payment_id=self.payment.id,
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_administrator_customer_endpoint_rejected(self):

        self.client.force_authenticate(
            user=self.administrator
        )

        response = self.client.get(
            self.payment_url("payment-list-create")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_inactive_customer_rejected(self):

        self.customer.is_active = False

        self.customer.save()

        response = self.client.get(
            self.payment_url("payment-list-create")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    # ==========================================
    # PAYMENT LIST API
    # ==========================================

    def test_customer_payment_list(self):

        response = self.client.get(
            self.payment_url("payment-list-create")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["count"],
            1,
        )

    def test_payment_list_pagination(self):

        response = self.client.get(
            self.payment_url("payment-list-create")
        )

        self.assertIn("count", response.data)

        self.assertIn("results", response.data)

        self.assertIn("next", response.data)

        self.assertIn("previous", response.data)

    def test_other_customer_payment_list_empty(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.get(
            self.payment_url("payment-list-create")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["count"],
            0,
        )

    def test_deleted_payment_excluded(self):

        self.payment.soft_delete()

        response = self.client.get(
            self.payment_url("payment-list-create")
        )

        self.assertEqual(
            response.data["count"],
            0,
        )

    # ==========================================
    # PAYMENT DETAIL API
    # ==========================================

    def test_payment_detail(self):

        response = self.client.get(
            self.payment_url(
                "payment-detail",
                payment_id=self.payment.id,
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            str(self.payment.id),
        )

    def test_payment_detail_amount(self):

        response = self.client.get(
            self.payment_url(
                "payment-detail",
                payment_id=self.payment.id,
            )
        )

        self.assertEqual(
            Decimal(str(response.data["amount"])),
            Decimal("5000.00"),
        )

    def test_payment_detail_hides_metadata(self):

        response = self.client.get(
            self.payment_url(
                "payment-detail",
                payment_id=self.payment.id,
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertNotIn("metadata", response.data)

        self.assertNotIn(
            "idempotency_key",
            response.data,
        )

    def test_other_customer_payment_detail_rejected(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.get(
            self.payment_url(
                "payment-detail",
                payment_id=self.payment.id,
            )
        )

        self.assertIn(
            response.status_code,
            (
                status.HTTP_400_BAD_REQUEST,
                status.HTTP_403_FORBIDDEN,
                status.HTTP_404_NOT_FOUND,
            ),
        )

    def test_nonexistent_payment_rejected(self):

        response = self.client.get(
            self.payment_url(
                "payment-detail",
                payment_id=uuid.uuid4(),
            )
        )

        self.assertIn(
            response.status_code,
            (
                status.HTTP_400_BAD_REQUEST,
                status.HTTP_404_NOT_FOUND,
            ),
        )

    # ==========================================
    # PAYMENT REFERENCE API
    # ==========================================

    def test_payment_by_reference(self):

        response = self.client.get(
            self.payment_url(
                "payment-reference",
                payment_reference=(
                    self.payment.payment_reference
                ),
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["payment_reference"],
            self.payment.payment_reference,
        )

    def test_other_customer_reference_rejected(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.get(
            self.payment_url(
                "payment-reference",
                payment_reference=(
                    self.payment.payment_reference
                ),
            )
        )

        self.assertIn(
            response.status_code,
            (
                status.HTTP_400_BAD_REQUEST,
                status.HTTP_403_FORBIDDEN,
                status.HTTP_404_NOT_FOUND,
            ),
        )

    # ==========================================
    # PAYMENT SUMMARY API
    # ==========================================

    def test_payment_summary(self):

        response = self.client.get(
            self.payment_url(
                "payment-summary",
                payment_id=self.payment.id,
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["payment_reference"],
            self.payment.payment_reference,
        )

    def test_payment_summary_attempt_count(self):

        response = self.client.get(
            self.payment_url(
                "payment-summary",
                payment_id=self.payment.id,
            )
        )

        self.assertEqual(
            response.data["total_attempts"],
            1,
        )

    # ==========================================
    # PAYMENT CREATION API
    # ==========================================

    def test_invalid_payment_creation_payload(self):

        response = self.client.post(
            self.payment_url("payment-list-create"),
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_invalid_order_uuid_rejected(self):

        response = self.client.post(
            self.payment_url("payment-list-create"),
            {
                "order_id": "invalid-order",
                "idempotency_key": str(uuid.uuid4()),
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    @override_settings(RAZORPAY_ENABLED=False)
    def test_disabled_gateway_payment_creation(self):

        response = self.client.post(
            self.payment_url("payment-list-create"),
            {
                "order_id": str(self.order.id),
                "idempotency_key": str(uuid.uuid4()),
            },
            format="json",
        )

        self.assertIn(
            response.status_code,
            (
                status.HTTP_403_FORBIDDEN,
                status.HTTP_503_SERVICE_UNAVAILABLE,
            ),
        )

    @override_settings(RAZORPAY_ENABLED=False)
    def test_payment_list_available_when_gateway_disabled(self):

        response = self.client.get(
            self.payment_url("payment-list-create")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # ==========================================
    # CHECKOUT CONFIGURATION API
    # ==========================================

    def test_checkout_configuration(self):

        response = self.client.get(
            self.payment_url(
                "payment-checkout",
                payment_id=self.payment.id,
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["amount"],
            500000,
        )

        self.assertTrue(
            response.data["test_mode"]
        )

    def test_checkout_configuration_hides_secrets(self):

        response = self.client.get(
            self.payment_url(
                "payment-checkout",
                payment_id=self.payment.id,
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertNotIn(
            "fake_test_secret",
            str(response.data),
        )

        self.assertNotIn(
            "fake_webhook_secret",
            str(response.data),
        )

    @override_settings(RAZORPAY_ENABLED=False)
    def test_disabled_gateway_checkout_rejected(self):

        response = self.client.get(
            self.payment_url(
                "payment-checkout",
                payment_id=self.payment.id,
            )
        )

        self.assertIn(
            response.status_code,
            (
                status.HTTP_403_FORBIDDEN,
                status.HTTP_503_SERVICE_UNAVAILABLE,
            ),
        )

    # ==========================================
    # PAYMENT ATTEMPTS API
    # ==========================================

    def test_payment_attempt_list(self):

        response = self.client.get(
            self.payment_url(
                "payment-attempts",
                payment_id=self.payment.id,
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_other_customer_attempt_list_rejected(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.get(
            self.payment_url(
                "payment-attempts",
                payment_id=self.payment.id,
            )
        )

        self.assertIn(
            response.status_code,
            (
                status.HTTP_400_BAD_REQUEST,
                status.HTTP_403_FORBIDDEN,
                status.HTTP_404_NOT_FOUND,
            ),
        )

    # ==========================================
    # PAYMENT VERIFICATION API
    # ==========================================

    def test_missing_verification_payload(self):

        response = self.client.post(
            self.payment_url(
                "payment-verify",
                payment_id=self.payment.id,
            ),
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_invalid_signature_rejected(self):

        response = self.client.post(
            self.payment_url(
                "payment-verify",
                payment_id=self.payment.id,
            ),
            {
                "gateway_payment_id": "pay_Test123",
                "signature": "0" * 64,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.payment.refresh_from_db()

        self.assertFalse(
            self.payment.signature_verified
        )

    @override_settings(RAZORPAY_ENABLED=False)
    def test_disabled_gateway_verification_rejected(self):

        response = self.client.post(
            self.payment_url(
                "payment-verify",
                payment_id=self.payment.id,
            ),
            {
                "gateway_payment_id": "pay_Test123",
                "signature": "a" * 64,
            },
            format="json",
        )

        self.assertIn(
            response.status_code,
            (
                status.HTTP_403_FORBIDDEN,
                status.HTTP_503_SERVICE_UNAVAILABLE,
            ),
        )

    # ==========================================
    # CUSTOMER REFUND API
    # ==========================================

    def test_customer_refund_list(self):

        response = self.client.get(
            self.payment_url(
                "payment-refunds",
                payment_id=self.payment.id,
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_customer_refund_detail(self):

        response = self.client.get(
            self.payment_url(
                "payment-refund-detail",
                payment_id=self.payment.id,
                refund_id=self.refund.id,
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            str(self.refund.id),
        )

    def test_other_customer_refund_detail_rejected(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.get(
            self.payment_url(
                "payment-refund-detail",
                payment_id=self.payment.id,
                refund_id=self.refund.id,
            )
        )

        self.assertIn(
            response.status_code,
            (
                status.HTTP_400_BAD_REQUEST,
                status.HTTP_403_FORBIDDEN,
                status.HTTP_404_NOT_FOUND,
            ),
        )

    # ==========================================
    # ADMINISTRATOR REFUND API
    # ==========================================

    def test_customer_cannot_request_refund(self):

        response = self.client.post(
            self.payment_url(
                "admin-refund-request",
                payment_id=self.payment.id,
            ),
            {
                "amount": "1500.00",
                "reason": "Unauthorized refund",
                "idempotency_key": str(uuid.uuid4()),
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_customer_cannot_process_refund(self):

        response = self.client.post(
            self.payment_url(
                "admin-refund-process",
                refund_id=self.refund.id,
            ),
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_customer_cannot_refresh_refund(self):

        response = self.client.post(
            self.payment_url(
                "admin-refund-refresh",
                refund_id=self.refund.id,
            ),
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_customer_cannot_cancel_refund(self):

        response = self.client.post(
            self.payment_url(
                "admin-refund-cancel",
                refund_id=self.refund.id,
            ),
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    @override_settings(RAZORPAY_ENABLED=False)
    def test_disabled_gateway_refund_processing(self):

        self.client.force_authenticate(
            user=self.administrator
        )

        response = self.client.post(
            self.payment_url(
                "admin-refund-process",
                refund_id=self.refund.id,
            ),
            {},
            format="json",
        )

        self.assertIn(
            response.status_code,
            (
                status.HTTP_403_FORBIDDEN,
                status.HTTP_503_SERVICE_UNAVAILABLE,
            ),
        )

    def test_administrator_can_cancel_requested_refund(self):

        self.client.force_authenticate(
            user=self.administrator
        )

        response = self.client.post(
            self.payment_url(
                "admin-refund-cancel",
                refund_id=self.refund.id,
            ),
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.refund.refresh_from_db()

        self.assertEqual(
            self.refund.status,
            PaymentRefund.RefundStatus.CANCELLED,
        )

    # ==========================================
    # ADMINISTRATOR WEBHOOK MONITORING
    # ==========================================

    def test_customer_webhook_monitoring_rejected(self):

        response = self.client.get(
            self.payment_url("admin-webhook-list")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_administrator_webhook_monitoring(self):

        self.client.force_authenticate(
            user=self.administrator
        )

        response = self.client.get(
            self.payment_url("admin-webhook-list")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # ==========================================
    # RAZORPAY WEBHOOK API
    # ==========================================

    def test_webhook_missing_signature(self):

        self.client.force_authenticate(user=None)

        response = self.client.post(
            self.payment_url("razorpay-webhook"),
            data=b'{"event":"payment.captured"}',
            content_type="application/json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_webhook_invalid_signature(self):

        self.client.force_authenticate(user=None)

        response = self.client.post(
            self.payment_url("razorpay-webhook"),
            data=b'{"event":"payment.captured"}',
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE="0" * 64,
            HTTP_X_RAZORPAY_EVENT_ID="evt_Invalid123",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertFalse(
            PaymentWebhookEvent.objects.filter(
                event_id="evt_Invalid123"
            ).exists()
        )

    @override_settings(RAZORPAY_ENABLED=False)
    def test_disabled_gateway_webhook(self):

        self.client.force_authenticate(user=None)

        response = self.client.post(
            self.payment_url("razorpay-webhook"),
            data=b'{"event":"payment.captured"}',
            content_type="application/json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    def test_signed_unsupported_webhook_event(self):

        self.client.force_authenticate(user=None)

        raw_body = json.dumps({
            "event": "unsupported.test.event",
            "payload": {},
        }).encode("utf-8")

        signature = hmac.new(
            b"fake_webhook_secret",
            raw_body,
            hashlib.sha256,
        ).hexdigest()

        response = self.client.post(
            self.payment_url("razorpay-webhook"),
            data=raw_body,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=signature,
            HTTP_X_RAZORPAY_EVENT_ID="evt_Unsupported123",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        event = PaymentWebhookEvent.objects.get(
            event_id="evt_Unsupported123"
        )

        self.assertEqual(
            event.status,
            PaymentWebhookEvent.EventStatus.IGNORED,
        )
