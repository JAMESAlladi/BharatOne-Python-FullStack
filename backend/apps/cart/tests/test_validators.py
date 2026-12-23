"""
BharatOne Shopping Cart Business Validator Tests.
"""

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

from apps.cart.validators import (
    validate_quantity,
    validate_product_availability,
    get_available_stock,
    validate_stock,
    validate_currency,
    validate_product_price,
    validate_cart_item,
)


User = get_user_model()


class CartValidatorTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.seller = User.objects.create_user(
            username="validator_seller",
            email="validator.seller@example.com",
            password="ValidatorTestPassword123!",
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
    # Quantity Validation Tests
    # ======================================

    def test_valid_minimum_quantity(self):
        self.assertEqual(
            validate_quantity(1),
            1,
        )

    def test_valid_maximum_quantity(self):
        self.assertEqual(
            validate_quantity(100),
            100,
        )

    def test_valid_normal_quantity(self):
        self.assertEqual(
            validate_quantity(5),
            5,
        )

    def test_zero_quantity(self):
        with self.assertRaises(ValidationError):
            validate_quantity(0)

    def test_negative_quantity(self):
        with self.assertRaises(ValidationError):
            validate_quantity(-5)

    def test_quantity_above_maximum(self):
        with self.assertRaises(ValidationError):
            validate_quantity(101)

    def test_string_quantity(self):
        with self.assertRaises(ValidationError):
            validate_quantity("5")

    def test_decimal_quantity(self):
        with self.assertRaises(ValidationError):
            validate_quantity(2.5)

    def test_boolean_quantity(self):
        with self.assertRaises(ValidationError):
            validate_quantity(True)

    def test_none_quantity(self):
        with self.assertRaises(ValidationError):
            validate_quantity(None)

    # ======================================
    # Product Availability Tests
    # ======================================

    def test_available_product(self):
        self.assertEqual(
            validate_product_availability(
                self.product
            ),
            self.product,
        )

    def test_inactive_product(self):
        self.product.is_active = False

        with self.assertRaises(ValidationError):
            validate_product_availability(
                self.product
            )

    def test_deleted_product(self):
        self.product.is_deleted = True

        with self.assertRaises(ValidationError):
            validate_product_availability(
                self.product
            )

    def test_unpublished_product(self):
        self.product.status = "draft"

        with self.assertRaises(ValidationError):
            validate_product_availability(
                self.product
            )

    def test_inactive_category(self):
        self.product.category.is_active = False

        with self.assertRaises(ValidationError):
            validate_product_availability(
                self.product
            )

    def test_deleted_category(self):
        self.product.category.is_deleted = True

        with self.assertRaises(ValidationError):
            validate_product_availability(
                self.product
            )

    def test_inactive_brand(self):
        self.product.brand.is_active = False

        with self.assertRaises(ValidationError):
            validate_product_availability(
                self.product
            )

    def test_deleted_brand(self):
        self.product.brand.is_deleted = True

        with self.assertRaises(ValidationError):
            validate_product_availability(
                self.product
            )

    def test_inactive_seller(self):
        self.product.seller.is_active = False

        with self.assertRaises(ValidationError):
            validate_product_availability(
                self.product
            )

    def test_invalid_seller_role(self):
        self.product.seller.role = "customer"

        with self.assertRaises(ValidationError):
            validate_product_availability(
                self.product
            )

    # ======================================
    # Inventory and Stock Tests
    # ======================================

    def test_available_stock_calculation(self):
        self.assertEqual(
            get_available_stock(self.product),
            75,
        )

    def test_valid_stock_quantity(self):
        self.assertTrue(
            validate_stock(
                self.product,
                5,
            )
        )

    def test_exact_available_stock(self):
        self.assertTrue(
            validate_stock(
                self.product,
                75,
            )
        )

    def test_insufficient_stock(self):
        with self.assertRaises(ValidationError):
            validate_stock(
                self.product,
                76,
            )

    def test_out_of_stock(self):
        self.product.inventory.quantity = 25
        self.product.inventory.reserved_quantity = 25

        with self.assertRaises(ValidationError):
            validate_stock(
                self.product,
                1,
            )

    def test_inactive_inventory(self):
        self.product.inventory.is_active = False

        self.assertEqual(
            get_available_stock(self.product),
            0,
        )

    def test_deleted_inventory(self):
        self.product.inventory.is_deleted = True

        self.assertEqual(
            get_available_stock(self.product),
            0,
        )

    def test_negative_available_stock_prevention(self):
        self.product.inventory.quantity = 10
        self.product.inventory.reserved_quantity = 20

        self.assertEqual(
            get_available_stock(self.product),
            0,
        )

    def test_missing_inventory(self):
        Inventory.objects.filter(
            product=self.product
        ).delete()

        product = Product.objects.get(
            pk=self.product.pk
        )

        self.assertEqual(
            get_available_stock(product),
            0,
        )

    # ======================================
    # Currency Validation Tests
    # ======================================

    def test_valid_currency(self):
        validate_currency(
            self.product,
            "INR",
        )

    def test_unsupported_currency(self):
        with self.assertRaises(ValidationError):
            validate_currency(
                self.product,
                "USD",
            )

    def test_currency_mismatch(self):
        self.product.currency = "USD"

        with self.assertRaises(ValidationError):
            validate_currency(
                self.product,
                "INR",
            )

    def test_empty_currency(self):
        with self.assertRaises(ValidationError):
            validate_currency(
                self.product,
                "",
            )

    # ======================================
    # Product Pricing Validation Tests
    # ======================================

    def test_valid_product_price(self):
        validate_product_price(self.product)

    def test_zero_product_price(self):
        self.product.price = Decimal("0.00")

        with self.assertRaises(ValidationError):
            validate_product_price(self.product)

    def test_negative_product_price(self):
        self.product.price = Decimal("-100.00")

        with self.assertRaises(ValidationError):
            validate_product_price(self.product)

    def test_zero_discount_price(self):
        self.product.discount_price = Decimal(
            "0.00"
        )

        with self.assertRaises(ValidationError):
            validate_product_price(self.product)

    def test_negative_discount_price(self):
        self.product.discount_price = Decimal(
            "-100.00"
        )

        with self.assertRaises(ValidationError):
            validate_product_price(self.product)

    def test_discount_above_original_price(self):
        self.product.discount_price = Decimal(
            "80000.00"
        )

        with self.assertRaises(ValidationError):
            validate_product_price(self.product)

    def test_product_without_discount(self):
        self.product.discount_price = None

        validate_product_price(self.product)

    # ======================================
    # Combined Cart Validation Tests
    # ======================================

    def test_valid_cart_item(self):
        self.assertTrue(
            validate_cart_item(
                self.product,
                2,
                "INR",
            )
        )

    def test_cart_item_invalid_quantity(self):
        with self.assertRaises(ValidationError):
            validate_cart_item(
                self.product,
                0,
                "INR",
            )

    def test_cart_item_insufficient_stock(self):
        with self.assertRaises(ValidationError):
            validate_cart_item(
                self.product,
                80,
                "INR",
            )

    def test_cart_item_invalid_currency(self):
        with self.assertRaises(ValidationError):
            validate_cart_item(
                self.product,
                2,
                "USD",
            )

    def test_cart_item_unavailable_product(self):
        self.product.is_active = False

        with self.assertRaises(ValidationError):
            validate_cart_item(
                self.product,
                2,
                "INR",
            )

    def test_cart_item_invalid_price(self):
        self.product.price = Decimal("-500.00")

        with self.assertRaises(ValidationError):
            validate_cart_item(
                self.product,
                2,
                "INR",
            )
