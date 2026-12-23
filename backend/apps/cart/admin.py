"""
BharatOne Shopping Cart and Wishlist Admin Configuration.
"""

from django.contrib import admin

from .models import (
    Cart,
    CartItem,
    Wishlist,
    WishlistItem,
)


# ==========================================
# Shared Read-Only Admin Configuration
# ==========================================

class ReadOnlyAdmin(admin.ModelAdmin):

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# ==========================================
# Shopping Cart Admin
# ==========================================

@admin.register(Cart)
class CartAdmin(ReadOnlyAdmin):

    list_display = (
        "id",
        "user",
        "currency",
        "display_total_items",
        "display_total_amount",
        "is_active",
        "is_deleted",
        "created_at",
    )

    list_filter = (
        "currency",
        "is_active",
        "is_deleted",
        "created_at",
    )

    search_fields = (
        "user__username",
        "user__email",
    )

    list_select_related = ("user",)

    ordering = ("-created_at",)

    list_per_page = 25

    @admin.display(description="Total Items")
    def display_total_items(self, obj):
        return obj.total_items

    @admin.display(description="Total Amount")
    def display_total_amount(self, obj):
        return f"{obj.currency} {obj.total_amount}"


# ==========================================
# Shopping Cart Item Admin
# ==========================================

@admin.register(CartItem)
class CartItemAdmin(ReadOnlyAdmin):

    list_display = (
        "id",
        "display_customer",
        "product",
        "quantity",
        "display_unit_price",
        "display_total_price",
        "display_availability",
        "is_active",
        "is_deleted",
    )

    list_filter = (
        "is_active",
        "is_deleted",
        "created_at",
    )

    search_fields = (
        "cart__user__username",
        "cart__user__email",
        "product__name",
        "product__sku",
    )

    list_select_related = (
        "cart",
        "cart__user",
        "product",
        "product__category",
        "product__brand",
        "product__seller",
        "product__inventory",
    )

    ordering = ("-created_at",)

    list_per_page = 25

    @admin.display(description="Customer")
    def display_customer(self, obj):
        return obj.cart.user.username

    @admin.display(description="Unit Price")
    def display_unit_price(self, obj):
        return obj.unit_price

    @admin.display(description="Total Price")
    def display_total_price(self, obj):
        return obj.total_price

    @admin.display(
        description="Available",
        boolean=True,
    )
    def display_availability(self, obj):
        return obj.is_available


# ==========================================
# Wishlist Admin
# ==========================================

@admin.register(Wishlist)
class WishlistAdmin(ReadOnlyAdmin):

    list_display = (
        "id",
        "user",
        "name",
        "display_total_items",
        "is_active",
        "is_deleted",
        "created_at",
    )

    list_filter = (
        "is_active",
        "is_deleted",
        "created_at",
    )

    search_fields = (
        "name",
        "user__username",
        "user__email",
    )

    list_select_related = ("user",)

    ordering = ("-created_at",)

    list_per_page = 25

    @admin.display(description="Saved Products")
    def display_total_items(self, obj):
        return obj.total_items


# ==========================================
# Wishlist Item Admin
# ==========================================

@admin.register(WishlistItem)
class WishlistItemAdmin(ReadOnlyAdmin):

    list_display = (
        "id",
        "display_customer",
        "product",
        "display_current_price",
        "display_discount",
        "display_on_sale",
        "display_availability",
        "is_active",
        "is_deleted",
    )

    list_filter = (
        "is_active",
        "is_deleted",
        "created_at",
    )

    search_fields = (
        "wishlist__user__username",
        "wishlist__user__email",
        "product__name",
        "product__sku",
    )

    list_select_related = (
        "wishlist",
        "wishlist__user",
        "product",
        "product__category",
        "product__brand",
        "product__seller",
        "product__inventory",
    )

    ordering = ("-created_at",)

    list_per_page = 25

    @admin.display(description="Customer")
    def display_customer(self, obj):
        return obj.wishlist.user.username

    @admin.display(description="Current Price")
    def display_current_price(self, obj):
        return obj.current_price

    @admin.display(description="Discount %")
    def display_discount(self, obj):
        return obj.discount_percentage

    @admin.display(
        description="On Sale",
        boolean=True,
    )
    def display_on_sale(self, obj):
        return obj.is_on_sale

    @admin.display(
        description="Available",
        boolean=True,
    )
    def display_availability(self, obj):
        return obj.is_available
