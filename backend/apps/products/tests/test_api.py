"""
BharatOne E-commerce REST API Tests.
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

BASE_URL = "/api/v1/catalog/"


class ProductAPITests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.seller = User.objects.create_user(
            username="api_seller",
            email="api.seller@example.com",
            password="TestSeller@2027",
        )
        cls.seller.role = "seller"
        cls.seller.save(update_fields=["role"])

        cls.category = Category.objects.create(
            name="Electronics",
            slug="electronics",
            description="Electronic products",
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
            sku="SAM-S24-API",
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
    # CATALOG ROOT TESTS
    # ======================================

    def test_catalog_root(self):

        response = self.client.get(BASE_URL)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_catalog_root_links(self):

        response = self.client.get(BASE_URL)

        self.assertIn("categories", response.data)
        self.assertIn("brands", response.data)
        self.assertIn("products", response.data)

    # ======================================
    # CATEGORY API TESTS
    # ======================================

    def test_category_list(self):

        response = self.client.get(
            BASE_URL + "categories/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["count"],
            1,
        )

    def test_category_detail(self):

        response = self.client.get(
            BASE_URL + "categories/electronics/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["name"],
            "Electronics",
        )

    def test_category_not_found(self):

        response = self.client.get(
            BASE_URL + "categories/unknown/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_inactive_category_hidden(self):

        self.category.deactivate()

        response = self.client.get(
            BASE_URL + "categories/"
        )

        self.assertEqual(
            response.data["count"],
            0,
        )

    def test_deleted_category_hidden(self):

        self.category.soft_delete()

        response = self.client.get(
            BASE_URL + "categories/"
        )

        self.assertEqual(
            response.data["count"],
            0,
        )

    # ======================================
    # BRAND API TESTS
    # ======================================

    def test_brand_list(self):

        response = self.client.get(
            BASE_URL + "brands/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["count"],
            1,
        )

    def test_brand_detail(self):

        response = self.client.get(
            BASE_URL + "brands/samsung/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["name"],
            "Samsung",
        )

    def test_brand_not_found(self):

        response = self.client.get(
            BASE_URL + "brands/unknown/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_inactive_brand_hidden(self):

        self.brand.deactivate()

        response = self.client.get(
            BASE_URL + "brands/"
        )

        self.assertEqual(
            response.data["count"],
            0,
        )

    def test_deleted_brand_hidden(self):

        self.brand.soft_delete()

        response = self.client.get(
            BASE_URL + "brands/"
        )

        self.assertEqual(
            response.data["count"],
            0,
        )

    # ======================================
    # PRODUCT API TESTS
    # ======================================

    def test_product_list(self):

        response = self.client.get(
            BASE_URL + "products/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["count"],
            1,
        )

    def test_product_detail(self):

        response = self.client.get(
            BASE_URL + "products/samsung-galaxy-s24/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["name"],
            "Samsung Galaxy S24",
        )

    def test_product_not_found(self):

        response = self.client.get(
            BASE_URL + "products/unknown/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_product_selling_price(self):

        response = self.client.get(
            BASE_URL + "products/samsung-galaxy-s24/"
        )

        self.assertEqual(
            response.data["selling_price"],
            "60000.00",
        )

    def test_product_discount_percentage(self):

        response = self.client.get(
            BASE_URL + "products/samsung-galaxy-s24/"
        )

        self.assertEqual(
            response.data["discount_percentage"],
            "20.00",
        )

    def test_product_inventory(self):

        response = self.client.get(
            BASE_URL + "products/samsung-galaxy-s24/"
        )

        self.assertTrue(
            response.data["inventory"]["is_in_stock"]
        )

    def test_product_nested_category(self):

        response = self.client.get(
            BASE_URL + "products/samsung-galaxy-s24/"
        )

        self.assertEqual(
            response.data["category"]["name"],
            "Electronics",
        )

    def test_product_nested_brand(self):

        response = self.client.get(
            BASE_URL + "products/samsung-galaxy-s24/"
        )

        self.assertEqual(
            response.data["brand"]["name"],
            "Samsung",
        )

    def test_product_specifications(self):

        response = self.client.get(
            BASE_URL + "products/samsung-galaxy-s24/"
        )

        self.assertEqual(
            response.data["specifications"]["RAM"],
            "8 GB",
        )

    def test_product_pagination(self):

        response = self.client.get(
            BASE_URL + "products/"
        )

        self.assertIn("count", response.data)
        self.assertIn("next", response.data)
        self.assertIn("previous", response.data)
        self.assertIn("results", response.data)

    # ======================================
    # PRODUCT VISIBILITY TESTS
    # ======================================

    def test_inactive_product_hidden(self):

        self.product.deactivate()

        response = self.client.get(
            BASE_URL + "products/"
        )

        self.assertEqual(
            response.data["count"],
            0,
        )

    def test_deleted_product_hidden(self):

        self.product.soft_delete()

        response = self.client.get(
            BASE_URL + "products/"
        )

        self.assertEqual(
            response.data["count"],
            0,
        )

    def test_product_inactive_category_hidden(self):

        self.category.deactivate()

        response = self.client.get(
            BASE_URL + "products/"
        )

        self.assertEqual(
            response.data["count"],
            0,
        )

    def test_product_inactive_brand_hidden(self):

        self.brand.deactivate()

        response = self.client.get(
            BASE_URL + "products/"
        )

        self.assertEqual(
            response.data["count"],
            0,
        )

    def test_product_inactive_seller_hidden(self):

        self.seller.is_active = False
        self.seller.save()

        response = self.client.get(
            BASE_URL + "products/"
        )

        self.assertEqual(
            response.data["count"],
            0,
        )

    def test_deleted_product_detail_not_found(self):

        self.product.soft_delete()

        response = self.client.get(
            BASE_URL + "products/samsung-galaxy-s24/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_empty_product_catalog(self):

        self.product.deactivate()

        response = self.client.get(
            BASE_URL + "products/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["results"],
            [],
        )
