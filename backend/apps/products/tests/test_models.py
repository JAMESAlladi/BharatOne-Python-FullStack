"""
BharatOne E-commerce Product Model Tests.
"""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.products.models import (
    Category,
    Brand,
    Product,
    ProductImage,
    Inventory,
)


User = get_user_model()


class ProductModelTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.seller = User.objects.create_user(
            username="test_seller",
            email="seller@example.com",
            password="TestSeller@2027",
        )
        cls.seller.role = "seller"
        cls.seller.save(update_fields=["role"])

        cls.category = Category.objects.create(
            name="Electronics",
            slug="electronics",
            description="Electronic products",
            display_order=1,
        )

        cls.brand = Brand.objects.create(
            name="Samsung",
            slug="samsung",
            country_of_origin="South Korea",
            is_featured=True,
        )

        cls.product = Product.objects.create(
            name="Samsung Galaxy S24",
            slug="samsung-galaxy-s24",
            sku="SAM-S24-TEST",
            category=cls.category,
            brand=cls.brand,
            seller=cls.seller,
            description="Premium smartphone",
            short_description="Android smartphone",
            price=Decimal("75000.00"),
            discount_price=Decimal("60000.00"),
            status=Product.Status.PUBLISHED,
            is_featured=True,
            specifications={
                "RAM": "8 GB",
                "Storage": "256 GB",
            },
        )

        cls.inventory = Inventory.objects.create(
            product=cls.product,
            quantity=100,
            reserved_quantity=25,
            low_stock_threshold=10,
            warehouse_location="Hyderabad",
        )

    # ======================================
    # CATEGORY TESTS
    # ======================================

    def test_category_creation(self):

        self.assertEqual(
            self.category.name,
            "Electronics",
        )

        self.assertTrue(self.category.is_active)

    def test_category_slug(self):

        self.assertEqual(
            self.category.slug,
            "electronics",
        )

    def test_root_category(self):

        self.assertTrue(
            self.category.is_root_category
        )

    def test_subcategory_creation(self):

        subcategory = Category.objects.create(
            name="Smartphones",
            slug="smartphones",
            parent=self.category,
        )

        self.assertEqual(
            subcategory.parent,
            self.category,
        )

        self.assertFalse(
            subcategory.is_root_category
        )

    # ======================================
    # BRAND TESTS
    # ======================================

    def test_brand_creation(self):

        self.assertEqual(
            self.brand.name,
            "Samsung",
        )

    def test_brand_country(self):

        self.assertEqual(
            self.brand.country_of_origin,
            "South Korea",
        )

    def test_featured_brand(self):

        self.assertTrue(
            self.brand.is_featured
        )

    # ======================================
    # PRODUCT TESTS
    # ======================================

    def test_product_creation(self):

        self.assertEqual(
            self.product.name,
            "Samsung Galaxy S24",
        )

    def test_product_sku(self):

        self.assertEqual(
            self.product.sku,
            "SAM-S24-TEST",
        )

    def test_product_category(self):

        self.assertEqual(
            self.product.category,
            self.category,
        )

    def test_product_brand(self):

        self.assertEqual(
            self.product.brand,
            self.brand,
        )

    def test_product_seller(self):

        self.assertEqual(
            self.product.seller,
            self.seller,
        )

    def test_product_status(self):

        self.assertEqual(
            self.product.status,
            Product.Status.PUBLISHED,
        )

    def test_featured_product(self):

        self.assertTrue(
            self.product.is_featured
        )

    def test_product_specifications(self):

        self.assertEqual(
            self.product.specifications["RAM"],
            "8 GB",
        )

        self.assertEqual(
            self.product.specifications["Storage"],
            "256 GB",
        )

    # ======================================
    # PRICING TESTS
    # ======================================

    def test_original_price(self):

        self.assertEqual(
            self.product.price,
            Decimal("75000.00"),
        )

    def test_discount_price(self):

        self.assertEqual(
            self.product.discount_price,
            Decimal("60000.00"),
        )

    def test_selling_price(self):

        self.assertEqual(
            self.product.selling_price,
            Decimal("60000.00"),
        )

    def test_discount_percentage(self):

        self.assertEqual(
            self.product.discount_percentage,
            Decimal("20.00"),
        )

    def test_product_without_discount(self):

        self.product.discount_price = None
        self.product.save()

        self.assertEqual(
            self.product.selling_price,
            Decimal("75000.00"),
        )

    # ======================================
    # PRODUCT IMAGE TESTS
    # ======================================

    def test_product_image_creation(self):

        image = ProductImage.objects.create(
            product=self.product,
            image="products/test/samsung.jpg",
            alt_text="Samsung smartphone",
            is_primary=True,
            display_order=1,
        )

        self.assertEqual(
            image.product,
            self.product,
        )

        self.assertTrue(image.is_primary)

    # ======================================
    # INVENTORY TESTS
    # ======================================

    def test_inventory_creation(self):

        self.assertEqual(
            self.inventory.quantity,
            100,
        )

    def test_reserved_quantity(self):

        self.assertEqual(
            self.inventory.reserved_quantity,
            25,
        )

    def test_available_quantity(self):

        available = (
            self.inventory.quantity
            - self.inventory.reserved_quantity
        )

        self.assertEqual(available, 75)

    def test_product_in_stock(self):

        self.assertTrue(
            self.inventory.is_in_stock
        )

    def test_product_not_low_stock(self):

        self.assertFalse(
            self.inventory.is_low_stock
        )

    def test_low_stock(self):

        self.inventory.quantity = 30
        self.inventory.reserved_quantity = 25
        self.inventory.save()

        self.assertTrue(
            self.inventory.is_low_stock
        )

    def test_out_of_stock(self):

        self.inventory.quantity = 25
        self.inventory.reserved_quantity = 25
        self.inventory.save()

        self.assertFalse(
            self.inventory.is_in_stock
        )

    def test_warehouse_location(self):

        self.assertEqual(
            self.inventory.warehouse_location,
            "Hyderabad",
        )

    # ======================================
    # SOFT DELETE TESTS
    # ======================================

    def test_product_soft_delete(self):

        self.product.soft_delete()
        self.product.refresh_from_db()

        self.assertTrue(
            self.product.is_deleted
        )

        self.assertIsNotNone(
            self.product.deleted_at
        )

    def test_product_restore(self):

        self.product.soft_delete()
        self.product.restore()
        self.product.refresh_from_db()

        self.assertFalse(
            self.product.is_deleted
        )

        self.assertIsNone(
            self.product.deleted_at
        )

    def test_product_deactivation(self):

        self.product.deactivate()
        self.product.refresh_from_db()

        self.assertFalse(
            self.product.is_active
        )

    def test_product_activation(self):

        self.product.deactivate()
        self.product.activate()
        self.product.refresh_from_db()

        self.assertTrue(
            self.product.is_active
        )
