"""
Security and ownership permissions for
BharatOne Order Management System.
"""

from rest_framework.permissions import BasePermission

from .models import ShippingAddress, Order


class IsCustomer(BasePermission):
    """
    Allow only active and authenticated customers.
    """

    message = "Only active customers can access this resource."

    def has_permission(self, request, view):

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role == "customer"
        )


class IsOrderAdministrator(BasePermission):
    """
    Allow only active superusers.
    """

    message = "Administrator access is required."

    def has_permission(self, request, view):

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.is_superuser
        )


class IsShippingAddressOwner(IsCustomer):
    """
    Allow customers to access only their own addresses.
    """

    message = "You cannot access this shipping address."

    def has_object_permission(self, request, view, obj):

        return bool(
            self.has_permission(request, view)
            and isinstance(obj, ShippingAddress)
            and obj.user_id == request.user.pk
            and obj.is_active
            and not obj.is_deleted
        )


class IsOrderOwner(IsCustomer):
    """
    Allow customers to access only their own orders.
    """

    message = "You cannot access this order."

    def has_object_permission(self, request, view, obj):

        return bool(
            self.has_permission(request, view)
            and isinstance(obj, Order)
            and obj.user_id == request.user.pk
            and obj.is_active
            and not obj.is_deleted
        )


class CanCancelOrder(IsOrderOwner):
    """
    Allow customers to cancel eligible unpaid orders.
    """

    message = "This order cannot be cancelled."

    def has_object_permission(self, request, view, obj):

        if not super().has_object_permission(
            request, view, obj
        ):
            return False

        return bool(
            obj.can_cancel
            and obj.payment_status not in (
                Order.PaymentStatus.PAID,
                Order.PaymentStatus.PARTIALLY_REFUNDED,
            )
        )


class CanManageOrder(IsOrderAdministrator):
    """
    Allow administrators to manage active orders.
    """

    message = "You cannot manage this order."

    def has_object_permission(self, request, view, obj):

        return bool(
            self.has_permission(request, view)
            and isinstance(obj, Order)
            and obj.is_active
            and not obj.is_deleted
        )
