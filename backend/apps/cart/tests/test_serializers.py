"""
BharatOne Shopping Cart and Wishlist Serializer Tests.
"""

import uuid

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.products.models import (
    Category,
    Brand,
    Product,
    Inventory,
)

from apps.cart.services import (
    CartService,
    WishlistService,
)

from apps.cart.serializers import (
    CartProductSerializer,
    CartSerializer,
    CartItemSerializer,
    AddCartItemSerializer,
    UpdateCartItemSerializer,
    CartSummarySerializer,
    WishlistSerializer,
    WishlistItemSerializer,
    AddWishlistItemSerializer,
    MoveWishlistToCartSerializer,
    WishlistSummarySerializer,
)


User = get_user_model()


class CartSerializerTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.customer = User.objects.create_user(
            username="serializer_customer",
            email="serializer.customer@example.com",
            password="CustomerTestPassword123!",
        )

        cls.seller = User.objects.create_user(
            username="serializer_seller",
            email="serializer.seller@example.com",
            password="SellerTestPassword123!",
        )

        cls.seller.role = "seller"
        cls.seller.save(update_fields=["role"])

        cls.category = Category.objects.create(
            name="Electronics",
            slug="electronics",
        )

        cls.brand = Brand.objects.create(
            name="Samsung",
            slug="samsung",
        )

        cls.product = Product.objects.create(
            name="Samsung Galaxy S24",
            slug="samsung-galaxy-s24",
            sku="SAM-S24-001",
            description="Premium smartphone",
            short_description="256 GB smartphone",
            category=cls.category,
            brand=cls.brand,
            seller=cls.seller,
            price=Decimal("75000.00"),
            discount_price=Decimal("60000.00"),
            currency="INR",
            status=Product.Status.PUBLISHED,
        )

        cls.inventory = Inventory.objects.create(
            product=cls.product,
            quantity=100,
            reserved_quantity=25,
            low_stock_threshold=10,
        )

        cls.cart_item = CartService.add_item(
            cls.customer,
            cls.product.id,
            2,
        )

        cls.cart = cls.cart_item.cart

        cls.wishlist_item = WishlistService.add_item(
            cls.customer,
            cls.product.id,
            "Buy later",
        )

        cls.wishlist = cls.wishlist_item.wishlist

    # ======================================
    # Product Serializer Tests
    # ======================================

    def test_product_serializer_id(self):

        data = CartProductSerializer(
            self.product
        ).data

        self.assertEqual(
            data["id"],
            str(self.product.id),
        )

    def test_product_serializer_name(self):

        data = CartProductSerializer(
            self.product
        ).data

        self.assertEqual(
            data["name"],
            "Samsung Galaxy S24",
        )

    def test_product_serializer_price(self):

        data = CartProductSerializer(
            self.product
        ).data

        self.assertEqual(
            Decimal(data["price"]),
            Decimal("75000.00"),
        )

    def test_product_serializer_selling_price(self):

        data = CartProductSerializer(
            self.product
        ).data

        self.assertEqual(
            Decimal(data["selling_price"]),
            Decimal("60000.00"),
        )

    def test_product_serializer_private_fields(self):

        data = CartProductSerializer(
            self.product
        ).data

        self.assertNotIn("seller", data)
        self.assertNotIn("warehouse_location", data)
        self.assertNotIn("reserved_quantity", data)

    # ======================================
    # Add Cart Item Serializer Tests
    # ======================================

    def test_valid_add_cart_item(self):

        serializer = AddCartItemSerializer(
            data={
                "product_id": str(self.product.id),
                "quantity": 2,
            }
        )

        self.assertTrue(serializer.is_valid())

    def test_default_cart_quantity(self):

        serializer = AddCartItemSerializer(
            data={
                "product_id": str(self.product.id),
            }
        )

        self.assertTrue(serializer.is_valid())

        self.assertEqual(
            serializer.validated_data["quantity"],
            1,
        )

    def test_missing_product_id(self):

        serializer = AddCartItemSerializer(
            data={"quantity": 2}
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("product_id", serializer.errors)

    def test_invalid_product_uuid(self):

        serializer = AddCartItemSerializer(
            data={
                "product_id": "invalid-uuid",
                "quantity": 2,
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_zero_cart_quantity(self):

        serializer = AddCartItemSerializer(
            data={
                "product_id": str(self.product.id),
                "quantity": 0,
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_negative_cart_quantity(self):

        serializer = AddCartItemSerializer(
            data={
                "product_id": str(self.product.id),
                "quantity": -5,
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_cart_quantity_above_maximum(self):

        serializer = AddCartItemSerializer(
            data={
                "product_id": str(self.product.id),
                "quantity": 101,
            }
        )

        self.assertFalse(serializer.is_valid())

    def test_cart_maximum_quantity(self):

        serializer = AddCartItemSerializer(
            data={
                "product_id": str(self.product.id),
                "quantity": 100,
            }
        )

        self.assertTrue(serializer.is_valid())

    # ======================================
    # Update Cart Item Serializer Tests
    # ======================================

    def test_valid_update_quantity(self):

        serializer = UpdateCartItemSerializer(
            data={"quantity": 5}
        )

        self.assertTrue(serializer.is_valid())

    def test_missing_update_quantity(self):

        serializer = UpdateCartItemSerializer(
            data={}
        )

        self.assertFalse(serializer.is_valid())

    def test_update_zero_quantity(self):

        serializer = UpdateCartItemSerializer(
            data={"quantity": 0}
        )

        self.assertFalse(serializer.is_valid())

    def test_update_negative_quantity(self):

        serializer = UpdateCartItemSerializer(
            data={"quantity": -1}
        )

        self.assertFalse(serializer.is_valid())

    def test_update_excessive_quantity(self):

        serializer = UpdateCartItemSerializer(
            data={"quantity": 101}
        )

        self.assertFalse(serializer.is_valid())

    # ======================================
    # Cart Item Response Tests
    # ======================================

    def test_cart_item_nested_product(self):

        data = CartItemSerializer(
            self.cart_item
        ).data

        self.assertEqual(
            data["product"]["name"],
            self.product.name,
        )

    def test_cart_item_quantity(self):

        data = CartItemSerializer(
            self.cart_item
        ).data

        self.assertEqual(data["quantity"], 2)

    def test_cart_item_total_price(self):

        data = CartItemSerializer(
            self.cart_item
        ).data

        self.assertEqual(
            Decimal(data["total_price"]),
            Decimal("120000.00"),
        )

    def test_cart_item_discount(self):

        data = CartItemSerializer(
            self.cart_item
        ).data

        self.assertEqual(
            Decimal(data["discount_amount"]),
            Decimal("30000.00"),
        )

    def test_cart_item_availability(self):

        data = CartItemSerializer(
            self.cart_item
        ).data

        self.assertTrue(data["is_available"])

    # ======================================
    # Shopping Cart Response Tests
    # ======================================

    def test_cart_serializer_items(self):

        data = CartSerializer(self.cart).data

        self.assertEqual(len(data["items"]), 1)

    def test_cart_serializer_total_items(self):

        data = CartSerializer(self.cart).data

        self.assertEqual(data["total_items"], 2)

    def test_cart_serializer_total_amount(self):

        data = CartSerializer(self.cart).data

        self.assertEqual(
            Decimal(data["total_amount"]),
            Decimal("120000.00"),
        )

    def test_cart_serializer_excludes_deleted_items(self):

        self.cart_item.soft_delete()

        data = CartSerializer(self.cart).data

        self.assertEqual(len(data["items"]), 0)
        self.assertTrue(data["is_empty"])

    def test_cart_serializer_private_fields(self):

        data = CartSerializer(self.cart).data

        self.assertNotIn("user", data)
        self.assertNotIn("email", data)
        self.assertNotIn("password", data)

    # ======================================
    # Cart Summary Serializer Tests
    # ======================================

    def test_cart_summary_serializer(self):

        summary = CartService.get_cart_summary(
            self.customer
        )

        data = CartSummarySerializer(summary).data

        self.assertEqual(data["total_items"], 2)

        self.assertEqual(
            Decimal(data["total_amount"]),
            Decimal("120000.00"),
        )

    # ======================================
    # Add Wishlist Item Serializer Tests
    # ======================================

    def test_valid_wishlist_item(self):

        serializer = AddWishlistItemSerializer(
            data={
                "product_id": str(self.product.id),
                "notes": "Buy during festival sale",
            }
        )

        self.assertTrue(serializer.is_valid())

    def test_wishlist_default_notes(self):

        serializer = AddWishlistItemSerializer(
            data={
                "product_id": str(self.product.id),
            }
        )

        self.assertTrue(serializer.is_valid())

        self.assertEqual(
            serializer.validated_data["notes"],
            "",
        )

    def test_wishlist_missing_product(self):

        serializer = AddWishlistItemSerializer(
            data={"notes": "Buy later"}
        )

        self.assertFalse(serializer.is_valid())

    def test_wishlist_invalid_uuid(self):

        serializer = AddWishlistItemSerializer(
            data={"product_id": "invalid-uuid"}
        )

        self.assertFalse(serializer.is_valid())

    def test_wishlist_notes_maximum_length(self):

        serializer = AddWishlistItemSerializer(
            data={
                "product_id": str(self.product.id),
                "notes": "A" * 500,
            }
        )

        self.assertTrue(serializer.is_valid())

    def test_wishlist_notes_excessive_length(self):

        serializer = AddWishlistItemSerializer(
            data={
                "product_id": str(self.product.id),
                "notes": "A" * 501,
            }
        )

        self.assertFalse(serializer.is_valid())

    # ======================================
    # Wishlist Item Response Tests
    # ======================================

    def test_wishlist_item_notes(self):

        data = WishlistItemSerializer(
            self.wishlist_item
        ).data

        self.assertEqual(data["notes"], "Buy later")

    def test_wishlist_item_current_price(self):

        data = WishlistItemSerializer(
            self.wishlist_item
        ).data

        self.assertEqual(
            Decimal(data["current_price"]),
            Decimal("60000.00"),
        )

    def test_wishlist_item_discount(self):

        data = WishlistItemSerializer(
            self.wishlist_item
        ).data

        self.assertEqual(
            Decimal(data["discount_percentage"]),
            Decimal("20.00"),
        )

    def test_wishlist_item_on_sale(self):

        data = WishlistItemSerializer(
            self.wishlist_item
        ).data

        self.assertTrue(data["is_on_sale"])

    def test_wishlist_item_availability(self):

        data = WishlistItemSerializer(
            self.wishlist_item
        ).data

        self.assertTrue(data["is_available"])

    # ======================================
    # Wishlist Response Tests
    # ======================================

    def test_wishlist_serializer_name(self):

        data = WishlistSerializer(
            self.wishlist
        ).data

        self.assertEqual(
            data["name"],
            "My Wishlist",
        )

    def test_wishlist_serializer_total_items(self):

        data = WishlistSerializer(
            self.wishlist
        ).data

        self.assertEqual(data["total_items"], 1)

    def test_wishlist_serializer_nested_items(self):

        data = WishlistSerializer(
            self.wishlist
        ).data

        self.assertEqual(len(data["items"]), 1)

    def test_wishlist_excludes_deleted_items(self):

        self.wishlist_item.soft_delete()

        data = WishlistSerializer(
            self.wishlist
        ).data

        self.assertEqual(len(data["items"]), 0)
        self.assertTrue(data["is_empty"])

    # ======================================
    # Move Wishlist to Cart Tests
    # ======================================

    def test_move_to_cart_valid_quantity(self):

        serializer = MoveWishlistToCartSerializer(
            data={"quantity": 3}
        )

        self.assertTrue(serializer.is_valid())

    def test_move_to_cart_default_quantity(self):

        serializer = MoveWishlistToCartSerializer(
            data={}
        )

        self.assertTrue(serializer.is_valid())

        self.assertEqual(
            serializer.validated_data["quantity"],
            1,
        )

    def test_move_to_cart_zero_quantity(self):

        serializer = MoveWishlistToCartSerializer(
            data={"quantity": 0}
        )

        self.assertFalse(serializer.is_valid())

    def test_move_to_cart_excessive_quantity(self):

        serializer = MoveWishlistToCartSerializer(
            data={"quantity": 101}
        )

        self.assertFalse(serializer.is_valid())

    # ======================================
    # Wishlist Summary Serializer Tests
    # ======================================

    def test_wishlist_summary_serializer(self):

        summary = WishlistService.get_wishlist_summary(
            self.customer
        )

        data = WishlistSummarySerializer(
            summary
        ).data

        self.assertEqual(data["total_items"], 1)
        self.assertFalse(data["is_empty"])

    # ======================================
    # Additional Security Validation Tests
    # ======================================

    def test_client_cannot_override_product_price(self):

        serializer = AddCartItemSerializer(
            data={
                "product_id": str(self.product.id),
                "quantity": 2,
                "price": "1.00",
                "selling_price": "1.00",
            }
        )

        self.assertTrue(serializer.is_valid())

        self.assertNotIn(
            "price",
            serializer.validated_data,
        )

        self.assertNotIn(
            "selling_price",
            serializer.validated_data,
        )

    def test_client_cannot_override_customer(self):

        serializer = AddCartItemSerializer(
            data={
                "product_id": str(self.product.id),
                "quantity": 2,
                "user_id": str(uuid.uuid4()),
            }
        )

        self.assertTrue(serializer.is_valid())

        self.assertNotIn(
            "user_id",
            serializer.validated_data,
        )
