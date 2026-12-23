"""
Django administration for BharatOne
Order Management and Checkout System.
"""

from django.contrib import admin

from .models import (
    ShippingAddress,
    Order,
    OrderItem,
    OrderStatusHistory,
    InventoryReservation,
)

from .inventory import InventoryReservationService


class ReadOnlyAdmin(admin.ModelAdmin):
    """
    Restrict sensitive order records to superusers.
    """

    list_per_page = 25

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


@admin.register(ShippingAddress)
class ShippingAddressAdmin(ReadOnlyAdmin):

    list_display = (
        "id",
        "user",
        "full_name",
        "city",
        "state",
        "postal_code",
        "address_type",
        "is_default",
        "is_active",
        "is_deleted",
        "created_at",
    )

    list_filter = (
        "address_type",
        "country",
        "state",
        "is_default",
        "is_active",
        "is_deleted",
    )

    search_fields = (
        "user__username",
        "full_name",
        "city",
        "postal_code",
    )

    list_select_related = ("user",)

    ordering = ("-created_at",)


@admin.register(Order)
class OrderAdmin(ReadOnlyAdmin):

    list_display = (
        "order_number",
        "user",
        "status",
        "payment_status",
        "payment_method",
        "currency",
        "total_amount",
        "created_at",
    )

    list_filter = (
        "status",
        "payment_status",
        "payment_method",
        "currency",
        "is_active",
        "is_deleted",
        "created_at",
    )

    search_fields = (
        "order_number",
        "user__username",
        "user__email",
    )

    list_select_related = (
        "user",
        "shipping_address",
    )

    ordering = ("-created_at",)

    date_hierarchy = "created_at"


@admin.register(OrderItem)
class OrderItemAdmin(ReadOnlyAdmin):

    list_display = (
        "id",
        "order",
        "product_name",
        "product_sku",
        "seller",
        "quantity",
        "original_unit_price",
        "unit_price",
        "discount_amount",
        "total_amount",
    )

    list_filter = (
        "is_active",
        "is_deleted",
        "created_at",
    )

    search_fields = (
        "order__order_number",
        "product_name",
        "product_sku",
        "seller__username",
    )

    list_select_related = (
        "order",
        "product",
        "seller",
    )

    ordering = ("-created_at",)


@admin.register(OrderStatusHistory)
class OrderStatusHistoryAdmin(ReadOnlyAdmin):

    list_display = (
        "order",
        "previous_status",
        "new_status",
        "changed_by",
        "is_customer_visible",
        "created_at",
    )

    list_filter = (
        "previous_status",
        "new_status",
        "is_customer_visible",
        "created_at",
    )

    search_fields = (
        "order__order_number",
        "changed_by__username",
        "notes",
    )

    list_select_related = (
        "order",
        "changed_by",
    )

    ordering = ("-created_at",)


@admin.register(InventoryReservation)
class InventoryReservationAdmin(ReadOnlyAdmin):

    list_display = (
        "id",
        "order",
        "product_name",
        "quantity",
        "status",
        "reserved_at",
        "expires_at",
        "confirmed_at",
        "released_at",
        "reservation_expired",
    )

    list_filter = (
        "status",
        "reserved_at",
        "expires_at",
    )

    search_fields = (
        "order__order_number",
        "order_item__product_name",
        "order_item__product_sku",
    )

    list_select_related = (
        "order",
        "order_item",
        "inventory",
    )

    ordering = ("-created_at",)

    @admin.display(description="Product")
    def product_name(self, obj):
        return obj.order_item.product_name

    @admin.display(
        boolean=True,
        description="Expired",
    )
    def reservation_expired(self, obj):
        return obj.is_expired
