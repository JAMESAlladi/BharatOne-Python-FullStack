"""
BharatOne - Order Management Serializer Tests.
"""

from decimal import Decimal
from uuid import UUID, uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase, SimpleTestCase

from apps.orders.models import (
    ShippingAddress,
    Order,
    OrderItem,
    OrderStatusHistory,
)

from apps.orders.serializers import (
    ShippingAddressSerializer,
    CheckoutSerializer,
    OrderItemSerializer,
    OrderStatusHistorySerializer,
    OrderListSerializer,
    OrderDetailSerializer,
    OrderCancellationSerializer,
    OrderSummarySerializer,
    OrderStatusUpdateSerializer,
)

from apps.orders.services import OrderService


User = get_user_model()


class ShippingAddressSerializerTests(TestCase):

    def setUp(self):

        self.data = {
            "full_name": "Test Customer",
            "phone_number": "+919876543210",
            "address_type": "home",
            "address_line_1": "Test Street",
            "city": "Hyderabad",
            "state": "Telangana",
            "postal_code": "500001",
            "country": "IN",
            "is_default": True,
        }

    def test_valid_shipping_address(self):

        serializer = ShippingAddressSerializer(
            data=self.data
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

    def test_missing_full_name(self):

        self.data.pop("full_name")

        serializer = ShippingAddressSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("full_name", serializer.errors)

    def test_invalid_phone_number(self):

        self.data["phone_number"] = "invalid"

        serializer = ShippingAddressSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("phone_number", serializer.errors)

    def test_invalid_postal_code(self):

        self.data["postal_code"] = "123"

        serializer = ShippingAddressSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("postal_code", serializer.errors)

    def test_invalid_address_type(self):

        self.data["address_type"] = "invalid"

        serializer = ShippingAddressSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_invalid_country(self):

        self.data["country"] = "US"

        serializer = ShippingAddressSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_missing_city(self):

        self.data.pop("city")

        serializer = ShippingAddressSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_missing_state(self):

        self.data.pop("state")

        serializer = ShippingAddressSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_optional_address_line_two(self):

        serializer = ShippingAddressSerializer(
            data=self.data
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

    def test_read_only_address_id(self):

        serializer = ShippingAddressSerializer()

        self.assertTrue(
            serializer.fields["id"].read_only
        )

    def test_read_only_formatted_address(self):

        serializer = ShippingAddressSerializer()

        self.assertTrue(
            serializer.fields[
                "formatted_address"
            ].read_only
        )

    def test_partial_address_update(self):

        serializer = ShippingAddressSerializer(
            data={"city": "Mumbai"},
            partial=True,
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )


class CheckoutSerializerTests(SimpleTestCase):

    def setUp(self):

        self.data = {
            "shipping_address_id": str(uuid4()),
            "idempotency_key": str(uuid4()),
            "payment_method": "cod",
            "customer_notes": "Deliver carefully.",
        }

    def test_valid_checkout_request(self):

        serializer = CheckoutSerializer(
            data=self.data
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

    def test_missing_shipping_address(self):

        self.data.pop("shipping_address_id")

        serializer = CheckoutSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_invalid_shipping_address_uuid(self):

        self.data["shipping_address_id"] = "invalid"

        serializer = CheckoutSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_missing_idempotency_key(self):

        self.data.pop("idempotency_key")

        serializer = CheckoutSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_invalid_idempotency_key(self):

        self.data["idempotency_key"] = "invalid"

        serializer = CheckoutSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_zero_idempotency_key(self):

        self.data["idempotency_key"] = str(
            UUID(int=0)
        )

        serializer = CheckoutSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_unsupported_payment_method(self):

        self.data["payment_method"] = "upi"

        serializer = CheckoutSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_default_payment_method(self):

        self.data.pop("payment_method")

        serializer = CheckoutSerializer(
            data=self.data
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

        self.assertEqual(
            serializer.validated_data["payment_method"],
            "cod",
        )

    def test_optional_customer_notes(self):

        self.data.pop("customer_notes")

        serializer = CheckoutSerializer(
            data=self.data
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

    def test_empty_customer_notes(self):

        self.data["customer_notes"] = ""

        serializer = CheckoutSerializer(
            data=self.data
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

    def test_excessive_customer_notes(self):

        self.data["customer_notes"] = "A" * 1001

        serializer = CheckoutSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_validated_uuid_type(self):

        serializer = CheckoutSerializer(
            data=self.data
        )

        self.assertTrue(serializer.is_valid())

        self.assertIsInstance(
            serializer.validated_data["idempotency_key"],
            UUID,
        )


class OrderSerializerTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        from apps.orders.tests.shipping_fixtures import create_test_shipping_zones
        create_test_shipping_zones()

        cls.customer = User.objects.create_user(
            username="serializer_customer",
            email="serializer.customer@example.com",
            password="TestPassword123!",
        )

        cls.seller = User.objects.create_user(
            username="serializer_seller",
            email="serializer.seller@example.com",
            password="TestPassword123!",
        )

        cls.seller.role = "seller"
        cls.seller.save(update_fields=["role"])

        cls.address = ShippingAddress.objects.create(
            user=cls.customer,
            full_name="Test Customer",
            phone_number="+919876543210",
            address_type="home",
            address_line_1="Test Street",
            city="Hyderabad",
            state="Telangana",
            postal_code="500001",
            country="IN",
            is_default=True,
        )

        cls.order = Order.objects.create(
            user=cls.customer,
            shipping_address=cls.address,
            shipping_address_snapshot={
                "city": "Hyderabad",
                "country": "IN",
            },
            subtotal=Decimal("2000.00"),
            discount_amount=Decimal("200.00"),
            total_amount=Decimal("1800.00"),
        )

        cls.item = OrderItem.objects.create(
            order=cls.order,
            seller=cls.seller,
            product_name="Test Product",
            product_slug="test-product",
            product_sku="SER-001",
            quantity=2,
            original_unit_price=Decimal("1000.00"),
            unit_price=Decimal("900.00"),
        )

        cls.history = OrderStatusHistory.objects.create(
            order=cls.order,
            previous_status="",
            new_status=Order.OrderStatus.PENDING,
            is_customer_visible=True,
        )


class OrderItemSerializerTests(OrderSerializerTestCase):

    def test_item_product_name(self):

        data = OrderItemSerializer(self.item).data

        self.assertEqual(
            data["product_name"],
            "Test Product",
        )

    def test_item_quantity(self):

        data = OrderItemSerializer(self.item).data

        self.assertEqual(data["quantity"], 2)

    def test_item_unit_price(self):

        data = OrderItemSerializer(self.item).data

        self.assertEqual(
            Decimal(str(data["unit_price"])),
            Decimal("900.00"),
        )

    def test_item_total_amount(self):

        data = OrderItemSerializer(self.item).data

        self.assertEqual(
            Decimal(str(data["total_amount"])),
            Decimal("1800.00"),
        )

    def test_item_discount_percentage(self):

        data = OrderItemSerializer(self.item).data

        self.assertEqual(
            Decimal(str(data["discount_percentage"])),
            Decimal("10.00"),
        )

    def test_item_price_read_only(self):

        serializer = OrderItemSerializer()

        self.assertTrue(
            serializer.fields["unit_price"].read_only
        )


class OrderListSerializerTests(OrderSerializerTestCase):

    def test_order_number(self):

        data = OrderListSerializer(self.order).data

        self.assertEqual(
            data["order_number"],
            self.order.order_number,
        )

    def test_order_status(self):

        data = OrderListSerializer(self.order).data

        self.assertEqual(data["status"], "pending")

    def test_payment_status(self):

        data = OrderListSerializer(self.order).data

        self.assertEqual(
            data["payment_status"],
            "pending",
        )

    def test_order_total_items(self):

        data = OrderListSerializer(self.order).data

        self.assertEqual(data["total_items"], 2)

    def test_order_total_amount(self):

        data = OrderListSerializer(self.order).data

        self.assertEqual(
            Decimal(str(data["total_amount"])),
            Decimal("1800.00"),
        )

    def test_order_can_cancel(self):

        data = OrderListSerializer(self.order).data

        self.assertTrue(data["can_cancel"])

    def test_order_currency(self):

        data = OrderListSerializer(self.order).data

        self.assertEqual(data["currency"], "INR")

    def test_order_list_excludes_address_snapshot(self):

        data = OrderListSerializer(self.order).data

        self.assertNotIn(
            "shipping_address_snapshot",
            data,
        )


class OrderDetailSerializerTests(OrderSerializerTestCase):

    def test_order_contains_items(self):

        data = OrderDetailSerializer(self.order).data

        self.assertEqual(len(data["items"]), 1)

    def test_order_contains_status_history(self):

        data = OrderDetailSerializer(self.order).data

        self.assertEqual(
            len(data["status_history"]),
            1,
        )

    def test_shipping_address_snapshot(self):

        data = OrderDetailSerializer(self.order).data

        self.assertEqual(
            data["shipping_address_snapshot"]["city"],
            "Hyderabad",
        )

    def test_order_is_not_paid(self):

        data = OrderDetailSerializer(self.order).data

        self.assertFalse(data["is_paid"])

    def test_order_is_not_cancelled(self):

        data = OrderDetailSerializer(self.order).data

        self.assertFalse(data["is_cancelled"])

    def test_order_is_not_delivered(self):

        data = OrderDetailSerializer(self.order).data

        self.assertFalse(data["is_delivered"])

    def test_private_history_excluded(self):

        OrderStatusHistory.objects.create(
            order=self.order,
            previous_status=Order.OrderStatus.PENDING,
            new_status=Order.OrderStatus.CONFIRMED,
            is_customer_visible=False,
            notes="Internal administrator note",
        )

        data = OrderDetailSerializer(self.order).data

        self.assertEqual(
            len(data["status_history"]),
            1,
        )

    def test_deleted_order_item_excluded(self):

        self.item.soft_delete()

        data = OrderDetailSerializer(self.order).data

        self.assertEqual(len(data["items"]), 0)

    def test_deleted_history_excluded(self):

        self.history.soft_delete()

        data = OrderDetailSerializer(self.order).data

        self.assertEqual(
            len(data["status_history"]),
            0,
        )


class OrderStatusHistorySerializerTests(
    OrderSerializerTestCase
):

    def test_history_new_status(self):

        data = OrderStatusHistorySerializer(
            self.history
        ).data

        self.assertEqual(
            data["new_status"],
            "pending",
        )

    def test_history_status_description(self):

        data = OrderStatusHistorySerializer(
            self.history
        ).data

        self.assertTrue(
            data["status_description"]
        )

    def test_history_excludes_internal_metadata(self):

        data = OrderStatusHistorySerializer(
            self.history
        ).data

        self.assertNotIn("metadata", data)


class OrderCancellationSerializerTests(SimpleTestCase):

    def test_valid_cancellation_reason(self):

        serializer = OrderCancellationSerializer(
            data={"reason": "Ordered by mistake"}
        )

        self.assertTrue(serializer.is_valid())

    def test_missing_cancellation_reason(self):

        serializer = OrderCancellationSerializer(
            data={}
        )

        self.assertFalse(serializer.is_valid())

    def test_empty_cancellation_reason(self):

        serializer = OrderCancellationSerializer(
            data={"reason": ""}
        )

        self.assertFalse(serializer.is_valid())

    def test_whitespace_cancellation_reason(self):

        serializer = OrderCancellationSerializer(
            data={"reason": "   "}
        )

        self.assertFalse(serializer.is_valid())

    def test_maximum_cancellation_reason(self):

        serializer = OrderCancellationSerializer(
            data={"reason": "A" * 1000}
        )

        self.assertTrue(serializer.is_valid())

    def test_excessive_cancellation_reason(self):

        serializer = OrderCancellationSerializer(
            data={"reason": "A" * 1001}
        )

        self.assertFalse(serializer.is_valid())


class OrderSummarySerializerTests(OrderSerializerTestCase):

    def get_summary(self):

        summary = OrderService.get_order_summary(
            self.customer,
            self.order.id,
        )

        return OrderSummarySerializer(summary).data

    def test_summary_order_id(self):

        data = self.get_summary()

        self.assertEqual(
            str(data["order_id"]),
            str(self.order.id),
        )

    def test_summary_total_items(self):

        data = self.get_summary()

        self.assertEqual(data["total_items"], 2)

    def test_summary_total_amount(self):

        data = self.get_summary()

        self.assertEqual(
            Decimal(str(data["total_amount"])),
            Decimal("1800.00"),
        )

    def test_summary_discount_amount(self):

        data = self.get_summary()

        self.assertEqual(
            Decimal(str(data["discount_amount"])),
            Decimal("200.00"),
        )


class OrderStatusUpdateSerializerTests(SimpleTestCase):

    def test_valid_status_update(self):

        serializer = OrderStatusUpdateSerializer(
            data={
                "new_status": "processing",
                "notes": "Processing started",
            }
        )

        self.assertTrue(serializer.is_valid())

    def test_invalid_order_status(self):

        serializer = OrderStatusUpdateSerializer(
            data={"new_status": "invalid"}
        )

        self.assertFalse(serializer.is_valid())

    def test_missing_order_status(self):

        serializer = OrderStatusUpdateSerializer(
            data={}
        )

        self.assertFalse(serializer.is_valid())

    def test_optional_status_notes(self):

        serializer = OrderStatusUpdateSerializer(
            data={"new_status": "processing"}
        )

        self.assertTrue(serializer.is_valid())

    def test_excessive_status_notes(self):

        serializer = OrderStatusUpdateSerializer(
            data={
                "new_status": "processing",
                "notes": "A" * 1001,
            }
        )

        self.assertFalse(serializer.is_valid())
