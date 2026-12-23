"""
BharatOne Shopping Cart and Wishlist Service Tests.
"""

import uuid

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.products.models import (
    Category,
    Brand,
    Product,
    Inventory,
)

from apps.cart.models import (
    Cart,
    CartItem,
    Wishlist,
    WishlistItem,
)

from apps.cart.services import (
    CartService,
    WishlistService,
    get_product,
)


User = get_user_model()


class CartServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.customer = User.objects.create_user(
            username="service_customer",
            email="service.customer@example.com",
            password="ServiceTestPassword123!",
        )

        cls.other_customer = User.objects.create_user(
            username="other_customer",
            email="other.customer@example.com",
            password="OtherTestPassword123!",
        )

        cls.seller = User.objects.create_user(
            username="service_seller",
            email="service.seller@example.com",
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

    # ======================================
    # Product Retrieval Tests
    # ======================================

    def test_get_existing_product(self):

        product = get_product(self.product.id)

        self.assertEqual(
            product.id,
            self.product.id,
        )

    def test_get_nonexistent_product(self):

        with self.assertRaises(ValidationError):
            get_product(uuid.uuid4())

    def test_get_invalid_product_id(self):

        with self.assertRaises(ValidationError):
            get_product("invalid-uuid")

    # ======================================
    # Shopping Cart Creation Tests
    # ======================================

    def test_create_customer_cart(self):

        cart = CartService.get_or_create_cart(
            self.customer
        )

        self.assertEqual(cart.user, self.customer)
        self.assertEqual(cart.currency, "INR")

    def test_get_existing_cart(self):

        first_cart = CartService.get_or_create_cart(
            self.customer
        )

        second_cart = CartService.get_or_create_cart(
            self.customer
        )

        self.assertEqual(
            first_cart.id,
            second_cart.id,
        )

    def test_prevent_duplicate_carts(self):

        CartService.get_or_create_cart(self.customer)
        CartService.get_or_create_cart(self.customer)

        self.assertEqual(
            Cart.objects.filter(
                user=self.customer
            ).count(),
            1,
        )

    def test_restore_deleted_cart(self):

        cart = CartService.get_or_create_cart(
            self.customer
        )

        cart.soft_delete()

        restored = CartService.get_or_create_cart(
            self.customer
        )

        self.assertEqual(cart.id, restored.id)
        self.assertFalse(restored.is_deleted)
        self.assertTrue(restored.is_active)

    # ======================================
    # Add Product to Cart Tests
    # ======================================

    def test_add_product_to_cart(self):

        item = CartService.add_item(
            user=self.customer,
            product_id=self.product.id,
            quantity=2,
        )

        self.assertEqual(item.quantity, 2)
        self.assertEqual(item.product, self.product)

    def test_add_default_quantity(self):

        item = CartService.add_item(
            user=self.customer,
            product_id=self.product.id,
        )

        self.assertEqual(item.quantity, 1)

    def test_add_existing_product(self):

        first_item = CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        second_item = CartService.add_item(
            self.customer,
            self.product.id,
            3,
        )

        self.assertEqual(
            first_item.id,
            second_item.id,
        )

        self.assertEqual(
            second_item.quantity,
            5,
        )

    def test_add_zero_quantity(self):

        with self.assertRaises(ValidationError):
            CartService.add_item(
                self.customer,
                self.product.id,
                0,
            )

    def test_add_negative_quantity(self):

        with self.assertRaises(ValidationError):
            CartService.add_item(
                self.customer,
                self.product.id,
                -1,
            )

    def test_add_insufficient_stock(self):

        with self.assertRaises(ValidationError):
            CartService.add_item(
                self.customer,
                self.product.id,
                80,
            )

    def test_combined_quantity_exceeds_stock(self):

        item = CartService.add_item(
            self.customer,
            self.product.id,
            50,
        )

        with self.assertRaises(ValidationError):
            CartService.add_item(
                self.customer,
                self.product.id,
                30,
            )

        item.refresh_from_db()

        self.assertEqual(item.quantity, 50)

    def test_add_inactive_product(self):

        self.product.is_active = False
        self.product.save(update_fields=["is_active"])

        with self.assertRaises(ValidationError):
            CartService.add_item(
                self.customer,
                self.product.id,
                1,
            )

    def test_add_deleted_product(self):

        self.product.soft_delete()

        with self.assertRaises(ValidationError):
            CartService.add_item(
                self.customer,
                self.product.id,
                1,
            )

    def test_restore_removed_cart_item(self):

        item = CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        CartService.remove_item(
            self.customer,
            item.id,
        )

        restored = CartService.add_item(
            self.customer,
            self.product.id,
            3,
        )

        self.assertEqual(item.id, restored.id)
        self.assertFalse(restored.is_deleted)
        self.assertEqual(restored.quantity, 3)

    # ======================================
    # Update Shopping Cart Tests
    # ======================================

    def test_update_cart_quantity(self):

        item = CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        updated = CartService.update_quantity(
            self.customer,
            item.id,
            5,
        )

        self.assertEqual(updated.quantity, 5)

    def test_update_invalid_quantity(self):

        item = CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        with self.assertRaises(ValidationError):
            CartService.update_quantity(
                self.customer,
                item.id,
                0,
            )

    def test_update_quantity_above_stock(self):

        item = CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        with self.assertRaises(ValidationError):
            CartService.update_quantity(
                self.customer,
                item.id,
                90,
            )

        item.refresh_from_db()

        self.assertEqual(item.quantity, 2)

    def test_update_nonexistent_cart_item(self):

        with self.assertRaises(ValidationError):
            CartService.update_quantity(
                self.customer,
                uuid.uuid4(),
                2,
            )

    def test_update_other_customer_item(self):

        item = CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        with self.assertRaises(ValidationError):
            CartService.update_quantity(
                self.other_customer,
                item.id,
                5,
            )

        item.refresh_from_db()

        self.assertEqual(item.quantity, 2)

    # ======================================
    # Remove and Clear Cart Tests
    # ======================================

    def test_remove_cart_item(self):

        item = CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        result = CartService.remove_item(
            self.customer,
            item.id,
        )

        item.refresh_from_db()

        self.assertTrue(result)
        self.assertTrue(item.is_deleted)

    def test_remove_other_customer_item(self):

        item = CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        with self.assertRaises(ValidationError):
            CartService.remove_item(
                self.other_customer,
                item.id,
            )

        item.refresh_from_db()

        self.assertFalse(item.is_deleted)

    def test_remove_nonexistent_cart_item(self):

        with self.assertRaises(ValidationError):
            CartService.remove_item(
                self.customer,
                uuid.uuid4(),
            )

    def test_clear_cart(self):

        CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        removed_count = CartService.clear_cart(
            self.customer
        )

        cart = CartService.get_or_create_cart(
            self.customer
        )

        self.assertEqual(removed_count, 1)
        self.assertTrue(cart.is_empty)

    def test_clear_empty_cart(self):

        removed_count = CartService.clear_cart(
            self.customer
        )

        self.assertEqual(removed_count, 0)

    # ======================================
    # Shopping Cart Summary Tests
    # ======================================

    def test_empty_cart_summary(self):

        summary = CartService.get_cart_summary(
            self.customer
        )

        self.assertEqual(summary["total_items"], 0)
        self.assertTrue(summary["is_empty"])

    def test_cart_summary_calculations(self):

        CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        summary = CartService.get_cart_summary(
            self.customer
        )

        self.assertEqual(summary["total_items"], 2)
        self.assertEqual(summary["unique_items"], 1)

        self.assertEqual(
            summary["subtotal"],
            Decimal("150000.00"),
        )

        self.assertEqual(
            summary["total_discount"],
            Decimal("30000.00"),
        )

        self.assertEqual(
            summary["total_amount"],
            Decimal("120000.00"),
        )

    # ======================================
    # Wishlist Creation Tests
    # ======================================

    def test_create_wishlist(self):

        wishlist = (
            WishlistService.get_or_create_wishlist(
                self.customer
            )
        )

        self.assertEqual(
            wishlist.user,
            self.customer,
        )

        self.assertEqual(
            wishlist.name,
            "My Wishlist",
        )

    def test_get_existing_wishlist(self):

        first = WishlistService.get_or_create_wishlist(
            self.customer
        )

        second = WishlistService.get_or_create_wishlist(
            self.customer
        )

        self.assertEqual(first.id, second.id)

    def test_prevent_duplicate_wishlists(self):

        WishlistService.get_or_create_wishlist(
            self.customer
        )

        WishlistService.get_or_create_wishlist(
            self.customer
        )

        self.assertEqual(
            Wishlist.objects.filter(
                user=self.customer
            ).count(),
            1,
        )

    def test_restore_deleted_wishlist(self):

        wishlist = (
            WishlistService.get_or_create_wishlist(
                self.customer
            )
        )

        wishlist.soft_delete()

        restored = (
            WishlistService.get_or_create_wishlist(
                self.customer
            )
        )

        self.assertEqual(wishlist.id, restored.id)
        self.assertFalse(restored.is_deleted)

    # ======================================
    # Add Wishlist Item Tests
    # ======================================

    def test_add_product_to_wishlist(self):

        item = WishlistService.add_item(
            self.customer,
            self.product.id,
            "Buy later",
        )

        self.assertEqual(item.product, self.product)
        self.assertEqual(item.notes, "Buy later")

    def test_add_duplicate_wishlist_product(self):

        first = WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        second = WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        self.assertEqual(first.id, second.id)

        self.assertEqual(
            WishlistItem.objects.filter(
                wishlist__user=self.customer,
                product=self.product,
            ).count(),
            1,
        )

    def test_update_wishlist_notes(self):

        WishlistService.add_item(
            self.customer,
            self.product.id,
            "Old notes",
        )

        item = WishlistService.add_item(
            self.customer,
            self.product.id,
            "Updated notes",
        )

        self.assertEqual(
            item.notes,
            "Updated notes",
        )

    def test_invalid_wishlist_notes_length(self):

        with self.assertRaises(ValidationError):
            WishlistService.add_item(
                self.customer,
                self.product.id,
                "A" * 501,
            )

    def test_invalid_wishlist_notes_type(self):

        with self.assertRaises(ValidationError):
            WishlistService.add_item(
                self.customer,
                self.product.id,
                123,
            )

    def test_add_out_of_stock_to_wishlist(self):

        self.inventory.quantity = 25

        self.inventory.save(
            update_fields=["quantity"]
        )

        item = WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        self.assertIsNotNone(item.id)
        self.assertFalse(item.is_available)

    def test_add_inactive_product_to_wishlist(self):

        self.product.is_active = False
        self.product.save(update_fields=["is_active"])

        with self.assertRaises(ValidationError):
            WishlistService.add_item(
                self.customer,
                self.product.id,
            )

    # ======================================
    # Remove and Clear Wishlist Tests
    # ======================================

    def test_remove_wishlist_item(self):

        item = WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        WishlistService.remove_item(
            self.customer,
            item.id,
        )

        item.refresh_from_db()

        self.assertTrue(item.is_deleted)

    def test_remove_other_customer_wishlist_item(self):

        item = WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        with self.assertRaises(ValidationError):
            WishlistService.remove_item(
                self.other_customer,
                item.id,
            )

        item.refresh_from_db()

        self.assertFalse(item.is_deleted)

    def test_clear_wishlist(self):

        WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        removed_count = WishlistService.clear_wishlist(
            self.customer
        )

        self.assertEqual(removed_count, 1)

    def test_clear_empty_wishlist(self):

        removed_count = WishlistService.clear_wishlist(
            self.customer
        )

        self.assertEqual(removed_count, 0)

    # ======================================
    # Move Wishlist Item to Cart Tests
    # ======================================

    def test_move_wishlist_item_to_cart(self):

        item = WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        cart_item = WishlistService.move_to_cart(
            self.customer,
            item.id,
            2,
        )

        item.refresh_from_db()

        self.assertEqual(cart_item.quantity, 2)
        self.assertEqual(cart_item.product, self.product)
        self.assertTrue(item.is_deleted)

    def test_move_existing_cart_product(self):

        CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        item = WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        cart_item = WishlistService.move_to_cart(
            self.customer,
            item.id,
            3,
        )

        self.assertEqual(cart_item.quantity, 5)

    def test_move_wishlist_item_insufficient_stock(self):

        item = WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        with self.assertRaises(ValidationError):
            WishlistService.move_to_cart(
                self.customer,
                item.id,
                90,
            )

        item.refresh_from_db()

        self.assertFalse(item.is_deleted)

        self.assertFalse(
            CartItem.objects.filter(
                cart__user=self.customer,
                product=self.product,
                is_deleted=False,
            ).exists()
        )

    def test_move_other_customer_wishlist_item(self):

        item = WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        with self.assertRaises(ValidationError):
            WishlistService.move_to_cart(
                self.other_customer,
                item.id,
                1,
            )

        item.refresh_from_db()

        self.assertFalse(item.is_deleted)

    def test_move_invalid_quantity(self):

        item = WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        with self.assertRaises(ValidationError):
            WishlistService.move_to_cart(
                self.customer,
                item.id,
                0,
            )

    # ======================================
    # Wishlist Summary Tests
    # ======================================

    def test_empty_wishlist_summary(self):

        summary = WishlistService.get_wishlist_summary(
            self.customer
        )

        self.assertEqual(summary["total_items"], 0)
        self.assertTrue(summary["is_empty"])

    def test_wishlist_summary_with_items(self):

        WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        summary = WishlistService.get_wishlist_summary(
            self.customer
        )

        self.assertEqual(summary["total_items"], 1)
        self.assertFalse(summary["is_empty"])
