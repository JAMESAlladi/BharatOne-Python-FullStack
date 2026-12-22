"""
BharatOne E-commerce API Serializers.
"""

from rest_framework import serializers

from .models import (
    Category,
    Brand,
    Product,
    ProductImage,
    Inventory,
)


# ==========================================
# CATEGORY SERIALIZER
# ==========================================

class CategorySerializer(serializers.ModelSerializer):

    parent_name = serializers.CharField(
        source="parent.name",
        read_only=True,
        default=None,
    )

    is_root_category = serializers.BooleanField(
        read_only=True,
    )

    class Meta:
        model = Category

        fields = (
            "id",
            "name",
            "slug",
            "description",
            "image",
            "parent",
            "parent_name",
            "display_order",
            "is_root_category",
            "is_active",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields


# ==========================================
# BRAND SERIALIZER
# ==========================================

class BrandSerializer(serializers.ModelSerializer):

    class Meta:
        model = Brand

        fields = (
            "id",
            "name",
            "slug",
            "description",
            "logo",
            "website",
            "country_of_origin",
            "is_featured",
            "is_active",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields

# ==========================================
# PRODUCT IMAGE SERIALIZER
# ==========================================

class ProductImageSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProductImage

        fields = (
            "id",
            "image",
            "alt_text",
            "caption",
            "is_primary",
            "display_order",
            "created_at",
        )

        read_only_fields = fields


# ==========================================
# INVENTORY SERIALIZER
# ==========================================

class InventorySerializer(serializers.ModelSerializer):

    is_in_stock = serializers.BooleanField(
        read_only=True,
    )

    is_low_stock = serializers.BooleanField(
        read_only=True,
    )

    stock_status = serializers.CharField(
        read_only=True,
    )

    class Meta:
        model = Inventory

        fields = (
            "is_in_stock",
            "is_low_stock",
            "stock_status",
        )

        read_only_fields = fields
