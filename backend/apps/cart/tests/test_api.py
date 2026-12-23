"""
BharatOne Shopping Cart and Wishlist REST API Tests.
"""

import uuid

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from apps.products.models import (
    Category,
    Brand,
    Product,
    Inventory,
)

from apps.cart.models import (
    CartItem,
    WishlistItem,
)

from apps.cart.services import (
    CartService,
    WishlistService,
)


User = get_user_model()


class CartAPITests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.customer = User.objects.create_user(
            username="api_customer",
            email="api.customer@example.com",
            password="CustomerTestPassword123!",
        )

        cls.seller = User.objects.create_user(
            username="api_seller",
            email="api.seller@example.com",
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

    def setUp(self):

        self.client.force_authenticate(
            user=self.customer
        )

        self.cart_url = reverse(
            "cart:cart-detail"
        )

        self.add_cart_url = reverse(
            "cart:cart-item-add"
        )

        self.cart_summary_url = reverse(
            "cart:cart-summary"
        )

        self.clear_cart_url = reverse(
            "cart:cart-clear"
        )

        self.wishlist_url = reverse(
            "cart:wishlist-detail"
        )

        self.add_wishlist_url = reverse(
            "cart:wishlist-item-add"
        )

        self.clear_wishlist_url = reverse(
            "cart:wishlist-clear"
        )

        self.wishlist_summary_url = reverse(
            "cart:wishlist-summary"
        )

    # ======================================
    # Shopping Cart API Tests
    # ======================================

    def test_get_empty_cart(self):

        response = self.client.get(
            self.cart_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(
            response.data["is_empty"]
        )

    def test_get_cart_with_items(self):

        CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        response = self.client.get(
            self.cart_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["total_items"],
            2,
        )

    def test_add_product_to_cart(self):

        response = self.client.post(
            self.add_cart_url,
            {
                "product_id": str(self.product.id),
                "quantity": 2,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["quantity"],
            2,
        )

    def test_add_default_quantity(self):

        response = self.client.post(
            self.add_cart_url,
            {
                "product_id": str(self.product.id),
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["quantity"],
            1,
        )

    def test_add_duplicate_product(self):

        payload = {
            "product_id": str(self.product.id),
            "quantity": 2,
        }

        first = self.client.post(
            self.add_cart_url,
            payload,
            format="json",
        )

        second = self.client.post(
            self.add_cart_url,
            payload,
            format="json",
        )

        self.assertEqual(
            first.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            second.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            first.data["id"],
            second.data["id"],
        )

        self.assertEqual(
            second.data["quantity"],
            4,
        )

    def test_add_invalid_product_uuid(self):

        response = self.client.post(
            self.add_cart_url,
            {
                "product_id": "invalid-uuid",
                "quantity": 2,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_add_nonexistent_product(self):

        response = self.client.post(
            self.add_cart_url,
            {
                "product_id": str(uuid.uuid4()),
                "quantity": 2,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_add_zero_quantity(self):

        response = self.client.post(
            self.add_cart_url,
            {
                "product_id": str(self.product.id),
                "quantity": 0,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_add_insufficient_stock(self):

        response = self.client.post(
            self.add_cart_url,
            {
                "product_id": str(self.product.id),
                "quantity": 80,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_add_unavailable_product(self):

        self.product.is_active = False
        self.product.save(
            update_fields=["is_active"]
        )

        response = self.client.post(
            self.add_cart_url,
            {
                "product_id": str(self.product.id),
                "quantity": 1,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    # ======================================
    # Update Cart Item API Tests
    # ======================================

    def test_update_cart_quantity(self):

        item = CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        url = reverse(
            "cart:cart-item-detail",
            kwargs={"item_id": item.id},
        )

        response = self.client.patch(
            url,
            {"quantity": 5},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        item.refresh_from_db()

        self.assertEqual(item.quantity, 5)

    def test_update_invalid_quantity(self):

        item = CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        url = reverse(
            "cart:cart-item-detail",
            kwargs={"item_id": item.id},
        )

        response = self.client.patch(
            url,
            {"quantity": 0},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_update_quantity_above_stock(self):

        item = CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        url = reverse(
            "cart:cart-item-detail",
            kwargs={"item_id": item.id},
        )

        response = self.client.patch(
            url,
            {"quantity": 90},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        item.refresh_from_db()

        self.assertEqual(item.quantity, 2)

    def test_update_nonexistent_item(self):

        url = reverse(
            "cart:cart-item-detail",
            kwargs={"item_id": uuid.uuid4()},
        )

        response = self.client.patch(
            url,
            {"quantity": 2},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    # ======================================
    # Remove and Clear Cart API Tests
    # ======================================

    def test_remove_cart_item(self):

        item = CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        url = reverse(
            "cart:cart-item-detail",
            kwargs={"item_id": item.id},
        )

        response = self.client.delete(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        item.refresh_from_db()

        self.assertTrue(item.is_deleted)

    def test_remove_nonexistent_item(self):

        url = reverse(
            "cart:cart-item-detail",
            kwargs={"item_id": uuid.uuid4()},
        )

        response = self.client.delete(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_clear_cart(self):

        CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        response = self.client.delete(
            self.clear_cart_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            CartItem.objects.filter(
                cart__user=self.customer,
                is_deleted=False,
            ).exists()
        )

    def test_clear_empty_cart(self):

        response = self.client.delete(
            self.clear_cart_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

    # ======================================
    # Cart Summary API Tests
    # ======================================

    def test_empty_cart_summary(self):

        response = self.client.get(
            self.cart_summary_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["total_items"],
            0,
        )

    def test_cart_summary_calculations(self):

        CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

        response = self.client.get(
            self.cart_summary_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            Decimal(response.data["subtotal"]),
            Decimal("150000.00"),
        )

        self.assertEqual(
            Decimal(response.data["total_discount"]),
            Decimal("30000.00"),
        )

        self.assertEqual(
            Decimal(response.data["total_amount"]),
            Decimal("120000.00"),
        )

    # ======================================
    # Wishlist API Tests
    # ======================================

    def test_get_empty_wishlist(self):

        response = self.client.get(
            self.wishlist_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(
            response.data["is_empty"]
        )

    def test_get_wishlist_with_items(self):

        WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        response = self.client.get(
            self.wishlist_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["total_items"],
            1,
        )

    def test_add_product_to_wishlist(self):

        response = self.client.post(
            self.add_wishlist_url,
            {
                "product_id": str(self.product.id),
                "notes": "Buy later",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["notes"],
            "Buy later",
        )

    def test_add_duplicate_wishlist_product(self):

        payload = {
            "product_id": str(self.product.id),
        }

        first = self.client.post(
            self.add_wishlist_url,
            payload,
            format="json",
        )

        second = self.client.post(
            self.add_wishlist_url,
            payload,
            format="json",
        )

        self.assertEqual(
            first.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            second.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            first.data["id"],
            second.data["id"],
        )

    def test_add_invalid_wishlist_product(self):

        response = self.client.post(
            self.add_wishlist_url,
            {
                "product_id": "invalid-uuid",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_wishlist_notes_above_maximum(self):

        response = self.client.post(
            self.add_wishlist_url,
            {
                "product_id": str(self.product.id),
                "notes": "A" * 501,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_add_out_of_stock_to_wishlist(self):

        self.inventory.quantity = 25
        self.inventory.save(
            update_fields=["quantity"]
        )

        response = self.client.post(
            self.add_wishlist_url,
            {
                "product_id": str(self.product.id),
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertFalse(
            response.data["is_available"]
        )

    # ======================================
    # Remove and Clear Wishlist API Tests
    # ======================================

    def test_remove_wishlist_item(self):

        item = WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        url = reverse(
            "cart:wishlist-item-detail",
            kwargs={"item_id": item.id},
        )

        response = self.client.delete(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        item.refresh_from_db()

        self.assertTrue(item.is_deleted)

    def test_remove_nonexistent_wishlist_item(self):

        url = reverse(
            "cart:wishlist-item-detail",
            kwargs={"item_id": uuid.uuid4()},
        )

        response = self.client.delete(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_clear_wishlist(self):

        WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        response = self.client.delete(
            self.clear_wishlist_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            WishlistItem.objects.filter(
                wishlist__user=self.customer,
                is_deleted=False,
            ).exists()
        )

    def test_clear_empty_wishlist(self):

        response = self.client.delete(
            self.clear_wishlist_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

    # ======================================
    # Move Wishlist to Cart API Tests
    # ======================================

    def test_move_wishlist_item_to_cart(self):

        item = WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        url = reverse(
            "cart:wishlist-move-to-cart",
            kwargs={"item_id": item.id},
        )

        response = self.client.post(
            url,
            {"quantity": 2},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["quantity"],
            2,
        )

        item.refresh_from_db()

        self.assertTrue(item.is_deleted)

    def test_move_with_default_quantity(self):

        item = WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        url = reverse(
            "cart:wishlist-move-to-cart",
            kwargs={"item_id": item.id},
        )

        response = self.client.post(
            url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["quantity"],
            1,
        )

    def test_move_with_insufficient_stock(self):

        item = WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        url = reverse(
            "cart:wishlist-move-to-cart",
            kwargs={"item_id": item.id},
        )

        response = self.client.post(
            url,
            {"quantity": 90},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        item.refresh_from_db()

        self.assertFalse(item.is_deleted)

        self.assertFalse(
            CartItem.objects.filter(
                cart__user=self.customer,
                is_deleted=False,
            ).exists()
        )

    def test_move_with_invalid_quantity(self):

        item = WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        url = reverse(
            "cart:wishlist-move-to-cart",
            kwargs={"item_id": item.id},
        )

        response = self.client.post(
            url,
            {"quantity": 0},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    # ======================================
    # Wishlist Summary API Tests
    # ======================================

    def test_empty_wishlist_summary(self):

        response = self.client.get(
            self.wishlist_summary_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(
            response.data["is_empty"]
        )

    def test_wishlist_summary_with_items(self):

        WishlistService.add_item(
            self.customer,
            self.product.id,
        )

        response = self.client.get(
            self.wishlist_summary_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["total_items"],
            1,
        )

    # ======================================
    # API Data Protection Tests
    # ======================================

    def test_client_cannot_override_price(self):

        response = self.client.post(
            self.add_cart_url,
            {
                "product_id": str(self.product.id),
                "quantity": 2,
                "price": "1.00",
                "selling_price": "1.00",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            Decimal(response.data["total_price"]),
            Decimal("120000.00"),
        )

    def test_cart_response_excludes_private_data(self):

        response = self.client.get(
            self.cart_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertNotIn("password", response.data)
        self.assertNotIn("email", response.data)
        self.assertNotIn("user", response.data)

    def test_unsupported_cart_method(self):

        response = self.client.put(
            self.cart_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
