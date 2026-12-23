"""
Security permissions for BharatOne Payment Management.

Provides role-based access control, payment ownership
validation and test-mode payment protection.
"""

from django.conf import settings

from rest_framework.permissions import BasePermission

from .models import (
    PaymentTransaction,
    PaymentAttempt,
    PaymentRefund,
)


class IsPaymentCustomer(BasePermission):
    """Allow authenticated and active customers only."""

    message = "Only active customer accounts are allowed."

    def has_permission(self, request, view):

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role == "customer"
        )


class IsPaymentAdministrator(BasePermission):
    """Allow authenticated and active superusers only."""

    message = "Administrator privileges are required."

    def has_permission(self, request, view):

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.is_superuser
        )


class IsPaymentOwner(BasePermission):
    """Ensure customers can access only their payments."""

    message = "You do not have access to this payment."

    def has_permission(self, request, view):

        return IsPaymentCustomer().has_permission(
            request,
            view,
        )

    def has_object_permission(self, request, view, obj):

        if not isinstance(obj, PaymentTransaction):
            return False

        return bool(
            obj.user_id == request.user.id
            and obj.order.user_id == request.user.id
            and obj.is_active
            and not obj.is_deleted
        )


class IsPaymentAttemptOwner(BasePermission):
    """Protect individual payment attempts."""

    message = "You do not have access to this payment attempt."

    def has_permission(self, request, view):

        return IsPaymentCustomer().has_permission(
            request,
            view,
        )

    def has_object_permission(self, request, view, obj):

        if not isinstance(obj, PaymentAttempt):
            return False

        return bool(
            obj.is_active
            and not obj.is_deleted
            and IsPaymentOwner().has_object_permission(
                request,
                view,
                obj.payment,
            )
        )


class IsRefundOwner(BasePermission):
    """Protect customer refund records."""

    message = "You do not have access to this refund."

    def has_permission(self, request, view):

        return IsPaymentCustomer().has_permission(
            request,
            view,
        )

    def has_object_permission(self, request, view, obj):

        if not isinstance(obj, PaymentRefund):
            return False

        return bool(
            obj.is_active
            and not obj.is_deleted
            and IsPaymentOwner().has_object_permission(
                request,
                view,
                obj.payment,
            )
        )


class IsTestModePayment(BasePermission):
    """Prevent access to live-mode payment operations."""

    message = "Only test-mode payments are supported."

    def has_permission(self, request, view):

        return bool(
            getattr(settings, "RAZORPAY_TEST_MODE", False)
            and not getattr(
                settings,
                "PAYMENT_SECURITY",
                {},
            ).get("ALLOW_LIVE_PAYMENTS", True)
        )

    def has_object_permission(self, request, view, obj):

        if isinstance(obj, PaymentTransaction):
            return obj.is_test_mode

        if isinstance(obj, (PaymentAttempt, PaymentRefund)):
            return obj.payment.is_test_mode

        return False


class IsPaymentGatewayEnabled(BasePermission):
    """Allow gateway operations only when enabled."""

    message = "Payment gateway operations are disabled."

    def has_permission(self, request, view):

        return bool(
            getattr(settings, "RAZORPAY_ENABLED", False)
            and getattr(settings, "RAZORPAY_TEST_MODE", False)
            and not getattr(
                settings,
                "PAYMENT_SECURITY",
                {},
            ).get("ALLOW_LIVE_PAYMENTS", True)
            and getattr(
                settings,
                "RAZORPAY_KEY_ID",
                "",
            ).startswith("rzp_test_")
            and getattr(settings, "RAZORPAY_KEY_SECRET", "")
            and getattr(settings, "RAZORPAY_WEBHOOK_SECRET", "")
        )


class CanManageRefund(BasePermission):
    """Restrict refund management to administrators."""

    message = "You cannot manage this refund."

    def has_permission(self, request, view):

        return (
            IsPaymentAdministrator().has_permission(
                request,
                view,
            )
            and IsTestModePayment().has_permission(
                request,
                view,
            )
        )

    def has_object_permission(self, request, view, obj):

        if isinstance(obj, PaymentTransaction):

            return bool(
                obj.is_test_mode
                and obj.is_active
                and not obj.is_deleted
            )

        if isinstance(obj, PaymentRefund):

            return bool(
                obj.is_active
                and not obj.is_deleted
                and obj.payment.is_test_mode
                and obj.payment.is_active
                and not obj.payment.is_deleted
            )

        return False
