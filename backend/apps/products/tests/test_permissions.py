"""
BharatOne Product Catalog Security
and Permission Tests.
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


class ProductPermissionTests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        # Create customer

        cls.customer = User.objects.create_user(
            username="permission_customer",
            email="customer@example.com",
            password="TestCustomer@2027",
            role="customer",
        )

        # Create seller

        cls.seller = User.objects.create_user(
            username="permission_seller",
            email="seller@example.com",
            password="TestSeller@2027",
        )
        cls.seller.role = "seller"
        cls.seller.save(update_fields=["role"])

        # Create administrator

        cls.admin = User.objects.create_superuser(
            username="permission_admin",
            email="admin@example.com",
            password="TestAdmin@2027",
        )

        # Create category

        cls.category = Category.objects.create(
            name="Electronics",
            slug="electronics",
        )

        # Create brand

        cls.brand = Brand.objects.create(
            name="Samsung",
            slug="samsung",
        )

        # Create product

        cls.product = Product.objects.create(
            name="Samsung Galaxy S24",
            slug="samsung-galaxy-s24",
            sku="PERMISSION-SAM-001",
            category=cls.category,
            brand=cls.brand,
            seller=cls.seller,
            description="Premium smartphone",
            short_description="Android smartphone",
            price=Decimal("75000.00"),
            discount_price=Decimal("60000.00"),
            status=Product.Status.PUBLISHED,
            is_featured=True,
        )

        cls.inventory = Inventory.objects.create(
            product=cls.product,
            quantity=100,
            reserved_quantity=25,
            low_stock_threshold=10,
            warehouse_location="Hyderabad",
        )

        cls.product_url = (
            BASE_URL + "products/"
        )

        cls.product_detail_url = (
            BASE_URL
            + "products/samsung-galaxy-s24/"
        )

    # ======================================
    # PUBLIC ACCESS TESTS
    # ======================================

    def test_anonymous_catalog_access(self):

        response = self.client.get(BASE_URL)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_anonymous_category_access(self):

        response = self.client.get(
            BASE_URL + "categories/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_anonymous_brand_access(self):

        response = self.client.get(
            BASE_URL + "brands/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_anonymous_product_list_access(self):

        response = self.client.get(
            self.product_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_anonymous_product_detail_access(self):

        response = self.client.get(
            self.product_detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # ======================================
    # AUTHENTICATED ACCESS TESTS
    # ======================================

    def test_customer_can_view_products(self):

        self.client.force_authenticate(
            user=self.customer
        )

        response = self.client.get(
            self.product_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_seller_can_view_products(self):

        self.client.force_authenticate(
            user=self.seller
        )

        response = self.client.get(
            self.product_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_admin_can_view_products(self):

        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.get(
            self.product_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # ======================================
    # ANONYMOUS WRITE RESTRICTIONS
    # ======================================

    def test_anonymous_cannot_create_product(self):

        response = self.client.post(
            self.product_url,
            {"name": "Unauthorized Product"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_anonymous_cannot_update_product(self):

        response = self.client.put(
            self.product_detail_url,
            {"name": "Modified Product"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_anonymous_cannot_patch_product(self):

        response = self.client.patch(
            self.product_detail_url,
            {"price": "1.00"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_anonymous_cannot_delete_product(self):

        response = self.client.delete(
            self.product_detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    # ======================================
    # CUSTOMER WRITE RESTRICTIONS
    # ======================================

    def test_customer_cannot_create_product(self):

        self.client.force_authenticate(
            user=self.customer
        )

        response = self.client.post(
            self.product_url,
            {"name": "Customer Product"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_customer_cannot_change_price(self):

        self.client.force_authenticate(
            user=self.customer
        )

        response = self.client.patch(
            self.product_detail_url,
            {"price": "1.00"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.price,
            Decimal("75000.00"),
        )

    def test_customer_cannot_delete_product(self):

        self.client.force_authenticate(
            user=self.customer
        )

        response = self.client.delete(
            self.product_detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

        self.assertTrue(
            Product.objects.filter(
                pk=self.product.pk
            ).exists()
        )

    # ======================================
    # SELLER AND ADMIN RESTRICTIONS
    # ======================================

    def test_seller_cannot_create_via_public_api(self):

        self.client.force_authenticate(
            user=self.seller
        )

        response = self.client.post(
            self.product_url,
            {"name": "Seller Product"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_seller_cannot_modify_via_public_api(self):

        self.client.force_authenticate(
            user=self.seller
        )

        response = self.client.patch(
            self.product_detail_url,
            {"price": "100.00"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_admin_cannot_delete_via_public_api(self):

        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.delete(
            self.product_detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    # ======================================
    # CATEGORY AND BRAND RESTRICTIONS
    # ======================================

    def test_cannot_create_category(self):

        response = self.client.post(
            BASE_URL + "categories/",
            {"name": "Unauthorized Category"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_cannot_delete_category(self):

        response = self.client.delete(
            BASE_URL + "categories/electronics/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_cannot_create_brand(self):

        response = self.client.post(
            BASE_URL + "brands/",
            {"name": "Unauthorized Brand"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_cannot_delete_brand(self):

        response = self.client.delete(
            BASE_URL + "brands/samsung/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    # ======================================
    # PRIVATE DATA PROTECTION
    # ======================================

    def test_private_inventory_data_hidden(self):

        response = self.client.get(
            self.product_detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        inventory = response.data["inventory"]

        self.assertNotIn(
            "quantity",
            inventory,
        )

        self.assertNotIn(
            "reserved_quantity",
            inventory,
        )

        self.assertNotIn(
            "warehouse_location",
            inventory,
        )

    def test_seller_private_data_hidden(self):

        response = self.client.get(
            self.product_detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertNotIn("seller", response.data)
        self.assertNotIn("email", response.data)
        self.assertNotIn("password", response.data)

    def test_deleted_product_not_public(self):

        self.product.soft_delete()

        response = self.client.get(
            self.product_detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_inactive_product_not_public(self):

        self.product.deactivate()

        response = self.client.get(
            self.product_detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )
