"""
BharatOne E-commerce Product Serializer Tests.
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

from apps.products.serializers import (
    CategorySerializer,
    BrandSerializer,
    ProductImageSerializer,
    InventorySerializer,
    ProductListSerializer,
    ProductDetailSerializer,
)


User = get_user_model()


class ProductSerializerTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.seller = User.objects.create_user(
            username="serializer_seller",
            email="serializer@example.com",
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
            sku="SAM-S24-SERIALIZER",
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

        cls.image = ProductImage.objects.create(
            product=cls.product,
            image="products/test/samsung.jpg",
            alt_text="Samsung Galaxy S24",
            is_primary=True,
            display_order=1,
        )

    # ======================================
    # CATEGORY SERIALIZER TESTS
    # ======================================

    def test_category_name(self):

        data = CategorySerializer(self.category).data

        self.assertEqual(
            data["name"],
            "Electronics",
        )

    def test_category_slug(self):

        data = CategorySerializer(self.category).data

        self.assertEqual(
            data["slug"],
            "electronics",
        )

    def test_root_category(self):

        data = CategorySerializer(self.category).data

        self.assertTrue(
            data["is_root_category"]
        )

    def test_category_parent_name(self):

        subcategory = Category.objects.create(
            name="Smartphones",
            slug="smartphones",
            parent=self.category,
        )

        data = CategorySerializer(subcategory).data

        self.assertEqual(
            data["parent_name"],
            "Electronics",
        )

    # ======================================
    # BRAND SERIALIZER TESTS
    # ======================================

    def test_brand_name(self):

        data = BrandSerializer(self.brand).data

        self.assertEqual(
            data["name"],
            "Samsung",
        )

    def test_brand_country(self):

        data = BrandSerializer(self.brand).data

        self.assertEqual(
            data["country_of_origin"],
            "South Korea",
        )

    def test_featured_brand(self):

        data = BrandSerializer(self.brand).data

        self.assertTrue(
            data["is_featured"]
        )

    # ======================================
    # PRODUCT IMAGE SERIALIZER TESTS
    # ======================================

    def test_image_alt_text(self):

        data = ProductImageSerializer(self.image).data

        self.assertEqual(
            data["alt_text"],
            "Samsung Galaxy S24",
        )

    def test_primary_image(self):

        data = ProductImageSerializer(self.image).data

        self.assertTrue(
            data["is_primary"]
        )

    # ======================================
    # INVENTORY SERIALIZER TESTS
    # ======================================

    def test_inventory_in_stock(self):

        data = InventorySerializer(self.inventory).data

        self.assertTrue(
            data["is_in_stock"]
        )

    def test_inventory_not_low_stock(self):

        data = InventorySerializer(self.inventory).data

        self.assertFalse(
            data["is_low_stock"]
        )

    def test_inventory_stock_status(self):

        data = InventorySerializer(self.inventory).data

        self.assertEqual(
            data["stock_status"],
            "in_stock",
        )

    def test_private_inventory_fields_hidden(self):

        data = InventorySerializer(self.inventory).data

        self.assertNotIn("quantity", data)
        self.assertNotIn("reserved_quantity", data)
        self.assertNotIn("warehouse_location", data)

    # ======================================
    # PRODUCT LIST SERIALIZER TESTS
    # ======================================

    def test_product_name(self):

        data = ProductListSerializer(self.product).data

        self.assertEqual(
            data["name"],
            "Samsung Galaxy S24",
        )

    def test_product_category_name(self):

        data = ProductListSerializer(self.product).data

        self.assertEqual(
            data["category_name"],
            "Electronics",
        )

    def test_product_brand_name(self):

        data = ProductListSerializer(self.product).data

        self.assertEqual(
            data["brand_name"],
            "Samsung",
        )

    def test_product_original_price(self):

        data = ProductListSerializer(self.product).data

        self.assertEqual(
            data["price"],
            "75000.00",
        )

    def test_product_selling_price(self):

        data = ProductListSerializer(self.product).data

        self.assertEqual(
            data["selling_price"],
            "60000.00",
        )

    def test_product_discount_percentage(self):

        data = ProductListSerializer(self.product).data

        self.assertEqual(
            data["discount_percentage"],
            "20.00",
        )

    def test_product_primary_image(self):

        data = ProductListSerializer(self.product).data

        self.assertIsNotNone(
            data["primary_image"]
        )

        self.assertTrue(
            data["primary_image"]["is_primary"]
        )

    def test_product_inventory(self):

        data = ProductListSerializer(self.product).data

        self.assertTrue(
            data["inventory"]["is_in_stock"]
        )

    def test_featured_product(self):

        data = ProductListSerializer(self.product).data

        self.assertTrue(
            data["is_featured"]
        )

    def test_product_without_inventory(self):

        self.inventory.delete()

        product = Product.objects.get(
            pk=self.product.pk
        )

        data = ProductListSerializer(product).data

        self.assertFalse(
            data["inventory"]["is_in_stock"]
        )

        self.assertEqual(
            data["inventory"]["stock_status"],
            "out_of_stock",
        )

    def test_deleted_image_hidden(self):

        self.image.soft_delete()

        data = ProductListSerializer(self.product).data

        self.assertIsNone(
            data["primary_image"]
        )

    # ======================================
    # PRODUCT DETAIL SERIALIZER TESTS
    # ======================================

    def test_product_description(self):

        data = ProductDetailSerializer(self.product).data

        self.assertEqual(
            data["description"],
            "Premium smartphone",
        )

    def test_nested_category(self):

        data = ProductDetailSerializer(self.product).data

        self.assertEqual(
            data["category"]["name"],
            "Electronics",
        )

    def test_nested_brand(self):

        data = ProductDetailSerializer(self.product).data

        self.assertEqual(
            data["brand"]["name"],
            "Samsung",
        )

    def test_product_specifications(self):

        data = ProductDetailSerializer(self.product).data

        self.assertEqual(
            data["specifications"]["RAM"],
            "8 GB",
        )

        self.assertEqual(
            data["specifications"]["Storage"],
            "256 GB",
        )

    def test_product_images(self):

        data = ProductDetailSerializer(self.product).data

        self.assertEqual(
            len(data["images"]),
            1,
        )

    def test_deleted_images_excluded(self):

        self.image.soft_delete()

        data = ProductDetailSerializer(self.product).data

        self.assertEqual(
            data["images"],
            [],
        )
