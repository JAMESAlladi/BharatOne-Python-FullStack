"""
BharatOne Shopping Cart and Wishlist Model Tests.
"""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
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


User = get_user_model()


class CartModelTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.customer = User.objects.create_user(
            username="cart_customer",
            email="cart.customer@example.com",
            password="CartTestPassword123!",
        )

        cls.seller = User.objects.create_user(
            username="cart_seller",
            email="cart.seller@example.com",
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

        cls.cart = Cart.objects.create(
            user=cls.customer,
            currency="INR",
        )

        cls.cart_item = CartItem.objects.create(
            cart=cls.cart,
            product=cls.product,
            quantity=2,
        )

        cls.wishlist = Wishlist.objects.create(
            user=cls.customer,
            name="My Wishlist",
        )

        cls.wishlist_item = WishlistItem.objects.create(
            wishlist=cls.wishlist,
            product=cls.product,
            notes="Buy during festival sale",
        )

    # ======================================
    # Shopping Cart Model Tests
    # ======================================

    def test_cart_creation(self):
        self.assertIsNotNone(self.cart.id)
        self.assertEqual(
            self.cart.user,
            self.customer,
        )

    def test_cart_currency(self):
        self.assertEqual(self.cart.currency, "INR")

    def test_cart_string_representation(self):
        self.assertIn(
            self.customer.username,
            str(self.cart),
        )

    def test_cart_total_items(self):
        self.assertEqual(self.cart.total_items, 2)

    def test_cart_unique_items(self):
        self.assertEqual(self.cart.unique_items, 1)

    def test_cart_subtotal(self):
        self.assertEqual(
            self.cart.subtotal,
            Decimal("150000.00"),
        )

    def test_cart_total_amount(self):
        self.assertEqual(
            self.cart.total_amount,
            Decimal("120000.00"),
        )

    def test_cart_total_discount(self):
        self.assertEqual(
            self.cart.total_discount,
            Decimal("30000.00"),
        )

    def test_cart_is_not_empty(self):
        self.assertFalse(self.cart.is_empty)

    def test_cart_unique_customer(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Cart.objects.create(
                    user=self.customer,
                )

    # ======================================
    # Shopping Cart Item Model Tests
    # ======================================

    def test_cart_item_creation(self):
        self.assertIsNotNone(self.cart_item.id)

    def test_cart_item_quantity(self):
        self.assertEqual(
            self.cart_item.quantity,
            2,
        )

    def test_cart_item_product(self):
        self.assertEqual(
            self.cart_item.product,
            self.product,
        )

    def test_cart_item_unit_price(self):
        self.assertEqual(
            self.cart_item.unit_price,
            Decimal("60000.00"),
        )

    def test_cart_item_original_unit_price(self):
        self.assertEqual(
            self.cart_item.original_unit_price,
            Decimal("75000.00"),
        )

    def test_cart_item_subtotal(self):
        self.assertEqual(
            self.cart_item.subtotal,
            Decimal("150000.00"),
        )

    def test_cart_item_total_price(self):
        self.assertEqual(
            self.cart_item.total_price,
            Decimal("120000.00"),
        )

    def test_cart_item_discount_amount(self):
        self.assertEqual(
            self.cart_item.discount_amount,
            Decimal("30000.00"),
        )

    def test_cart_item_available_quantity(self):
        self.assertEqual(
            self.cart_item.available_quantity,
            75,
        )

    def test_cart_item_is_available(self):
        self.assertTrue(
            self.cart_item.is_available
        )

    def test_cart_item_insufficient_stock(self):
        self.cart_item.quantity = 80

        self.assertFalse(
            self.cart_item.is_available
        )

    def test_cart_item_unique_product(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                CartItem.objects.create(
                    cart=self.cart,
                    product=self.product,
                    quantity=1,
                )

    def test_cart_item_zero_quantity(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                CartItem.objects.filter(
                    pk=self.cart_item.pk
                ).update(quantity=0)

    def test_cart_item_soft_delete(self):
        self.cart_item.soft_delete()

        self.assertTrue(
            self.cart_item.is_deleted
        )

        self.assertIsNotNone(
            self.cart_item.deleted_at
        )

        self.assertTrue(self.cart.is_empty)

        self.assertEqual(
            self.cart.total_items,
            0,
        )

    def test_cart_item_restore(self):
        self.cart_item.soft_delete()
        self.cart_item.restore()

        self.assertFalse(
            self.cart_item.is_deleted
        )

        self.assertIsNone(
            self.cart_item.deleted_at
        )

        self.assertEqual(
            self.cart.total_items,
            2,
        )

    # ======================================
    # Wishlist Model Tests
    # ======================================

    def test_wishlist_creation(self):
        self.assertIsNotNone(self.wishlist.id)

        self.assertEqual(
            self.wishlist.user,
            self.customer,
        )

    def test_wishlist_name(self):
        self.assertEqual(
            self.wishlist.name,
            "My Wishlist",
        )

    def test_wishlist_total_items(self):
        self.assertEqual(
            self.wishlist.total_items,
            1,
        )

    def test_wishlist_is_not_empty(self):
        self.assertFalse(
            self.wishlist.is_empty
        )

    def test_wishlist_unique_customer(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Wishlist.objects.create(
                    user=self.customer,
                )

    # ======================================
    # Wishlist Item Model Tests
    # ======================================

    def test_wishlist_item_creation(self):
        self.assertIsNotNone(
            self.wishlist_item.id
        )

    def test_wishlist_item_notes(self):
        self.assertEqual(
            self.wishlist_item.notes,
            "Buy during festival sale",
        )

    def test_wishlist_item_current_price(self):
        self.assertEqual(
            self.wishlist_item.current_price,
            Decimal("60000.00"),
        )

    def test_wishlist_item_original_price(self):
        self.assertEqual(
            self.wishlist_item.original_price,
            Decimal("75000.00"),
        )

    def test_wishlist_item_discount_percentage(self):
        self.assertEqual(
            self.wishlist_item.discount_percentage,
            Decimal("20.00"),
        )

    def test_wishlist_item_is_on_sale(self):
        self.assertTrue(
            self.wishlist_item.is_on_sale
        )

    def test_wishlist_item_is_available(self):
        self.assertTrue(
            self.wishlist_item.is_available
        )

    def test_wishlist_item_unique_product(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                WishlistItem.objects.create(
                    wishlist=self.wishlist,
                    product=self.product,
                )

    def test_wishlist_item_soft_delete(self):
        self.wishlist_item.soft_delete()

        self.assertTrue(
            self.wishlist_item.is_deleted
        )

        self.assertEqual(
            self.wishlist.total_items,
            0,
        )

        self.assertTrue(
            self.wishlist.is_empty
        )

    def test_wishlist_item_restore(self):
        self.wishlist_item.soft_delete()
        self.wishlist_item.restore()

        self.assertFalse(
            self.wishlist_item.is_deleted
        )

        self.assertEqual(
            self.wishlist.total_items,
            1,
        )
