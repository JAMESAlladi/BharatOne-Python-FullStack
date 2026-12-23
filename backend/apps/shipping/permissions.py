"""
Security permissions for BharatOne Shipping.
"""

from rest_framework.permissions import BasePermission
from rest_framework.throttling import UserRateThrottle

from .models import Shipment, ShipmentTrackingEvent


class IsShippingCustomer(BasePermission):
    """Allow active authenticated customers only."""

    message = "Customer access is required."

    def has_permission(self, request, view):

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and getattr(user, "role", None) == "customer"
        )


class IsShippingAdministrator(BasePermission):
    """Allow active authenticated superusers only."""

    message = "Administrator access is required."

    def has_permission(self, request, view):

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.is_superuser
        )


class IsShipmentOwner(BasePermission):
    """Protect customer-owned shipment records."""

    message = "You do not have access to this shipment."

    def has_permission(self, request, view):

        return IsShippingCustomer().has_permission(
            request,
            view,
        )

    def has_object_permission(self, request, view, obj):

        if not self.has_permission(request, view):
            return False

        if not isinstance(obj, Shipment):
            return False

        return bool(
            obj.is_active
            and not obj.is_deleted
            and obj.order.is_active
            and not obj.order.is_deleted
            and obj.order.user_id == request.user.id
        )


class IsCustomerVisibleTrackingEvent(BasePermission):
    """Protect internal shipment tracking events."""

    message = "Tracking event is not accessible."

    def has_permission(self, request, view):

        return IsShippingCustomer().has_permission(
            request,
            view,
        )

    def has_object_permission(self, request, view, obj):

        if not self.has_permission(request, view):
            return False

        if not isinstance(obj, ShipmentTrackingEvent):
            return False

        if not (
            obj.is_active
            and not obj.is_deleted
            and obj.is_customer_visible
        ):
            return False

        return IsShipmentOwner().has_object_permission(
            request,
            view,
            obj.shipment,
        )


class ShippingQuoteThrottle(UserRateThrottle):
    """Limit repeated shipping quote requests."""

    scope = "shipping_quote"

    rate = "30/min"


class ShippingTrackingThrottle(UserRateThrottle):
    """Limit repeated shipment tracking requests."""

    scope = "shipping_tracking"

    rate = "60/min"


class ShippingAdminThrottle(UserRateThrottle):
    """Limit administrator shipping operations."""

    scope = "shipping_admin"

    rate = "120/min"
