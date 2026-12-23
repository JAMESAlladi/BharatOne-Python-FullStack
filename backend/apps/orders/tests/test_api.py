"""
BharatOne - Order Management REST API Tests.
"""

from decimal import Decimal
from uuid import uuid4

from django.contrib.auth import get_user_model

from rest_framework import status
from rest_framework.test import APITestCase

from apps.products.models import (
    Category,
    Brand,
    Product,
    Inventory,
)

from apps.cart.services import CartService

from apps.orders.models import (
    ShippingAddress,
    Order,
    InventoryReservation,
)

from apps.orders.checkout import CheckoutService


User = get_user_model()

BASE_URL = "/api/v1/commerce/"


class OrderAPITestCase(APITestCase):

    @classmethod
    def setUpTestData(cls):
        from apps.orders.tests.shipping_fixtures import create_test_shipping_zones
        create_test_shipping_zones()

        cls.customer = User.objects.create_user(
            username="api_customer",
            email="api.customer@example.com",
            password="TestPassword123!",
        )

        cls.other_customer = User.objects.create_user(
            username="api_other",
            email="api.other@example.com",
            password="TestPassword123!",
        )

        cls.seller = User.objects.create_user(
            username="api_seller",
            email="api.seller@example.com",
            password="TestPassword123!",
        )

        cls.seller.role = "seller"
        cls.seller.save(update_fields=["role"])

        cls.admin = User.objects.create_superuser(
            username="api_admin",
            email="api.admin@example.com",
            password="AdminPassword123!",
        )

        cls.category = Category.objects.create(
            name="Electronics",
            slug="api-electronics",
        )

        cls.brand = Brand.objects.create(
            name="API Brand",
            slug="api-brand",
        )

        cls.product = Product.objects.create(
            name="Test Smartphone",
            slug="api-smartphone",
            sku="API-001",
            short_description="Test smartphone",
            description="API test product",
            category=cls.category,
            brand=cls.brand,
            seller=cls.seller,
            price=Decimal("20000.00"),
            discount_price=Decimal("18000.00"),
            currency="INR",
            status=Product.Status.PUBLISHED,
        )

        cls.inventory = Inventory.objects.create(
            product=cls.product,
            quantity=100,
            reserved_quantity=0,
            low_stock_threshold=10,
            warehouse_location="Hyderabad",
        )

        cls.address = ShippingAddress.objects.create(
            user=cls.customer,
            full_name="API Customer",
            phone_number="+919876543210",
            address_type="home",
            address_line_1="Test Street",
            city="Hyderabad",
            state="Telangana",
            postal_code="500001",
            country="IN",
            is_default=True,
        )

    def setUp(self):

        self.client.force_authenticate(
            user=self.customer
        )

    def address_data(self):

        return {
            "full_name": "New Customer",
            "phone_number": "+919876543211",
            "address_type": "work",
            "address_line_1": "Technology Park",
            "city": "Hyderabad",
            "state": "Telangana",
            "postal_code": "500081",
            "country": "IN",
        }

    def checkout_data(self):

        return {
            "shipping_address_id": str(self.address.id),
            "idempotency_key": str(uuid4()),
            "payment_method": "cod",
            "customer_notes": "",
        }

    def add_cart_items(self):

        CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

    def create_order(self):

        self.add_cart_items()

        return CheckoutService.create_order(
            user=self.customer,
            shipping_address_id=self.address.id,
            idempotency_key=uuid4(),
            payment_method="cod",
        )


class ShippingAddressAPITests(OrderAPITestCase):

    def test_list_addresses(self):

        response = self.client.get(
            BASE_URL + "addresses/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data["count"], 1)

    def test_create_address(self):

        response = self.client.post(
            BASE_URL + "addresses/",
            self.address_data(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

    def test_get_address_detail(self):

        response = self.client.get(
            BASE_URL + f"addresses/{self.address.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["city"],
            "Hyderabad",
        )

    def test_update_address(self):

        response = self.client.patch(
            BASE_URL + f"addresses/{self.address.id}/",
            {"city": "Secunderabad"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["city"],
            "Secunderabad",
        )

    def test_delete_address(self):

        response = self.client.delete(
            BASE_URL + f"addresses/{self.address.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.address.refresh_from_db()

        self.assertTrue(self.address.is_deleted)

    def test_set_default_address(self):

        response = self.client.post(
            BASE_URL
            + f"addresses/{self.address.id}/default/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(response.data["is_default"])

    def test_invalid_postal_code(self):

        data = self.address_data()
        data["postal_code"] = "123"

        response = self.client.post(
            BASE_URL + "addresses/",
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_missing_address_fields(self):

        response = self.client.post(
            BASE_URL + "addresses/",
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_nonexistent_address(self):

        response = self.client.get(
            BASE_URL + f"addresses/{uuid4()}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_other_customer_address_denied(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.get(
            BASE_URL + f"addresses/{self.address.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )


class CheckoutAPITests(OrderAPITestCase):

    def test_successful_checkout(self):

        self.add_cart_items()

        response = self.client.post(
            BASE_URL + "checkout/",
            self.checkout_data(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["status"],
            "pending",
        )

    def test_checkout_total_amount(self):

        self.add_cart_items()

        response = self.client.post(
            BASE_URL + "checkout/",
            self.checkout_data(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            Decimal(str(response.data["total_amount"])),
            Decimal("36000.00"),
        )

    def test_checkout_creates_order(self):

        self.add_cart_items()

        response = self.client.post(
            BASE_URL + "checkout/",
            self.checkout_data(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            Order.objects.filter(
                user=self.customer
            ).count(),
            1,
        )

    def test_checkout_creates_reservation(self):

        self.add_cart_items()

        response = self.client.post(
            BASE_URL + "checkout/",
            self.checkout_data(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            InventoryReservation.objects.count(),
            1,
        )

    def test_empty_cart_checkout(self):

        response = self.client.post(
            BASE_URL + "checkout/",
            self.checkout_data(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_invalid_payment_method(self):

        self.add_cart_items()

        data = self.checkout_data()
        data["payment_method"] = "upi"

        response = self.client.post(
            BASE_URL + "checkout/",
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_missing_idempotency_key(self):

        self.add_cart_items()

        data = self.checkout_data()
        data.pop("idempotency_key")

        response = self.client.post(
            BASE_URL + "checkout/",
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_duplicate_checkout(self):

        self.add_cart_items()

        data = self.checkout_data()

        first = self.client.post(
            BASE_URL + "checkout/",
            data,
            format="json",
        )

        second = self.client.post(
            BASE_URL + "checkout/",
            data,
            format="json",
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)

        self.assertEqual(
            first.data["id"],
            second.data["id"],
        )

        self.assertEqual(
            Order.objects.count(),
            1,
        )

    def test_invalid_shipping_address(self):

        self.add_cart_items()

        data = self.checkout_data()
        data["shipping_address_id"] = str(uuid4())

        response = self.client.post(
            BASE_URL + "checkout/",
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_insufficient_inventory(self):

        self.add_cart_items()

        self.inventory.quantity = 1
        self.inventory.save(update_fields=["quantity"])

        response = self.client.post(
            BASE_URL + "checkout/",
            self.checkout_data(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(Order.objects.count(), 0)


class OrderRetrievalAPITests(OrderAPITestCase):

    def setUp(self):

        super().setUp()

        self.order = self.create_order()

    def test_list_orders(self):

        response = self.client.get(
            BASE_URL + "orders/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_get_order_detail(self):

        response = self.client.get(
            BASE_URL + f"orders/{self.order.id}/"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            str(response.data["id"]),
            str(self.order.id),
        )

    def test_get_order_by_number(self):

        response = self.client.get(
            BASE_URL
            + f"orders/number/{self.order.order_number}/"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["order_number"],
            self.order.order_number,
        )

    def test_get_order_items(self):

        response = self.client.get(
            BASE_URL + f"orders/{self.order.id}/items/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_get_order_history(self):

        response = self.client.get(
            BASE_URL + f"orders/{self.order.id}/history/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_get_order_summary(self):

        response = self.client.get(
            BASE_URL + f"orders/{self.order.id}/summary/"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["total_items"],
            2,
        )

    def test_nonexistent_order(self):

        response = self.client.get(
            BASE_URL + f"orders/{uuid4()}/"
        )

        self.assertEqual(response.status_code, 400)

    def test_other_customer_order_list_empty(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.get(
            BASE_URL + "orders/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)

    def test_other_customer_order_detail_denied(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.get(
            BASE_URL + f"orders/{self.order.id}/"
        )

        self.assertEqual(response.status_code, 400)

    def test_other_customer_order_summary_denied(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.get(
            BASE_URL + f"orders/{self.order.id}/summary/"
        )

        self.assertEqual(response.status_code, 400)


class OrderCancellationAPITests(OrderAPITestCase):

    def setUp(self):

        super().setUp()

        self.order = self.create_order()

        self.cancel_url = (
            BASE_URL + f"orders/{self.order.id}/cancel/"
        )

    def test_cancel_order(self):

        response = self.client.post(
            self.cancel_url,
            {"reason": "Ordered by mistake"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["status"],
            "cancelled",
        )

    def test_cancellation_releases_inventory(self):

        response = self.client.post(
            self.cancel_url,
            {"reason": "Ordered by mistake"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.reserved_quantity,
            0,
        )

        self.assertEqual(
            self.inventory.quantity,
            100,
        )

    def test_empty_cancellation_reason(self):

        response = self.client.post(
            self.cancel_url,
            {"reason": ""},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_other_customer_cancellation_denied(self):

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.post(
            self.cancel_url,
            {"reason": "Unauthorized request"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.status,
            Order.OrderStatus.PENDING,
        )

    def test_duplicate_cancellation(self):

        data = {"reason": "Ordered by mistake"}

        first = self.client.post(
            self.cancel_url,
            data,
            format="json",
        )

        second = self.client.post(
            self.cancel_url,
            data,
            format="json",
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)

        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.quantity,
            100,
        )

    def test_paid_order_cancellation_denied(self):

        self.order.payment_status = (
            Order.PaymentStatus.PAID
        )

        self.order.save(
            update_fields=["payment_status"]
        )

        response = self.client.post(
            self.cancel_url,
            {"reason": "Cancel paid order"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)


class AdministratorOrderAPITests(OrderAPITestCase):

    def setUp(self):

        super().setUp()

        self.order = self.create_order()

        self.confirm_url = (
            BASE_URL + f"admin/{self.order.id}/confirm/"
        )

        self.status_url = (
            BASE_URL + f"admin/{self.order.id}/status/"
        )

    def test_admin_confirm_order(self):

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.confirm_url
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["status"],
            "confirmed",
        )

    def test_admin_confirmation_deducts_stock(self):

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.confirm_url
        )

        self.assertEqual(response.status_code, 200)

        self.inventory.refresh_from_db()

        self.assertEqual(self.inventory.quantity, 98)
        self.assertEqual(
            self.inventory.reserved_quantity,
            0,
        )

    def test_customer_cannot_confirm_order(self):

        response = self.client.post(
            self.confirm_url
        )

        self.assertEqual(response.status_code, 403)

    def test_seller_cannot_confirm_order(self):

        self.client.force_authenticate(user=self.seller)

        response = self.client.post(
            self.confirm_url
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_update_order_status(self):

        self.client.force_authenticate(user=self.admin)

        confirmation = self.client.post(
            self.confirm_url
        )

        self.assertEqual(
            confirmation.status_code,
            200,
        )

        response = self.client.patch(
            self.status_url,
            {
                "new_status": "processing",
                "notes": "Processing started",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["status"],
            "processing",
        )

    def test_invalid_admin_status_transition(self):

        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.status_url,
            {"new_status": "delivered"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_customer_cannot_update_status(self):

        response = self.client.patch(
            self.status_url,
            {"new_status": "processing"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_inactive_admin_denied(self):

        self.admin.is_active = False

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.confirm_url
        )

        self.assertEqual(response.status_code, 403)


class OrderAPIAuthenticationTests(OrderAPITestCase):

    def test_anonymous_address_access(self):

        self.client.force_authenticate(user=None)

        response = self.client.get(
            BASE_URL + "addresses/"
        )

        self.assertEqual(response.status_code, 401)

    def test_anonymous_checkout(self):

        self.client.force_authenticate(user=None)

        response = self.client.post(
            BASE_URL + "checkout/",
            self.checkout_data(),
            format="json",
        )

        self.assertEqual(response.status_code, 401)

    def test_anonymous_order_list(self):

        self.client.force_authenticate(user=None)

        response = self.client.get(
            BASE_URL + "orders/"
        )

        self.assertEqual(response.status_code, 401)

    def test_seller_order_access_denied(self):

        self.client.force_authenticate(user=self.seller)

        response = self.client.get(
            BASE_URL + "orders/"
        )

        self.assertEqual(response.status_code, 403)

    def test_inactive_customer_denied(self):

        self.customer.is_active = False

        self.client.force_authenticate(
            user=self.customer
        )

        response = self.client.get(
            BASE_URL + "orders/"
        )

        self.assertEqual(response.status_code, 403)
