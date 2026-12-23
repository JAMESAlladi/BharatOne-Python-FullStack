"""
BharatOne - Order Management Model Tests.
"""

from datetime import timedelta
from decimal import Decimal
from uuid import UUID

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from apps.orders.models import (
    ShippingAddress,
    Order,
    OrderItem,
    OrderStatusHistory,
    InventoryReservation,
    generate_order_number,
    default_reservation_expiry,
)


User = get_user_model()


class OrderModelTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        from apps.orders.tests.shipping_fixtures import create_test_shipping_zones
        create_test_shipping_zones()

        cls.customer = User.objects.create_user(
            username="order_customer",
            email="customer@example.com",
            password="TestPassword123!",
        )

        cls.seller = User.objects.create_user(
            username="order_seller",
            email="seller@example.com",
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
            subtotal=Decimal("2000.00"),
            discount_amount=Decimal("200.00"),
            tax_amount=Decimal("0.00"),
            shipping_charge=Decimal("0.00"),
            total_amount=Decimal("1800.00"),
        )

        cls.item = OrderItem.objects.create(
            order=cls.order,
            seller=cls.seller,
            product_name="Test Product",
            product_slug="test-product",
            product_sku="TEST-001",
            quantity=2,
            original_unit_price=Decimal("1000.00"),
            unit_price=Decimal("900.00"),
        )


class ShippingAddressTests(OrderModelTestCase):

    def test_address_creation(self):
        self.assertEqual(
            self.address.full_name,
            "Test Customer",
        )

    def test_address_owner(self):
        self.assertEqual(
            self.address.user,
            self.customer,
        )

    def test_address_city(self):
        self.assertEqual(
            self.address.city,
            "Hyderabad",
        )

    def test_address_country(self):
        self.assertEqual(
            self.address.country,
            "IN",
        )

    def test_default_address(self):
        self.assertTrue(self.address.is_default)

    def test_formatted_address(self):
        self.assertIn(
            "Hyderabad",
            self.address.formatted_address,
        )

    def test_address_uuid(self):
        self.assertIsInstance(
            self.address.id,
            UUID,
        )

    def test_address_active(self):
        self.assertTrue(self.address.is_active)

    def test_address_soft_delete(self):
        self.address.soft_delete()
        self.address.refresh_from_db()

        self.assertTrue(self.address.is_deleted)
        self.assertIsNotNone(
            self.address.deleted_at
        )

    def test_address_restore(self):
        self.address.soft_delete()
        self.address.restore()
        self.address.refresh_from_db()

        self.assertFalse(self.address.is_deleted)
        self.assertIsNone(
            self.address.deleted_at
        )


class OrderTests(OrderModelTestCase):

    def test_order_creation(self):
        self.assertEqual(
            self.order.user,
            self.customer,
        )

    def test_order_number_prefix(self):
        self.assertTrue(
            self.order.order_number.startswith("BO-")
        )

    def test_unique_generated_order_numbers(self):
        first = generate_order_number()
        second = generate_order_number()

        self.assertNotEqual(first, second)

    def test_order_uuid(self):
        self.assertIsInstance(
            self.order.id,
            UUID,
        )

    def test_order_idempotency_key(self):
        self.assertIsInstance(
            self.order.idempotency_key,
            UUID,
        )

    def test_default_order_status(self):
        self.assertEqual(
            self.order.status,
            Order.OrderStatus.PENDING,
        )

    def test_default_payment_status(self):
        self.assertEqual(
            self.order.payment_status,
            Order.PaymentStatus.PENDING,
        )

    def test_default_payment_method(self):
        self.assertEqual(
            self.order.payment_method,
            Order.PaymentMethod.COD,
        )

    def test_default_currency(self):
        self.assertEqual(
            self.order.currency,
            "INR",
        )

    def test_order_subtotal(self):
        self.assertEqual(
            self.order.subtotal,
            Decimal("2000.00"),
        )

    def test_order_discount(self):
        self.assertEqual(
            self.order.discount_amount,
            Decimal("200.00"),
        )

    def test_order_total(self):
        self.assertEqual(
            self.order.total_amount,
            Decimal("1800.00"),
        )

    def test_calculate_total(self):
        self.assertEqual(
            self.order.calculate_total(),
            Decimal("1800.00"),
        )

    def test_pending_order_not_paid(self):
        self.assertFalse(self.order.is_paid)

    def test_paid_order(self):
        self.order.payment_status = (
            Order.PaymentStatus.PAID
        )

        self.assertTrue(self.order.is_paid)

    def test_pending_order_can_cancel(self):
        self.assertTrue(self.order.can_cancel)

    def test_confirmed_order_can_cancel(self):
        self.order.status = (
            Order.OrderStatus.CONFIRMED
        )

        self.assertTrue(self.order.can_cancel)

    def test_shipped_order_cannot_cancel(self):
        self.order.status = (
            Order.OrderStatus.SHIPPED
        )

        self.assertFalse(self.order.can_cancel)

    def test_cancelled_order(self):
        self.order.status = (
            Order.OrderStatus.CANCELLED
        )

        self.assertTrue(self.order.is_cancelled)
        self.assertFalse(self.order.can_cancel)

    def test_delivered_order(self):
        self.order.status = (
            Order.OrderStatus.DELIVERED
        )

        self.assertTrue(self.order.is_delivered)
        self.assertFalse(self.order.can_cancel)


class OrderItemTests(OrderModelTestCase):

    def test_item_creation(self):
        self.assertEqual(
            self.item.product_name,
            "Test Product",
        )

    def test_item_order_relationship(self):
        self.assertEqual(
            self.item.order,
            self.order,
        )

    def test_item_seller_relationship(self):
        self.assertEqual(
            self.item.seller,
            self.seller,
        )

    def test_item_quantity(self):
        self.assertEqual(self.item.quantity, 2)

    def test_item_original_price(self):
        self.assertEqual(
            self.item.original_unit_price,
            Decimal("1000.00"),
        )

    def test_item_selling_price(self):
        self.assertEqual(
            self.item.unit_price,
            Decimal("900.00"),
        )

    def test_item_subtotal(self):
        self.assertEqual(
            self.item.subtotal,
            Decimal("2000.00"),
        )

    def test_item_discount_amount(self):
        self.assertEqual(
            self.item.discount_amount,
            Decimal("200.00"),
        )

    def test_item_total_amount(self):
        self.assertEqual(
            self.item.total_amount,
            Decimal("1800.00"),
        )

    def test_item_discount_percentage(self):
        self.assertEqual(
            self.item.discount_percentage,
            Decimal("10.00"),
        )

    def test_item_amount_recalculation(self):
        self.item.quantity = 3
        self.item.save()
        self.item.refresh_from_db()

        self.assertEqual(
            self.item.subtotal,
            Decimal("3000.00"),
        )

        self.assertEqual(
            self.item.total_amount,
            Decimal("2700.00"),
        )

        self.assertEqual(
            self.item.discount_amount,
            Decimal("300.00"),
        )


class OrderStatusHistoryTests(OrderModelTestCase):

    def test_initial_status_history(self):
        history = OrderStatusHistory.objects.create(
            order=self.order,
            previous_status="",
            new_status=Order.OrderStatus.PENDING,
        )

        self.assertTrue(history.is_initial_status)

    def test_status_transition_history(self):
        history = OrderStatusHistory.objects.create(
            order=self.order,
            previous_status=Order.OrderStatus.PENDING,
            new_status=Order.OrderStatus.CONFIRMED,
        )

        self.assertFalse(history.is_initial_status)

    def test_customer_visible_history(self):
        history = OrderStatusHistory.objects.create(
            order=self.order,
            new_status=Order.OrderStatus.PENDING,
        )

        self.assertTrue(
            history.is_customer_visible
        )

    def test_private_status_history(self):
        history = OrderStatusHistory.objects.create(
            order=self.order,
            previous_status=Order.OrderStatus.PENDING,
            new_status=Order.OrderStatus.CONFIRMED,
            is_customer_visible=False,
        )

        self.assertFalse(
            history.is_customer_visible
        )

    def test_status_history_order(self):
        history = OrderStatusHistory.objects.create(
            order=self.order,
            new_status=Order.OrderStatus.PENDING,
        )

        self.assertEqual(
            history.order,
            self.order,
        )


class InventoryReservationTests(TestCase):

    def test_default_reservation_expiry(self):
        before = timezone.now()
        expiry = default_reservation_expiry()
        after = timezone.now()

        self.assertGreaterEqual(
            expiry,
            before + timedelta(minutes=30),
        )

        self.assertLessEqual(
            expiry,
            after + timedelta(minutes=30),
        )

    def test_reserved_status(self):
        reservation = InventoryReservation(
            status="reserved",
            expires_at=timezone.now()
            + timedelta(minutes=30),
        )

        self.assertTrue(reservation.is_reserved)

    def test_confirmed_status(self):
        reservation = InventoryReservation(
            status="confirmed",
        )

        self.assertTrue(
            reservation.is_confirmed
        )

    def test_released_status(self):
        reservation = InventoryReservation(
            status="released",
        )

        self.assertTrue(
            reservation.is_released
        )

    def test_expired_reservation(self):
        reservation = InventoryReservation(
            status="reserved",
            expires_at=timezone.now()
            - timedelta(minutes=1),
        )

        self.assertTrue(reservation.is_expired)

    def test_valid_reservation(self):
        reservation = InventoryReservation(
            status="reserved",
            expires_at=timezone.now()
            + timedelta(minutes=30),
        )

        self.assertFalse(reservation.is_expired)

    def test_remaining_seconds(self):
        reservation = InventoryReservation(
            status="reserved",
            expires_at=timezone.now()
            + timedelta(minutes=30),
        )

        self.assertGreater(
            reservation.remaining_seconds,
            0,
        )

    def test_expired_remaining_seconds(self):
        reservation = InventoryReservation(
            status="reserved",
            expires_at=timezone.now()
            - timedelta(minutes=1),
        )

        self.assertEqual(
            reservation.remaining_seconds,
            0,
        )
