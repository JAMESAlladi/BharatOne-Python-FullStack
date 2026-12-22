"""
BharatOne E-commerce Administration.
"""

from django.contrib import admin

from .models import (
    Category,
    Brand,
    Product,
    ProductImage,
    Inventory,
)


# ==========================================
# BASE ADMIN PERMISSIONS
# ==========================================

class CatalogAdmin(admin.ModelAdmin):

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return False


# ==========================================
# CATEGORY ADMIN
# ==========================================

@admin.register(Category)
class CategoryAdmin(CatalogAdmin):

    list_display = (
        "name",
        "parent",
        "display_order",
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
        "slug",
        "description",
    )

    prepopulated_fields = {
        "slug": ("name",),
    }

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    ordering = ("display_order", "name")

    list_per_page = 25


# ==========================================
# BRAND ADMIN
# ==========================================

@admin.register(Brand)
class BrandAdmin(CatalogAdmin):

    list_display = (
        "name",
        "country_of_origin",
        "is_featured",
        "is_active",
        "created_at",
    )

    list_filter = (
        "is_featured",
        "is_active",
        "is_deleted",
        "country_of_origin",
    )

    search_fields = (
        "name",
        "slug",
        "country_of_origin",
    )

    prepopulated_fields = {
        "slug": ("name",),
    }

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    list_per_page = 25


# ==========================================
# PRODUCT ADMIN
# ==========================================

@admin.register(Product)
class ProductAdmin(CatalogAdmin):

    list_display = (
        "name",
        "sku",
        "category",
        "brand",
        "seller",
        "price",
        "discount_price",
        "status",
        "is_featured",
        "is_active",
    )

    list_filter = (
        "status",
        "category",
        "brand",
        "is_featured",
        "is_active",
        "is_deleted",
        "created_at",
    )

    search_fields = (
        "name",
        "sku",
        "slug",
        "description",
        "seller__username",
    )

    prepopulated_fields = {
        "slug": ("name",),
    }

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
        "selling_price",
        "discount_percentage",
    )

    autocomplete_fields = (
        "category",
        "brand",
        "seller",
    )

    list_select_related = (
        "category",
        "brand",
        "seller",
    )

    ordering = ("-created_at",)

    list_per_page = 25


# ==========================================
# PRODUCT IMAGE ADMIN
# ==========================================

@admin.register(ProductImage)
class ProductImageAdmin(CatalogAdmin):

    list_display = (
        "product",
        "is_primary",
        "display_order",
        "is_active",
        "created_at",
    )

    list_filter = (
        "is_primary",
        "is_active",
        "is_deleted",
    )

    search_fields = (
        "product__name",
        "product__sku",
        "alt_text",
    )

    autocomplete_fields = ("product",)

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    list_select_related = ("product",)

    list_per_page = 25


# ==========================================
# INVENTORY ADMIN
# ==========================================

@admin.register(Inventory)
class InventoryAdmin(CatalogAdmin):

    list_display = (
        "product",
        "quantity",
        "reserved_quantity",
        "available_quantity",
        "stock_status",
        "warehouse_location",
        "updated_at",
    )

    list_filter = (
        "is_active",
        "is_deleted",
        "warehouse_location",
    )

    search_fields = (
        "product__name",
        "product__sku",
        "warehouse_location",
    )

    autocomplete_fields = ("product",)

    readonly_fields = (
        "id",
        "available_quantity",
        "stock_status",
        "created_at",
        "updated_at",
    )

    list_select_related = ("product",)

    ordering = ("-updated_at",)

    list_per_page = 25
