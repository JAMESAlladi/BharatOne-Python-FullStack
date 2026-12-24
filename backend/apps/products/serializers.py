"""
BharatOne E-commerce API Serializers.
"""

from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field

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
# ==========================================
# PRODUCT LIST SERIALIZER
# ==========================================

class ProductListSerializer(serializers.ModelSerializer):

    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
    )

    brand_name = serializers.CharField(
        source="brand.name",
        read_only=True,
        default=None,
    )

    selling_price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True,
    )

    discount_percentage = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        read_only=True,
    )

    primary_image = serializers.SerializerMethodField()

    inventory = serializers.SerializerMethodField()

    class Meta:
        model = Product

        fields = (
            "id",
            "name",
            "slug",
            "sku",
            "short_description",
            "category_name",
            "brand_name",
            "price",
            "discount_price",
            "selling_price",
            "discount_percentage",
            "currency",
            "primary_image",
            "inventory",
            "is_featured",
            "created_at",
        )

        read_only_fields = fields

    @extend_schema_field(ProductImageSerializer(allow_null=True))
    def get_primary_image(self, obj):

        image = obj.images.filter(
            is_primary=True,
            is_active=True,
            is_deleted=False,
        ).first()

        if image is None:
            return None

        return ProductImageSerializer(
            image,
            context=self.context,
        ).data

    @extend_schema_field(InventorySerializer())
    def get_inventory(self, obj):

        inventory = getattr(obj, "inventory", None)

        if (
            inventory is None
            or not inventory.is_active
            or inventory.is_deleted
        ):
            return {
                "is_in_stock": False,
                "is_low_stock": True,
                "stock_status": "out_of_stock",
            }

        return InventorySerializer(
            inventory,
            context=self.context,
        ).data
# ==========================================
# PRODUCT DETAIL SERIALIZER
# ==========================================

class ProductDetailSerializer(ProductListSerializer):

    category = CategorySerializer(
        read_only=True,
    )

    brand = BrandSerializer(
        read_only=True,
    )

    images = serializers.SerializerMethodField()

    class Meta(ProductListSerializer.Meta):

        fields = ProductListSerializer.Meta.fields + (
            "description",
            "category",
            "brand",
            "images",
            "specifications",
            "updated_at",
        )

        read_only_fields = fields

    @extend_schema_field(ProductImageSerializer(many=True))
    def get_images(self, obj):

        images = obj.images.filter(
            is_active=True,
            is_deleted=False,
        ).order_by(
            "-is_primary",
            "display_order",
            "created_at",
        )

        return ProductImageSerializer(
            images,
            many=True,
            context=self.context,
        ).data
