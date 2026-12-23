"""
BharatOne Shopping Cart and Wishlist Security Tests.
"""

import uuid

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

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


class CartPermissionTests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.customer = User.objects.create_user(
            username="security_customer",
            email="security.customer@example.com",
            password="CustomerTestPassword123!",
        )

        cls.other_customer = User.objects.create_user(
            username="security_other",
            email="security.other@example.com",
            password="OtherTestPassword123!",
        )

        cls.seller = User.objects.create_user(
            username="security_seller",
            email="security.seller@example.com",
            password="SellerTestPassword123!",
        )

        cls.seller.role = "seller"
        cls.seller.save(update_fields=["role"])

        cls.admin = User.objects.create_superuser(
            username="security_admin",
            email="security.admin@example.com",
            password="AdminTestPassword123!",
        )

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

        cls.wishlist_item = WishlistService.add_item(
            cls.customer,
            cls.product.id,
            "Buy later",
        )

    def setUp(self):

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

        self.cart_item_url = reverse(
            "cart:cart-item-detail",
            kwargs={"item_id": self.cart_item.id},
        )

        self.wishlist_item_url = reverse(
            "cart:wishlist-item-detail",
            kwargs={
                "item_id": self.wishlist_item.id
            },
        )

        self.move_to_cart_url = reverse(
            "cart:wishlist-move-to-cart",
            kwargs={
                "item_id": self.wishlist_item.id
            },
        )

    # ======================================
    # Guest Authentication Tests
    # ======================================

    def test_guest_cannot_view_cart(self):

        response = self.client.get(self.cart_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_guest_cannot_add_cart_item(self):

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
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_guest_cannot_update_cart_item(self):

        response = self.client.patch(
            self.cart_item_url,
            {"quantity": 5},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_guest_cannot_delete_cart_item(self):

        response = self.client.delete(
            self.cart_item_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_guest_cannot_clear_cart(self):

        response = self.client.delete(
            self.clear_cart_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_guest_cannot_view_cart_summary(self):

        response = self.client.get(
            self.cart_summary_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_guest_cannot_view_wishlist(self):

        response = self.client.get(
            self.wishlist_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_guest_cannot_add_wishlist_item(self):

        response = self.client.post(
            self.add_wishlist_url,
            {
                "product_id": str(self.product.id),
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_guest_cannot_remove_wishlist_item(self):

        response = self.client.delete(
            self.wishlist_item_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_guest_cannot_clear_wishlist(self):

        response = self.client.delete(
            self.clear_wishlist_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_guest_cannot_move_wishlist_item(self):

        response = self.client.post(
            self.move_to_cart_url,
            {"quantity": 1},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_guest_cannot_view_wishlist_summary(self):

        response = self.client.get(
            self.wishlist_summary_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    # ======================================
    # JWT Authentication Tests
    # ======================================

    def test_valid_customer_access_token(self):

        refresh = RefreshToken.for_user(
            self.customer
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f"Bearer {refresh.access_token}"
            )
        )

        response = self.client.get(self.cart_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_invalid_access_token(self):

        self.client.credentials(
            HTTP_AUTHORIZATION="Bearer invalid-token"
        )

        response = self.client.get(self.cart_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_refresh_token_cannot_access_cart(self):

        refresh = RefreshToken.for_user(
            self.customer
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {refresh}"
        )

        response = self.client.get(self.cart_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_expired_access_token(self):

        refresh = RefreshToken.for_user(
            self.customer
        )

        access = refresh.access_token
        access["exp"] = 1

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {access}"
        )

        response = self.client.get(self.cart_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_inactive_customer_jwt_denied(self):

        refresh = RefreshToken.for_user(
            self.customer
        )

        self.customer.is_active = False

        self.customer.save(
            update_fields=["is_active"]
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f"Bearer {refresh.access_token}"
            )
        )

        response = self.client.get(self.cart_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    # ======================================
    # Role-Based Access Control Tests
    # ======================================

    def test_customer_can_access_cart(self):

        self.client.force_authenticate(
            user=self.customer
        )

        response = self.client.get(self.cart_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_customer_can_access_wishlist(self):

        self.client.force_authenticate(
            user=self.customer
        )

        response = self.client.get(
            self.wishlist_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_seller_cannot_access_cart(self):

        self.client.force_authenticate(
            user=self.seller
        )

        response = self.client.get(self.cart_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_seller_cannot_access_wishlist(self):

        self.client.force_authenticate(
            user=self.seller
        )

        response = self.client.get(
            self.wishlist_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_cannot_access_cart_api(self):

        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.get(self.cart_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_all_non_customer_roles_denied(self):

        roles = [
            "seller",
            "employer",
            "restaurant_manager",
            "hotel_manager",
            "healthcare_provider",
            "support_agent",
            "administrator",
        ]

        for role in roles:

            with self.subTest(role=role):

                self.other_customer.role = role

                self.client.force_authenticate(
                    user=self.other_customer
                )

                response = self.client.get(
                    self.cart_url
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN,
                )

    def test_inactive_customer_permission_denied(self):

        self.customer.is_active = False

        self.client.force_authenticate(
            user=self.customer
        )

        response = self.client.get(self.cart_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    # ======================================
    # Customer Data Isolation Tests
    # ======================================

    def test_customer_cannot_view_another_cart(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.get(self.cart_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["total_items"],
            0,
        )

        self.assertNotEqual(
            response.data["id"],
            str(self.cart_item.cart_id),
        )

    def test_customer_cannot_update_another_cart_item(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.patch(
            self.cart_item_url,
            {"quantity": 10},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.cart_item.refresh_from_db()

        self.assertEqual(
            self.cart_item.quantity,
            2,
        )

    def test_customer_cannot_delete_another_cart_item(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.delete(
            self.cart_item_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.cart_item.refresh_from_db()

        self.assertFalse(
            self.cart_item.is_deleted
        )

    def test_clear_cart_does_not_affect_other_customer(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.delete(
            self.clear_cart_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.cart_item.refresh_from_db()

        self.assertFalse(
            self.cart_item.is_deleted
        )

    def test_customer_cannot_view_another_wishlist(self):

        self.client.force_authenticate(
            user=self.other_customer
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
            0,
        )

    def test_customer_cannot_delete_another_wishlist_item(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.delete(
            self.wishlist_item_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.wishlist_item.refresh_from_db()

        self.assertFalse(
            self.wishlist_item.is_deleted
        )

    def test_customer_cannot_move_another_wishlist_item(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.post(
            self.move_to_cart_url,
            {"quantity": 1},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.wishlist_item.refresh_from_db()

        self.assertFalse(
            self.wishlist_item.is_deleted
        )

        self.assertFalse(
            CartItem.objects.filter(
                cart__user=self.other_customer,
                is_deleted=False,
            ).exists()
        )

    def test_clear_wishlist_does_not_affect_other_customer(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.delete(
            self.clear_wishlist_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.wishlist_item.refresh_from_db()

        self.assertFalse(
            self.wishlist_item.is_deleted
        )

    # ======================================
    # Request Manipulation Tests
    # ======================================

    def test_customer_cannot_override_user_id(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.post(
            self.add_cart_url,
            {
                "product_id": str(self.product.id),
                "quantity": 1,
                "user_id": self.customer.id,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        item = CartItem.objects.get(
            id=response.data["id"]
        )

        self.assertEqual(
            item.cart.user_id,
            self.other_customer.id,
        )

        self.cart_item.refresh_from_db()

        self.assertEqual(
            self.cart_item.quantity,
            2,
        )

    def test_customer_cannot_override_price(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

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

    def test_foreign_and_missing_items_return_same_error(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        foreign_response = self.client.delete(
            self.cart_item_url
        )

        missing_url = reverse(
            "cart:cart-item-detail",
            kwargs={"item_id": uuid.uuid4()},
        )

        missing_response = self.client.delete(
            missing_url
        )

        self.assertEqual(
            foreign_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            missing_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            foreign_response.data,
            missing_response.data,
        )
