"""
Django administration for BharatOne Shipping.
"""

from django.contrib import admin

from .models import (
    DeliveryPartner,
    ShippingZone,
    Shipment,
    ShipmentTrackingEvent,
    DeliveryAssignment,
)


class ShippingReadOnlyAdmin(admin.ModelAdmin):
    """Restrict shipping administration to superusers."""

    actions = None

    list_per_page = 25

    def has_module_permission(self, request):
        return (
            request.user.is_active
            and request.user.is_superuser
        )

    def has_view_permission(self, request, obj=None):
        return (
            request.user.is_active
            and request.user.is_superuser
        )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(DeliveryPartner)
class DeliveryPartnerAdmin(ShippingReadOnlyAdmin):
    """Monitor registered delivery partners."""

    list_display = (
        "name",
        "code",
        "partner_type",
        "supports_standard",
        "supports_express",
        "supports_same_day",
        "supports_cod",
        "is_available",
        "is_active",
    )

    list_filter = (
        "partner_type",
        "supports_standard",
        "supports_express",
        "supports_same_day",
        "supports_cod",
        "is_available",
        "is_active",
        "is_deleted",
    )

    search_fields = (
        "name",
        "code",
        "email",
        "phone_number",
    )

    ordering = ("name",)


@admin.register(ShippingZone)
class ShippingZoneAdmin(ShippingReadOnlyAdmin):
    """Monitor geographical shipping regions."""

    list_display = (
        "name",
        "state",
        "city",
        "postal_code_prefix",
        "standard_shipping_charge",
        "express_shipping_charge",
        "free_shipping_threshold",
        "is_active",
    )

    list_filter = (
        "country",
        "state",
        "supports_standard",
        "supports_express",
        "supports_same_day",
        "supports_cod",
        "is_active",
        "is_deleted",
    )

    search_fields = (
        "name",
        "code",
        "state",
        "city",
        "postal_code_prefix",
    )

    ordering = ("state", "city", "name")


@admin.register(Shipment)
class ShipmentAdmin(ShippingReadOnlyAdmin):
    """Monitor order shipments."""

    list_display = (
        "tracking_number",
        "order",
        "delivery_partner",
        "shipping_zone",
        "shipping_type",
        "status",
        "shipping_charge",
        "estimated_delivery_date",
        "delivery_attempts",
        "delayed",
        "created_at",
    )

    list_filter = (
        "status",
        "shipping_type",
        "delivery_partner",
        "shipping_zone",
        "currency",
        "is_active",
        "is_deleted",
    )

    search_fields = (
        "tracking_number",
        "external_tracking_number",
        "order__order_number",
        "order__user__username",
        "delivery_partner__name",
    )

    list_select_related = (
        "order",
        "delivery_partner",
        "shipping_zone",
    )

    date_hierarchy = "created_at"

    ordering = ("-created_at",)

    @admin.display(
        boolean=True,
        description="Delayed",
    )
    def delayed(self, obj):
        return obj.is_delayed


@admin.register(ShipmentTrackingEvent)
class ShipmentTrackingEventAdmin(ShippingReadOnlyAdmin):
    """Monitor shipment tracking history."""

    list_display = (
        "shipment",
        "event_type",
        "previous_status",
        "current_status",
        "event_source",
        "city",
        "is_customer_visible",
        "event_timestamp",
    )

    list_filter = (
        "event_type",
        "event_source",
        "current_status",
        "is_customer_visible",
        "is_active",
        "is_deleted",
    )

    search_fields = (
        "shipment__tracking_number",
        "title",
        "location",
        "city",
        "state",
        "external_event_id",
    )

    list_select_related = (
        "shipment",
        "recorded_by",
    )

    date_hierarchy = "event_timestamp"

    ordering = ("-event_timestamp",)


@admin.register(DeliveryAssignment)
class DeliveryAssignmentAdmin(ShippingReadOnlyAdmin):
    """Monitor delivery partner assignments."""

    list_display = (
        "assignment_reference",
        "shipment",
        "delivery_partner",
        "agent_name",
        "status",
        "assigned_at",
        "completed_at",
        "ongoing",
    )

    list_filter = (
        "status",
        "delivery_partner",
        "is_active",
        "is_deleted",
    )

    search_fields = (
        "assignment_reference",
        "shipment__tracking_number",
        "delivery_partner__name",
        "agent_name",
        "vehicle_number",
        "external_assignment_id",
    )

    list_select_related = (
        "shipment",
        "delivery_partner",
        "assigned_by",
    )

    date_hierarchy = "assigned_at"

    ordering = ("-assigned_at",)

    @admin.display(
        boolean=True,
        description="Ongoing",
    )
    def ongoing(self, obj):
        return obj.is_ongoing
