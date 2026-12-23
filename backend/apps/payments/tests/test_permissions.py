"""
Automated payment security and permission tests.

Tests customer authorization, administrator authorization,
object ownership, gateway configuration and test-mode restrictions.

No external payment gateway requests are performed.
"""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase, override_settings

from rest_framework.test import APIRequestFactory

from apps.orders.models import Order

from apps.payments.models import (
    PaymentTransaction,
    PaymentAttempt,
    PaymentRefund,
)

from apps.payments.permissions import (
    IsPaymentCustomer,
    IsPaymentAdministrator,
    IsPaymentOwner,
    IsPaymentAttemptOwner,
    IsRefundOwner,
    IsTestModePayment,
    IsPaymentGatewayEnabled,
    CanManageRefund,
)


User = get_user_model()


@override_settings(
    RAZORPAY_ENABLED=True,
    RAZORPAY_TEST_MODE=True,
    RAZORPAY_KEY_ID="rzp_test_BharatOneFake",
    RAZORPAY_KEY_SECRET="fake_test_secret",
    RAZORPAY_WEBHOOK_SECRET="fake_webhook_secret",
    PAYMENT_SECURITY={
        "ALLOW_LIVE_PAYMENTS": False,
    },
)
class PaymentPermissionTests(TestCase):
    """Test payment security and permission classes."""

    @classmethod
    def setUpTestData(cls):

        cls.customer = User.objects.create_user(
            username="permission_customer",
            email="permission.customer@example.com",
            password="TestOnlyPassword123!",
        )

        cls.other_customer = User.objects.create_user(
            username="permission_other",
            email="permission.other@example.com",
            password="TestOnlyPassword123!",
        )

        cls.administrator = User.objects.create_superuser(
            username="permission_admin",
            email="permission.admin@example.com",
            password="AdminTestPassword123!",
        )

        cls.seller = User.objects.create_user(
            username="permission_seller",
            email="permission.seller@example.com",
            password="TestOnlyPassword123!",
        )

        cls.seller.role = "seller"
        cls.seller.save()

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

        self.factory = APIRequestFactory()

    def make_request(self, user):

        request = self.factory.get(
            "/api/v1/payments/"
        )

        request.user = user

        return request

    # ==========================================
    # CUSTOMER PERMISSIONS
    # ==========================================

    def test_active_customer_allowed(self):

        permission = IsPaymentCustomer()

        self.assertTrue(
            permission.has_permission(
                self.make_request(self.customer),
                None,
            )
        )

    def test_anonymous_customer_rejected(self):

        permission = IsPaymentCustomer()

        self.assertFalse(
            permission.has_permission(
                self.make_request(AnonymousUser()),
                None,
            )
        )

    def test_inactive_customer_rejected(self):

        self.customer.is_active = False

        permission = IsPaymentCustomer()

        self.assertFalse(
            permission.has_permission(
                self.make_request(self.customer),
                None,
            )
        )

    def test_seller_customer_permission_rejected(self):

        permission = IsPaymentCustomer()

        self.assertFalse(
            permission.has_permission(
                self.make_request(self.seller),
                None,
            )
        )

    def test_administrator_customer_permission_rejected(self):

        permission = IsPaymentCustomer()

        self.assertFalse(
            permission.has_permission(
                self.make_request(self.administrator),
                None,
            )
        )

    # ==========================================
    # ADMINISTRATOR PERMISSIONS
    # ==========================================

    def test_administrator_allowed(self):

        permission = IsPaymentAdministrator()

        self.assertTrue(
            permission.has_permission(
                self.make_request(self.administrator),
                None,
            )
        )

    def test_customer_administrator_permission_rejected(self):

        permission = IsPaymentAdministrator()

        self.assertFalse(
            permission.has_permission(
                self.make_request(self.customer),
                None,
            )
        )

    def test_anonymous_administrator_rejected(self):

        permission = IsPaymentAdministrator()

        self.assertFalse(
            permission.has_permission(
                self.make_request(AnonymousUser()),
                None,
            )
        )

    def test_inactive_administrator_rejected(self):

        self.administrator.is_active = False

        permission = IsPaymentAdministrator()

        self.assertFalse(
            permission.has_permission(
                self.make_request(self.administrator),
                None,
            )
        )

    def test_staff_without_superuser_rejected(self):

        self.customer.is_staff = True

        self.customer.is_superuser = False

        permission = IsPaymentAdministrator()

        self.assertFalse(
            permission.has_permission(
                self.make_request(self.customer),
                None,
            )
        )

    # ==========================================
    # PAYMENT OWNERSHIP
    # ==========================================

    def test_payment_owner_allowed(self):

        permission = IsPaymentOwner()

        self.assertTrue(
            permission.has_object_permission(
                self.make_request(self.customer),
                None,
                self.payment,
            )
        )

    def test_other_customer_payment_rejected(self):

        permission = IsPaymentOwner()

        self.assertFalse(
            permission.has_object_permission(
                self.make_request(self.other_customer),
                None,
                self.payment,
            )
        )

    def test_anonymous_payment_owner_rejected(self):

        permission = IsPaymentOwner()

        self.assertFalse(
            permission.has_object_permission(
                self.make_request(AnonymousUser()),
                None,
                self.payment,
            )
        )

    def test_deleted_payment_rejected(self):

        self.payment.is_deleted = True

        permission = IsPaymentOwner()

        self.assertFalse(
            permission.has_object_permission(
                self.make_request(self.customer),
                None,
                self.payment,
            )
        )

    def test_inactive_payment_rejected(self):

        self.payment.is_active = False

        permission = IsPaymentOwner()

        self.assertFalse(
            permission.has_object_permission(
                self.make_request(self.customer),
                None,
                self.payment,
            )
        )

    def test_mismatched_order_owner_rejected(self):

        self.order.user = self.other_customer

        self.payment.order = self.order

        permission = IsPaymentOwner()

        self.assertFalse(
            permission.has_object_permission(
                self.make_request(self.customer),
                None,
                self.payment,
            )
        )

    # ==========================================
    # PAYMENT ATTEMPT OWNERSHIP
    # ==========================================

    def test_payment_attempt_owner_allowed(self):

        permission = IsPaymentAttemptOwner()

        self.assertTrue(
            permission.has_object_permission(
                self.make_request(self.customer),
                None,
                self.attempt,
            )
        )

    def test_other_customer_attempt_rejected(self):

        permission = IsPaymentAttemptOwner()

        self.assertFalse(
            permission.has_object_permission(
                self.make_request(self.other_customer),
                None,
                self.attempt,
            )
        )

    def test_deleted_attempt_rejected(self):

        self.attempt.is_deleted = True

        permission = IsPaymentAttemptOwner()

        self.assertFalse(
            permission.has_object_permission(
                self.make_request(self.customer),
                None,
                self.attempt,
            )
        )

    def test_inactive_attempt_rejected(self):

        self.attempt.is_active = False

        permission = IsPaymentAttemptOwner()

        self.assertFalse(
            permission.has_object_permission(
                self.make_request(self.customer),
                None,
                self.attempt,
            )
        )

    # ==========================================
    # REFUND OWNERSHIP
    # ==========================================

    def test_refund_owner_allowed(self):

        permission = IsRefundOwner()

        self.assertTrue(
            permission.has_object_permission(
                self.make_request(self.customer),
                None,
                self.refund,
            )
        )

    def test_other_customer_refund_rejected(self):

        permission = IsRefundOwner()

        self.assertFalse(
            permission.has_object_permission(
                self.make_request(self.other_customer),
                None,
                self.refund,
            )
        )

    def test_deleted_refund_rejected(self):

        self.refund.is_deleted = True

        permission = IsRefundOwner()

        self.assertFalse(
            permission.has_object_permission(
                self.make_request(self.customer),
                None,
                self.refund,
            )
        )

    def test_inactive_refund_rejected(self):

        self.refund.is_active = False

        permission = IsRefundOwner()

        self.assertFalse(
            permission.has_object_permission(
                self.make_request(self.customer),
                None,
                self.refund,
            )
        )

    # ==========================================
    # TEST MODE SECURITY
    # ==========================================

    def test_test_mode_permission_allowed(self):

        permission = IsTestModePayment()

        self.assertTrue(
            permission.has_permission(
                self.make_request(self.customer),
                None,
            )
        )

    @override_settings(RAZORPAY_TEST_MODE=False)
    def test_disabled_test_mode_rejected(self):

        permission = IsTestModePayment()

        self.assertFalse(
            permission.has_permission(
                self.make_request(self.customer),
                None,
            )
        )

    @override_settings(
        PAYMENT_SECURITY={
            "ALLOW_LIVE_PAYMENTS": True,
        }
    )
    def test_live_payment_configuration_rejected(self):

        permission = IsTestModePayment()

        self.assertFalse(
            permission.has_permission(
                self.make_request(self.customer),
                None,
            )
        )

    def test_test_mode_payment_object_allowed(self):

        permission = IsTestModePayment()

        self.assertTrue(
            permission.has_object_permission(
                self.make_request(self.customer),
                None,
                self.payment,
            )
        )

    def test_live_payment_object_rejected(self):

        self.payment.is_test_mode = False

        permission = IsTestModePayment()

        self.assertFalse(
            permission.has_object_permission(
                self.make_request(self.customer),
                None,
                self.payment,
            )
        )

    # ==========================================
    # GATEWAY CONFIGURATION SECURITY
    # ==========================================

    def test_valid_gateway_configuration_allowed(self):

        permission = IsPaymentGatewayEnabled()

        self.assertTrue(
            permission.has_permission(
                self.make_request(self.customer),
                None,
            )
        )

    @override_settings(RAZORPAY_ENABLED=False)
    def test_disabled_gateway_rejected(self):

        permission = IsPaymentGatewayEnabled()

        self.assertFalse(
            permission.has_permission(
                self.make_request(self.customer),
                None,
            )
        )

    @override_settings(
        RAZORPAY_KEY_ID="rzp_live_FakeKey"
    )
    def test_live_gateway_key_rejected(self):

        permission = IsPaymentGatewayEnabled()

        self.assertFalse(
            permission.has_permission(
                self.make_request(self.customer),
                None,
            )
        )

    @override_settings(RAZORPAY_KEY_ID="")
    def test_missing_gateway_key_rejected(self):

        permission = IsPaymentGatewayEnabled()

        self.assertFalse(
            permission.has_permission(
                self.make_request(self.customer),
                None,
            )
        )

    @override_settings(RAZORPAY_KEY_SECRET="")
    def test_missing_gateway_secret_rejected(self):

        permission = IsPaymentGatewayEnabled()

        self.assertFalse(
            permission.has_permission(
                self.make_request(self.customer),
                None,
            )
        )

    @override_settings(RAZORPAY_WEBHOOK_SECRET="")
    def test_missing_webhook_secret_rejected(self):

        permission = IsPaymentGatewayEnabled()

        self.assertFalse(
            permission.has_permission(
                self.make_request(self.customer),
                None,
            )
        )

    # ==========================================
    # ADMINISTRATOR REFUND MANAGEMENT
    # ==========================================

    def test_administrator_can_manage_refunds(self):

        permission = CanManageRefund()

        self.assertTrue(
            permission.has_permission(
                self.make_request(self.administrator),
                None,
            )
        )

    def test_customer_cannot_manage_refunds(self):

        permission = CanManageRefund()

        self.assertFalse(
            permission.has_permission(
                self.make_request(self.customer),
                None,
            )
        )

    def test_anonymous_user_cannot_manage_refunds(self):

        permission = CanManageRefund()

        self.assertFalse(
            permission.has_permission(
                self.make_request(AnonymousUser()),
                None,
            )
        )

    def test_administrator_can_manage_test_refund(self):

        permission = CanManageRefund()

        self.assertTrue(
            permission.has_object_permission(
                self.make_request(self.administrator),
                None,
                self.refund,
            )
        )

    def test_administrator_cannot_manage_live_refund(self):

        self.payment.is_test_mode = False

        self.refund.payment = self.payment

        permission = CanManageRefund()

        self.assertFalse(
            permission.has_object_permission(
                self.make_request(self.administrator),
                None,
                self.refund,
            )
        )

    def test_administrator_cannot_manage_deleted_refund(self):

        self.refund.is_deleted = True

        permission = CanManageRefund()

        self.assertFalse(
            permission.has_object_permission(
                self.make_request(self.administrator),
                None,
                self.refund,
            )
        )
