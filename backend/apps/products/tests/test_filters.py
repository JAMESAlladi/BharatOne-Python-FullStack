"""
BharatOne Advanced Product Search,
Filtering and Sorting Tests.
"""

from decimal import Decimal

from django.contrib.auth import get_user_model

from rest_framework import status
from rest_framework.test import APITestCase

from apps.products.models import (
    Category,
    Brand,
    Product,
    Inventory,
)


User = get_user_model()

PRODUCT_URL = "/api/v1/catalog/products/"


class ProductFilterTests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.seller = User.objects.create_user(
            username="filter_seller",
            email="filter.seller@example.com",
            password="TestSeller@2027",
        )
        cls.seller.role = "seller"
        cls.seller.save(update_fields=["role"])

        # Create categories

        cls.electronics = Category.objects.create(
            name="Electronics",
            slug="electronics",
        )

        cls.fashion = Category.objects.create(
            name="Fashion",
            slug="fashion",
        )

        # Create brands

        cls.samsung = Brand.objects.create(
            name="Samsung",
            slug="samsung",
        )

        cls.apple = Brand.objects.create(
            name="Apple",
            slug="apple",
        )

        cls.nike = Brand.objects.create(
            name="Nike",
            slug="nike",
        )

        # Product 1: Samsung smartphone

        cls.phone = Product.objects.create(
            name="Samsung Galaxy S24",
            slug="samsung-galaxy-s24",
            sku="FILTER-SAM-001",
            category=cls.electronics,
            brand=cls.samsung,
            seller=cls.seller,
            description="Premium Android smartphone",
            short_description="Android smartphone",
            price=Decimal("75000.00"),
            discount_price=Decimal("60000.00"),
            status=Product.Status.PUBLISHED,
            is_featured=True,
        )

        # Product 2: Apple laptop

        cls.laptop = Product.objects.create(
            name="Apple MacBook Air",
            slug="apple-macbook-air",
            sku="FILTER-APP-001",
            category=cls.electronics,
            brand=cls.apple,
            seller=cls.seller,
            description="High performance laptop",
            short_description="Apple laptop",
            price=Decimal("100000.00"),
            discount_price=Decimal("90000.00"),
            status=Product.Status.PUBLISHED,
            is_featured=True,
        )

        # Product 3: Nike shoes

        cls.shoes = Product.objects.create(
            name="Nike Running Shoes",
            slug="nike-running-shoes",
            sku="FILTER-NIK-001",
            category=cls.fashion,
            brand=cls.nike,
            seller=cls.seller,
            description="Comfortable running shoes",
            short_description="Sports footwear",
            price=Decimal("5000.00"),
            discount_price=None,
            status=Product.Status.PUBLISHED,
            is_featured=False,
        )

        # Create inventory records

        Inventory.objects.create(
            product=cls.phone,
            quantity=100,
            reserved_quantity=25,
            low_stock_threshold=10,
        )

        Inventory.objects.create(
            product=cls.laptop,
            quantity=20,
            reserved_quantity=5,
            low_stock_threshold=5,
        )

        Inventory.objects.create(
            product=cls.shoes,
            quantity=0,
            reserved_quantity=0,
            low_stock_threshold=5,
        )

    # ======================================
    # HELPER METHODS
    # ======================================

    def get_products(self, params=None):

        response = self.client.get(
            PRODUCT_URL,
            params or {},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        return response.data["results"]

    def get_product_names(self, params=None):

        products = self.get_products(params)

        return [
            product["name"]
            for product in products
        ]

    # ======================================
    # SEARCH TESTS
    # ======================================

    def test_search_product_name(self):

        names = self.get_product_names({
            "search": "Samsung",
        })

        self.assertEqual(
            names,
            ["Samsung Galaxy S24"],
        )

    def test_search_case_insensitive(self):

        names = self.get_product_names({
            "search": "samsung",
        })

        self.assertEqual(
            names,
            ["Samsung Galaxy S24"],
        )

    def test_search_sku(self):

        names = self.get_product_names({
            "search": "FILTER-APP-001",
        })

        self.assertEqual(
            names,
            ["Apple MacBook Air"],
        )

    def test_search_description(self):

        names = self.get_product_names({
            "search": "smartphone",
        })

        self.assertEqual(
            names,
            ["Samsung Galaxy S24"],
        )

    def test_search_category_name(self):

        names = self.get_product_names({
            "search": "Electronics",
        })

        self.assertCountEqual(
            names,
            [
                "Samsung Galaxy S24",
                "Apple MacBook Air",
            ],
        )

    def test_search_no_results(self):

        products = self.get_products({
            "search": "unknown-product",
        })

        self.assertEqual(products, [])

    # ======================================
    # CATEGORY FILTER TESTS
    # ======================================

    def test_electronics_category(self):

        names = self.get_product_names({
            "category": "electronics",
        })

        self.assertCountEqual(
            names,
            [
                "Samsung Galaxy S24",
                "Apple MacBook Air",
            ],
        )

    def test_fashion_category(self):

        names = self.get_product_names({
            "category": "fashion",
        })

        self.assertEqual(
            names,
            ["Nike Running Shoes"],
        )

    def test_unknown_category(self):

        products = self.get_products({
            "category": "unknown",
        })

        self.assertEqual(products, [])

    # ======================================
    # BRAND FILTER TESTS
    # ======================================

    def test_samsung_brand(self):

        names = self.get_product_names({
            "brand": "samsung",
        })

        self.assertEqual(
            names,
            ["Samsung Galaxy S24"],
        )

    def test_apple_brand(self):

        names = self.get_product_names({
            "brand": "apple",
        })

        self.assertEqual(
            names,
            ["Apple MacBook Air"],
        )

    def test_unknown_brand(self):

        products = self.get_products({
            "brand": "unknown",
        })

        self.assertEqual(products, [])

    # ======================================
    # PRICE FILTER TESTS
    # ======================================

    def test_minimum_price(self):

        names = self.get_product_names({
            "min_price": 50000,
        })

        self.assertCountEqual(
            names,
            [
                "Samsung Galaxy S24",
                "Apple MacBook Air",
            ],
        )

    def test_maximum_price(self):

        names = self.get_product_names({
            "max_price": 10000,
        })

        self.assertEqual(
            names,
            ["Nike Running Shoes"],
        )

    def test_price_range(self):

        names = self.get_product_names({
            "min_price": 50000,
            "max_price": 70000,
        })

        self.assertEqual(
            names,
            ["Samsung Galaxy S24"],
        )

    def test_discounted_selling_price_filter(self):

        names = self.get_product_names({
            "max_price": 65000,
            "brand": "samsung",
        })

        self.assertEqual(
            names,
            ["Samsung Galaxy S24"],
        )

    def test_price_filter_no_results(self):

        products = self.get_products({
            "max_price": 100,
        })

        self.assertEqual(products, [])

    def test_exact_price_boundary(self):

        names = self.get_product_names({
            "min_price": 60000,
            "max_price": 60000,
        })

        self.assertEqual(
            names,
            ["Samsung Galaxy S24"],
        )

    # ======================================
    # FEATURED PRODUCT TESTS
    # ======================================

    def test_featured_products(self):

        names = self.get_product_names({
            "is_featured": "true",
        })

        self.assertCountEqual(
            names,
            [
                "Samsung Galaxy S24",
                "Apple MacBook Air",
            ],
        )

    def test_non_featured_products(self):

        names = self.get_product_names({
            "is_featured": "false",
        })

        self.assertEqual(
            names,
            ["Nike Running Shoes"],
        )

    # ======================================
    # INVENTORY FILTER TESTS
    # ======================================

    def test_in_stock_products(self):

        names = self.get_product_names({
            "in_stock": "true",
        })

        self.assertCountEqual(
            names,
            [
                "Samsung Galaxy S24",
                "Apple MacBook Air",
            ],
        )

    def test_out_of_stock_products(self):

        names = self.get_product_names({
            "in_stock": "false",
        })

        self.assertEqual(
            names,
            ["Nike Running Shoes"],
        )

    def test_fully_reserved_inventory(self):

        inventory = self.phone.inventory
        inventory.reserved_quantity = 100
        inventory.save()

        names = self.get_product_names({
            "in_stock": "true",
        })

        self.assertNotIn(
            "Samsung Galaxy S24",
            names,
        )

    def test_inactive_inventory(self):

        self.phone.inventory.deactivate()

        names = self.get_product_names({
            "in_stock": "true",
        })

        self.assertNotIn(
            "Samsung Galaxy S24",
            names,
        )

    def test_missing_inventory(self):

        self.phone.inventory.delete()

        names = self.get_product_names({
            "in_stock": "false",
        })

        self.assertCountEqual(
            names,
            [
                "Samsung Galaxy S24",
                "Nike Running Shoes",
            ],
        )

    # ======================================
    # DISCOUNT FILTER TESTS
    # ======================================

    def test_discounted_products(self):

        names = self.get_product_names({
            "on_sale": "true",
        })

        self.assertCountEqual(
            names,
            [
                "Samsung Galaxy S24",
                "Apple MacBook Air",
            ],
        )

    def test_non_discounted_products(self):

        names = self.get_product_names({
            "on_sale": "false",
        })

        self.assertEqual(
            names,
            ["Nike Running Shoes"],
        )

    # ======================================
    # SORTING TESTS
    # ======================================

    def test_price_low_to_high(self):

        names = self.get_product_names({
            "ordering": "effective_price",
        })

        self.assertEqual(
            names,
            [
                "Nike Running Shoes",
                "Samsung Galaxy S24",
                "Apple MacBook Air",
            ],
        )

    def test_price_high_to_low(self):

        names = self.get_product_names({
            "ordering": "-effective_price",
        })

        self.assertEqual(
            names,
            [
                "Apple MacBook Air",
                "Samsung Galaxy S24",
                "Nike Running Shoes",
            ],
        )

    def test_name_ascending(self):

        names = self.get_product_names({
            "ordering": "name",
        })

        self.assertEqual(
            names,
            [
                "Apple MacBook Air",
                "Nike Running Shoes",
                "Samsung Galaxy S24",
            ],
        )

    def test_name_descending(self):

        names = self.get_product_names({
            "ordering": "-name",
        })

        self.assertEqual(
            names,
            [
                "Samsung Galaxy S24",
                "Nike Running Shoes",
                "Apple MacBook Air",
            ],
        )

    # ======================================
    # COMBINED FILTER TESTS
    # ======================================

    def test_combined_filters(self):

        names = self.get_product_names({
            "search": "Samsung",
            "category": "electronics",
            "brand": "samsung",
            "min_price": 50000,
            "max_price": 70000,
            "is_featured": "true",
            "in_stock": "true",
            "on_sale": "true",
            "ordering": "effective_price",
        })

        self.assertEqual(
            names,
            ["Samsung Galaxy S24"],
        )

    def test_combined_filters_no_results(self):

        products = self.get_products({
            "category": "fashion",
            "brand": "samsung",
        })

        self.assertEqual(products, [])

    def test_invalid_price_parameter(self):

        response = self.client.get(
            PRODUCT_URL,
            {"min_price": "invalid"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
