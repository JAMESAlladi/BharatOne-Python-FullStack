"""
BharatOne - Order Management Service Tests.
"""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.shipping.models import Shipment, ShippingZone

from apps.orders.models import (
    ShippingAddress,
    Order,
    OrderItem,
    OrderStatusHistory,
)

from apps.orders.services import (
    ShippingAddressService,
    OrderService,
)


User = get_user_model()


class OrderServiceTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        from apps.orders.tests.shipping_fixtures import create_test_shipping_zones
        create_test_shipping_zones()

        cls.customer = User.objects.create_user(
            username="service_customer",
            email="service.customer@example.com",
            password="TestPassword123!",
        )

        cls.other_customer = User.objects.create_user(
            username="other_customer",
            email="other.customer@example.com",
            password="TestPassword123!",
        )

        cls.seller = User.objects.create_user(
            username="service_seller",
            email="service.seller@example.com",
            password="TestPassword123!",
        )

        cls.seller.role = "seller"
        cls.seller.save(update_fields=["role"])

        cls.admin = User.objects.create_superuser(
            username="service_admin",
            email="service.admin@example.com",
            password="AdminPassword123!",
        )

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
            subtotal=Decimal("2000.00"),
            discount_amount=Decimal("200.00"),
            total_amount=Decimal("1800.00"),
        )

        cls.item = OrderItem.objects.create(
            order=cls.order,
            seller=cls.seller,
            product_name="Test Product",
            product_slug="test-product",
            product_sku="SERVICE-001",
            quantity=2,
            original_unit_price=Decimal("1000.00"),
            unit_price=Decimal("900.00"),
        )

    def get_address_data(self):

        return {
            "full_name": "New Customer Address",
            "phone_number": "+919876543211",
            "address_type": "work",
            "address_line_1": "Technology Park",
            "city": "Hyderabad",
            "state": "Telangana",
            "postal_code": "500081",
            "country": "IN",
        }


class ShippingAddressServiceTests(OrderServiceTestCase):

    def test_get_customer_addresses(self):

        addresses = ShippingAddressService.get_addresses(
            self.customer
        )

        self.assertEqual(addresses.count(), 1)

    def test_get_other_customer_addresses(self):

        addresses = ShippingAddressService.get_addresses(
            self.other_customer
        )

        self.assertEqual(addresses.count(), 0)

    def test_get_single_address(self):

        address = ShippingAddressService.get_address(
            self.customer,
            self.address.id,
        )

        self.assertEqual(address.id, self.address.id)

    def test_address_ownership_protection(self):

        with self.assertRaises(ValidationError):

            ShippingAddressService.get_address(
                self.other_customer,
                self.address.id,
            )

    def test_create_address(self):

        address = ShippingAddressService.create_address(
            self.customer,
            **self.get_address_data(),
        )

        self.assertEqual(address.user, self.customer)
        self.assertEqual(address.city, "Hyderabad")

    def test_first_address_is_default(self):

        address = ShippingAddressService.create_address(
            self.other_customer,
            **self.get_address_data(),
        )

        self.assertTrue(address.is_default)

    def test_second_address_not_default(self):

        address = ShippingAddressService.create_address(
            self.customer,
            **self.get_address_data(),
        )

        self.assertFalse(address.is_default)

    def test_create_new_default_address(self):

        data = self.get_address_data()
        data["is_default"] = True

        address = ShippingAddressService.create_address(
            self.customer,
            **data,
        )

        self.address.refresh_from_db()

        self.assertTrue(address.is_default)
        self.assertFalse(self.address.is_default)

    def test_update_address(self):

        address = ShippingAddressService.update_address(
            self.customer,
            self.address.id,
            city="Bengaluru",
            state="Karnataka",
            postal_code="560001",
        )

        self.assertEqual(address.city, "Bengaluru")
        self.assertEqual(address.state, "Karnataka")

    def test_update_other_customer_address(self):

        with self.assertRaises(ValidationError):

            ShippingAddressService.update_address(
                self.other_customer,
                self.address.id,
                city="Mumbai",
            )

    def test_set_default_address(self):

        address = ShippingAddressService.create_address(
            self.customer,
            **self.get_address_data(),
        )

        ShippingAddressService.set_default_address(
            self.customer,
            address.id,
        )

        address.refresh_from_db()
        self.address.refresh_from_db()

        self.assertTrue(address.is_default)
        self.assertFalse(self.address.is_default)

    def test_delete_address(self):

        ShippingAddressService.delete_address(
            self.customer,
            self.address.id,
        )

        self.address.refresh_from_db()

        self.assertTrue(self.address.is_deleted)
        self.assertFalse(self.address.is_default)

    def test_delete_other_customer_address(self):

        with self.assertRaises(ValidationError):

            ShippingAddressService.delete_address(
                self.other_customer,
                self.address.id,
            )

    def test_deleted_address_not_returned(self):

        ShippingAddressService.delete_address(
            self.customer,
            self.address.id,
        )

        addresses = ShippingAddressService.get_addresses(
            self.customer
        )

        self.assertEqual(addresses.count(), 0)

    def test_default_address_replacement(self):

        address = ShippingAddressService.create_address(
            self.customer,
            **self.get_address_data(),
        )

        ShippingAddressService.delete_address(
            self.customer,
            self.address.id,
        )

        address.refresh_from_db()

        self.assertTrue(address.is_default)

    def test_create_address_snapshot(self):
        snapshot = (
            ShippingAddressService.create_address_snapshot(
                self.customer,
                self.address,
    )
)
        
        
        self.assertEqual(snapshot["city"], "Hyderabad")
        self.assertEqual(snapshot["country"], "IN")

        self.assertIn(
            "formatted_address",
            snapshot,
        )

    def test_invalid_postal_code(self):

        data = self.get_address_data()
        data["postal_code"] = "123"

        with self.assertRaises(ValidationError):

            ShippingAddressService.create_address(
                self.customer,
                **data,
            )

    def test_invalid_phone_number(self):

        data = self.get_address_data()
        data["phone_number"] = "invalid"

        with self.assertRaises(ValidationError):

            ShippingAddressService.create_address(
                self.customer,
                **data,
            )


class OrderRetrievalServiceTests(OrderServiceTestCase):

    def test_get_customer_orders(self):

        orders = OrderService.get_orders(
            self.customer
        )

        self.assertEqual(orders.count(), 1)

    def test_get_other_customer_orders(self):

        orders = OrderService.get_orders(
            self.other_customer
        )

        self.assertEqual(orders.count(), 0)

    def test_get_order_by_id(self):

        order = OrderService.get_order(
            self.customer,
            self.order.id,
        )

        self.assertEqual(order.id, self.order.id)

    def test_get_order_by_number(self):

        order = OrderService.get_order_by_number(
            self.customer,
            self.order.order_number,
        )

        self.assertEqual(order.id, self.order.id)

    def test_order_ownership_protection(self):

        with self.assertRaises(ValidationError):

            OrderService.get_order(
                self.other_customer,
                self.order.id,
            )

    def test_order_number_ownership_protection(self):

        with self.assertRaises(ValidationError):

            OrderService.get_order_by_number(
                self.other_customer,
                self.order.order_number,
            )

    def test_get_order_items(self):

        items = OrderService.get_order_items(
            self.customer,
            self.order.id,
        )

        self.assertEqual(items.count(), 1)

    def test_order_items_ownership_protection(self):

        with self.assertRaises(ValidationError):

            OrderService.get_order_items(
                self.other_customer,
                self.order.id,
            )

    def test_deleted_order_not_returned(self):

        self.order.soft_delete()

        orders = OrderService.get_orders(
            self.customer
        )

        self.assertEqual(orders.count(), 0)

    def test_inactive_order_not_returned(self):

        self.order.deactivate()

        orders = OrderService.get_orders(
            self.customer
        )

        self.assertEqual(orders.count(), 0)

    def test_get_order_summary(self):

        summary = OrderService.get_order_summary(
            self.customer,
            self.order.id,
        )

        self.assertEqual(
            summary["total_amount"],
            Decimal("1800.00"),
        )

    def test_summary_total_items(self):

        summary = OrderService.get_order_summary(
            self.customer,
            self.order.id,
        )

        self.assertEqual(summary["total_items"], 2)

    def test_summary_discount_amount(self):

        summary = OrderService.get_order_summary(
            self.customer,
            self.order.id,
        )

        self.assertEqual(
            summary["discount_amount"],
            Decimal("200.00"),
        )

    def test_summary_currency(self):

        summary = OrderService.get_order_summary(
            self.customer,
            self.order.id,
        )

        self.assertEqual(summary["currency"], "INR")

    def test_summary_ownership_protection(self):

        with self.assertRaises(ValidationError):

            OrderService.get_order_summary(
                self.other_customer,
                self.order.id,
            )


class OrderHistoryServiceTests(OrderServiceTestCase):

    def test_customer_visible_history(self):

        OrderStatusHistory.objects.create(
            order=self.order,
            new_status=Order.OrderStatus.PENDING,
            is_customer_visible=True,
        )

        history = OrderService.get_order_history(
            self.customer,
            self.order.id,
        )

        self.assertEqual(history.count(), 1)

    def test_private_history_hidden(self):

        OrderStatusHistory.objects.create(
            order=self.order,
            previous_status=Order.OrderStatus.PENDING,
            new_status=Order.OrderStatus.CONFIRMED,
            is_customer_visible=False,
        )

        history = OrderService.get_order_history(
            self.customer,
            self.order.id,
        )

        self.assertEqual(history.count(), 0)

    def test_deleted_history_hidden(self):

        history = OrderStatusHistory.objects.create(
            order=self.order,
            new_status=Order.OrderStatus.PENDING,
        )

        history.soft_delete()

        results = OrderService.get_order_history(
            self.customer,
            self.order.id,
        )

        self.assertEqual(results.count(), 0)

    def test_history_ownership_protection(self):

        with self.assertRaises(ValidationError):

            OrderService.get_order_history(
                self.other_customer,
                self.order.id,
            )


class AdministratorOrderServiceTests(OrderServiceTestCase):

    def create_shipment(self, status, **overrides):
        fields = {
            "order": self.order,
            "shipping_zone": ShippingZone.objects.get(
                postal_code_prefix="500"
            ),
            "status": status,
            "currency": self.order.currency,
            "shipping_charge": self.order.shipping_charge,
            "shipping_address_snapshot": self.order.shipping_address_snapshot,
        }
        fields.update(overrides)
        return Shipment.objects.create(**fields)

    def test_fulfilment_requires_shipment(self):
        transitions = (
            (Order.OrderStatus.PROCESSING, Order.OrderStatus.PACKED),
            (Order.OrderStatus.PACKED, Order.OrderStatus.SHIPPED),
            (Order.OrderStatus.SHIPPED, Order.OrderStatus.OUT_FOR_DELIVERY),
            (Order.OrderStatus.OUT_FOR_DELIVERY, Order.OrderStatus.DELIVERED),
        )
        for previous_status, new_status in transitions:
            with self.subTest(new_status=new_status):
                self.order.status = previous_status
                self.order.save(update_fields=["status"])
                history_count = OrderStatusHistory.objects.filter(
                    order=self.order
                ).count()

                with self.assertRaisesMessage(
                    ValidationError, "A shipment is required"
                ):
                    OrderService.update_order_status(
                        self.admin, self.order.id, new_status
                    )

                self.order.refresh_from_db()
                self.assertEqual(self.order.status, previous_status)
                self.assertEqual(
                    OrderStatusHistory.objects.filter(order=self.order).count(),
                    history_count,
                )

    def test_fulfilment_rejects_mismatched_shipment(self):
        self.order.status = Order.OrderStatus.PACKED
        self.order.save(update_fields=["status"])
        self.create_shipment(Shipment.ShipmentStatus.PACKED)

        with self.assertRaisesMessage(
            ValidationError, "Shipment status does not permit"
        ):
            OrderService.update_order_status(
                self.admin, self.order.id, Order.OrderStatus.SHIPPED
            )
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.OrderStatus.PACKED)
        self.assertIsNone(self.order.shipped_at)

    def test_fulfilment_rejects_inactive_shipment(self):
        self.order.status = Order.OrderStatus.PACKED
        self.order.save(update_fields=["status"])
        self.create_shipment(
            Shipment.ShipmentStatus.PICKED_UP,
            is_active=False,
            picked_up_at=timezone.now(),
            shipped_at=timezone.now(),
        )
        with self.assertRaisesMessage(
            ValidationError, "A shipment is required"
        ):
            OrderService.update_order_status(
                self.admin, self.order.id, Order.OrderStatus.SHIPPED
            )


    def test_admin_update_order_status(self):

        self.order.status = Order.OrderStatus.CONFIRMED
        self.order.save(update_fields=["status"])

        order = OrderService.update_order_status(
            actor=self.admin,
            order_id=self.order.id,
            new_status=Order.OrderStatus.PROCESSING,
            notes="Processing started",
        )

        self.assertEqual(
            order.status,
            Order.OrderStatus.PROCESSING,
        )

    def test_customer_cannot_update_status(self):

        with self.assertRaises(ValidationError):

            OrderService.update_order_status(
                actor=self.customer,
                order_id=self.order.id,
                new_status=Order.OrderStatus.CONFIRMED,
            )

    def test_seller_cannot_update_status(self):

        with self.assertRaises(ValidationError):

            OrderService.update_order_status(
                actor=self.seller,
                order_id=self.order.id,
                new_status=Order.OrderStatus.CONFIRMED,
            )

    def test_inactive_admin_cannot_update_status(self):

        self.admin.is_active = False

        with self.assertRaises(ValidationError):

            OrderService.update_order_status(
                actor=self.admin,
                order_id=self.order.id,
                new_status=Order.OrderStatus.CONFIRMED,
            )

    def test_invalid_status_transition(self):

        with self.assertRaises(ValidationError):

            OrderService.update_order_status(
                actor=self.admin,
                order_id=self.order.id,
                new_status=Order.OrderStatus.DELIVERED,
            )

    def test_direct_confirmation_not_allowed(self):

        with self.assertRaises(ValidationError):

            OrderService.update_order_status(
                actor=self.admin,
                order_id=self.order.id,
                new_status=Order.OrderStatus.CONFIRMED,
            )

    def test_direct_cancellation_not_allowed(self):

        with self.assertRaises(ValidationError):

            OrderService.update_order_status(
                actor=self.admin,
                order_id=self.order.id,
                new_status=Order.OrderStatus.CANCELLED,
            )

    def test_shipped_timestamp(self):

        self.order.status = Order.OrderStatus.PACKED
        self.order.save(update_fields=["status"])
        self.create_shipment(
            Shipment.ShipmentStatus.PICKED_UP,
            picked_up_at=timezone.now(),
            shipped_at=timezone.now(),
        )

        order = OrderService.update_order_status(
            actor=self.admin,
            order_id=self.order.id,
            new_status=Order.OrderStatus.SHIPPED,
        )

        self.assertIsNotNone(order.shipped_at)

    def test_delivered_timestamp(self):

        self.order.status = (
            Order.OrderStatus.OUT_FOR_DELIVERY
        )

        self.order.save(update_fields=["status"])
        self.create_shipment(
            Shipment.ShipmentStatus.DELIVERED,
            delivered_at=timezone.now(),
        )

        order = OrderService.update_order_status(
            actor=self.admin,
            order_id=self.order.id,
            new_status=Order.OrderStatus.DELIVERED,
        )

        self.assertIsNotNone(order.delivered_at)
