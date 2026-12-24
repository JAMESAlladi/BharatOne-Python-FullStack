"""
BharatOne Shopping Cart and Wishlist Serializers.

Handles REST API input validation and output
serialization for shopping carts and wishlists.
"""

from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field

from .models import (
    Cart,
    CartItem,
    Wishlist,
    WishlistItem,
)

from .validators import (
    MIN_CART_QUANTITY,
    MAX_CART_QUANTITY,
)


# ==========================================
# Product Summary Serializer
# ==========================================

class CartProductSerializer(serializers.Serializer):

    id = serializers.UUIDField(read_only=True)

    name = serializers.CharField(read_only=True)

    slug = serializers.CharField(read_only=True)

    sku = serializers.CharField(read_only=True)

    price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True,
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

    currency = serializers.CharField(read_only=True)


# ==========================================
# Shopping Cart Item Serializer
# ==========================================

class CartItemSerializer(serializers.ModelSerializer):

    product = CartProductSerializer(
        read_only=True,
    )

    unit_price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True,
    )

    original_unit_price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True,
    )

    subtotal = serializers.DecimalField(
        max_digits=20,
        decimal_places=2,
        read_only=True,
    )

    total_price = serializers.DecimalField(
        max_digits=20,
        decimal_places=2,
        read_only=True,
    )

    discount_amount = serializers.DecimalField(
        max_digits=20,
        decimal_places=2,
        read_only=True,
    )

    is_available = serializers.BooleanField(
        read_only=True,
    )

    class Meta:
        model = CartItem

        fields = (
            "id",
            "product",
            "quantity",
            "unit_price",
            "original_unit_price",
            "subtotal",
            "total_price",
            "discount_amount",
            "is_available",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields


# ==========================================
# Shopping Cart Serializer
# ==========================================

class CartSerializer(serializers.ModelSerializer):

    items = serializers.SerializerMethodField()

    total_items = serializers.IntegerField(
        read_only=True,
    )

    unique_items = serializers.IntegerField(
        read_only=True,
    )

    subtotal = serializers.DecimalField(
        max_digits=24,
        decimal_places=2,
        read_only=True,
    )

    total_discount = serializers.DecimalField(
        max_digits=24,
        decimal_places=2,
        read_only=True,
    )

    total_amount = serializers.DecimalField(
        max_digits=24,
        decimal_places=2,
        read_only=True,
    )

    is_empty = serializers.BooleanField(
        read_only=True,
    )

    class Meta:
        model = Cart

        fields = (
            "id",
            "currency",
            "items",
            "total_items",
            "unique_items",
            "subtotal",
            "total_discount",
            "total_amount",
            "is_empty",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields

    @extend_schema_field(CartItemSerializer(many=True))
    def get_items(self, obj):

        items = obj.items.filter(
            is_active=True,
            is_deleted=False,
        ).select_related(
            "cart",
            "product",
            "product__category",
            "product__brand",
            "product__seller",
            "product__inventory",
        )

        return CartItemSerializer(
            items,
            many=True,
            context=self.context,
        ).data


# ==========================================
# Add Product to Cart Serializer
# ==========================================

class AddCartItemSerializer(serializers.Serializer):

    product_id = serializers.UUIDField()

    quantity = serializers.IntegerField(
        min_value=MIN_CART_QUANTITY,
        max_value=MAX_CART_QUANTITY,
        default=1,
    )


# ==========================================
# Update Cart Quantity Serializer
# ==========================================

class UpdateCartItemSerializer(serializers.Serializer):

    quantity = serializers.IntegerField(
        min_value=MIN_CART_QUANTITY,
        max_value=MAX_CART_QUANTITY,
    )


# ==========================================
# Shopping Cart Summary Serializer
# ==========================================

class CartSummarySerializer(serializers.Serializer):

    cart_id = serializers.UUIDField()

    currency = serializers.CharField()

    total_items = serializers.IntegerField()

    unique_items = serializers.IntegerField()

    subtotal = serializers.DecimalField(
        max_digits=24,
        decimal_places=2,
    )

    total_discount = serializers.DecimalField(
        max_digits=24,
        decimal_places=2,
    )

    total_amount = serializers.DecimalField(
        max_digits=24,
        decimal_places=2,
    )

    is_empty = serializers.BooleanField()


# ==========================================
# Wishlist Item Serializer
# ==========================================

class WishlistItemSerializer(
    serializers.ModelSerializer
):

    product = CartProductSerializer(
        read_only=True,
    )

    current_price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True,
    )

    original_price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True,
    )

    discount_percentage = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        read_only=True,
    )

    is_on_sale = serializers.BooleanField(
        read_only=True,
    )

    is_available = serializers.BooleanField(
        read_only=True,
    )

    class Meta:
        model = WishlistItem

        fields = (
            "id",
            "product",
            "notes",
            "current_price",
            "original_price",
            "discount_percentage",
            "is_on_sale",
            "is_available",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields


# ==========================================
# Wishlist Serializer
# ==========================================

class WishlistSerializer(serializers.ModelSerializer):

    items = serializers.SerializerMethodField()

    total_items = serializers.IntegerField(
        read_only=True,
    )

    is_empty = serializers.BooleanField(
        read_only=True,
    )

    class Meta:
        model = Wishlist

        fields = (
            "id",
            "name",
            "description",
            "items",
            "total_items",
            "is_empty",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields

    @extend_schema_field(WishlistItemSerializer(many=True))
    def get_items(self, obj):

        items = obj.items.filter(
            is_active=True,
            is_deleted=False,
        ).select_related(
            "product",
            "product__category",
            "product__brand",
            "product__seller",
            "product__inventory",
        )

        return WishlistItemSerializer(
            items,
            many=True,
            context=self.context,
        ).data


# ==========================================
# Add Product to Wishlist Serializer
# ==========================================

class AddWishlistItemSerializer(
    serializers.Serializer
):

    product_id = serializers.UUIDField()

    notes = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True,
        default="",
    )


# ==========================================
# Move Wishlist Item to Cart Serializer
# ==========================================

class MoveWishlistToCartSerializer(
    serializers.Serializer
):

    quantity = serializers.IntegerField(
        min_value=MIN_CART_QUANTITY,
        max_value=MAX_CART_QUANTITY,
        default=1,
    )


# ==========================================
# Wishlist Summary Serializer
# ==========================================

class WishlistSummarySerializer(
    serializers.Serializer
):

    wishlist_id = serializers.UUIDField()

    name = serializers.CharField()

    description = serializers.CharField(
        allow_blank=True,
    )

    total_items = serializers.IntegerField()

    is_empty = serializers.BooleanField()
