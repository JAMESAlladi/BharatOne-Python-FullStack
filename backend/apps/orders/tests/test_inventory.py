"""
BharatOne - Inventory Reservation Service Tests.
"""

from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.products.models import (
    Category,
    Brand,
    Product,
    Inventory,
)

from apps.cart.services import CartService
from apps.integrations.cancellation import ShipmentCancellationService
from apps.shipping.models import DeliveryPartner, Shipment, ShipmentTrackingEvent
from apps.shipping.services import ShipmentService
from apps.shipping.assignments import DeliveryAssignmentService

from apps.orders.models import (
    ShippingAddress,
    Order,
    OrderStatusHistory,
    InventoryReservation,
)

from apps.orders.checkout import CheckoutService
from apps.orders.inventory import InventoryReservationService


User = get_user_model()


class InventoryServiceTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        from apps.orders.tests.shipping_fixtures import create_test_shipping_zones
        create_test_shipping_zones()

        cls.customer = User.objects.create_user(
            username="inventory_customer",
            email="inventory.customer@example.com",
            password="TestPassword123!",
        )

        cls.other_customer = User.objects.create_user(
            username="inventory_other",
            email="inventory.other@example.com",
            password="TestPassword123!",
        )

        cls.seller = User.objects.create_user(
            username="inventory_seller",
            email="inventory.seller@example.com",
            password="TestPassword123!",
        )

        cls.seller.role = "seller"
        cls.seller.save(update_fields=["role"])

        cls.admin = User.objects.create_superuser(
            username="inventory_admin",
            email="inventory.admin@example.com",
            password="AdminPassword123!",
        )

        cls.category = Category.objects.create(
            name="Electronics",
            slug="inventory-electronics",
        )

        cls.brand = Brand.objects.create(
            name="Inventory Brand",
            slug="inventory-brand",
        )

        cls.product = Product.objects.create(
            name="Test Laptop",
            slug="inventory-laptop",
            sku="INV-001",
            short_description="Test laptop",
            description="Inventory test product",
            category=cls.category,
            brand=cls.brand,
            seller=cls.seller,
            price=Decimal("50000.00"),
            discount_price=Decimal("45000.00"),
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
            full_name="Inventory Customer",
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

        CartService.add_item(
            self.customer,
            self.product.id,
            5,
        )

        self.order = CheckoutService.create_order(
            user=self.customer,
            shipping_address_id=self.address.id,
            idempotency_key=uuid4(),
            payment_method="cod",
        )

        self.reservation = (
            InventoryReservation.objects.get(
                order=self.order
            )
        )

        self.inventory.refresh_from_db()

    def confirm_order(self):

        return InventoryReservationService.confirm_order(
            actor=self.admin,
            order_id=self.order.id,
        )

    def cancel_order(self):

        return InventoryReservationService.cancel_order(
            user=self.customer,
            order_id=self.order.id,
            reason="Customer requested cancellation",
        )

    def expire_reservation(self):

        now = timezone.now()

        InventoryReservation.objects.filter(
            pk=self.reservation.pk
        ).update(
            reserved_at=now - timedelta(minutes=40),
            expires_at=now - timedelta(minutes=10),
        )

        self.reservation.refresh_from_db()


class InventoryReservationCreationTests(
    InventoryServiceTestCase
):

    def test_reservation_created(self):

        self.assertIsNotNone(self.reservation.id)

    def test_reservation_order(self):

        self.assertEqual(
            self.reservation.order,
            self.order,
        )

    def test_reservation_inventory(self):

        self.assertEqual(
            self.reservation.inventory,
            self.inventory,
        )

    def test_reservation_quantity(self):

        self.assertEqual(
            self.reservation.quantity,
            5,
        )

    def test_initial_reservation_status(self):

        self.assertEqual(
            self.reservation.status,
            InventoryReservation.ReservationStatus.RESERVED,
        )

    def test_reserved_stock_quantity(self):

        self.assertEqual(
            self.inventory.reserved_quantity,
            5,
        )

    def test_physical_stock_unchanged(self):

        self.assertEqual(
            self.inventory.quantity,
            100,
        )

    def test_available_stock(self):

        available = (
            self.inventory.quantity
            - self.inventory.reserved_quantity
        )

        self.assertEqual(available, 95)

    def test_reservation_not_expired(self):

        self.assertFalse(
            self.reservation.is_expired
        )

    def test_duplicate_reservation_rejected(self):

        with self.assertRaises(ValidationError):

            InventoryReservationService.reserve_order(
                self.order
            )

        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.reserved_quantity,
            5,
        )


class InventoryConfirmationTests(
    InventoryServiceTestCase
):

    def test_confirm_order(self):

        order = self.confirm_order()

        self.assertEqual(
            order.status,
            Order.OrderStatus.CONFIRMED,
        )

    def test_unpaid_online_order_cannot_be_confirmed(self):

        self.order.payment_method = Order.PaymentMethod.CARD
        self.order.save(update_fields=["payment_method"])

        with self.assertRaises(ValidationError):
            self.confirm_order()

        self.order.refresh_from_db()
        self.reservation.refresh_from_db()
        self.inventory.refresh_from_db()

        self.assertEqual(
            self.order.status,
            Order.OrderStatus.PENDING,
        )
        self.assertTrue(self.reservation.is_reserved)
        self.assertEqual(self.inventory.quantity, 100)
        self.assertEqual(self.inventory.reserved_quantity, 5)

    def test_order_confirmation_timestamp(self):

        order = self.confirm_order()

        self.assertIsNotNone(order.confirmed_at)

    def test_reservation_confirmed(self):

        self.confirm_order()
        self.reservation.refresh_from_db()

        self.assertEqual(
            self.reservation.status,
            InventoryReservation.ReservationStatus.CONFIRMED,
        )

    def test_reservation_confirmation_timestamp(self):

        self.confirm_order()
        self.reservation.refresh_from_db()

        self.assertIsNotNone(
            self.reservation.confirmed_at
        )

    def test_stock_deducted_after_confirmation(self):

        self.confirm_order()
        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.quantity,
            95,
        )

    def test_reserved_quantity_cleared(self):

        self.confirm_order()
        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.reserved_quantity,
            0,
        )

    def test_confirmation_history_created(self):

        self.confirm_order()

        history = OrderStatusHistory.objects.filter(
            order=self.order,
            new_status=Order.OrderStatus.CONFIRMED,
        )

        self.assertTrue(history.exists())

    def test_duplicate_confirmation_safe(self):

        self.confirm_order()
        self.confirm_order()

        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.quantity,
            95,
        )

        self.assertEqual(
            self.inventory.reserved_quantity,
            0,
        )

    def test_customer_cannot_confirm_order(self):

        with self.assertRaises(ValidationError):

            InventoryReservationService.confirm_order(
                actor=self.customer,
                order_id=self.order.id,
            )

    def test_seller_cannot_confirm_order(self):

        with self.assertRaises(ValidationError):

            InventoryReservationService.confirm_order(
                actor=self.seller,
                order_id=self.order.id,
            )

    def test_inactive_admin_cannot_confirm_order(self):

        self.admin.is_active = False

        with self.assertRaises(ValidationError):

            InventoryReservationService.confirm_order(
                actor=self.admin,
                order_id=self.order.id,
            )

    def test_expired_reservation_cannot_confirm(self):

        self.expire_reservation()

        with self.assertRaises(ValidationError):

            self.confirm_order()

        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.quantity,
            100,
        )


class InventoryCancellationTests(
    InventoryServiceTestCase
):

    def test_cancel_pending_order(self):

        order = self.cancel_order()

        self.assertEqual(
            order.status,
            Order.OrderStatus.CANCELLED,
        )

    def test_cancellation_timestamp(self):

        order = self.cancel_order()

        self.assertIsNotNone(
            order.cancelled_at
        )

    def test_cancellation_reason(self):

        order = self.cancel_order()

        self.assertEqual(
            order.cancellation_reason,
            "Customer requested cancellation",
        )

    def test_pending_reservation_released(self):

        self.cancel_order()
        self.reservation.refresh_from_db()

        self.assertEqual(
            self.reservation.status,
            InventoryReservation.ReservationStatus.RELEASED,
        )

    def test_pending_reserved_stock_released(self):

        self.cancel_order()
        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.reserved_quantity,
            0,
        )

    def test_pending_physical_stock_preserved(self):

        self.cancel_order()
        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.quantity,
            100,
        )

    def test_cancel_confirmed_order(self):

        self.confirm_order()

        order = self.cancel_order()

        self.assertEqual(
            order.status,
            Order.OrderStatus.CANCELLED,
        )

    def test_confirmed_stock_restored(self):

        self.confirm_order()
        self.cancel_order()

        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.quantity,
            100,
        )

        self.assertEqual(
            self.inventory.reserved_quantity,
            0,
        )

    def test_duplicate_cancellation_safe(self):

        self.confirm_order()

        self.cancel_order()
        self.cancel_order()

        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.quantity,
            100,
        )

    def test_cancellation_history_created(self):

        self.cancel_order()

        history = OrderStatusHistory.objects.filter(
            order=self.order,
            new_status=Order.OrderStatus.CANCELLED,
        )

        self.assertEqual(history.count(), 1)

    def test_other_customer_cannot_cancel(self):

        with self.assertRaises(ValidationError):

            InventoryReservationService.cancel_order(
                user=self.other_customer,
                order_id=self.order.id,
                reason="Unauthorized cancellation",
            )

    def test_empty_cancellation_reason_rejected(self):

        with self.assertRaises(ValidationError):

            InventoryReservationService.cancel_order(
                user=self.customer,
                order_id=self.order.id,
                reason="",
            )

    def test_paid_order_cancellation_rejected(self):

        self.order.payment_status = (
            Order.PaymentStatus.PAID
        )

        self.order.save(
            update_fields=["payment_status"]
        )

        with self.assertRaises(ValidationError):

            self.cancel_order()

    def test_shipped_order_cancellation_rejected(self):

        self.confirm_order()

        self.order.refresh_from_db()

        self.order.status = (
            Order.OrderStatus.SHIPPED
        )

        self.order.save(update_fields=["status"])

        with self.assertRaises(ValidationError):

            self.cancel_order()

    def test_failed_cancellation_preserves_stock(self):

        with self.assertRaises(ValidationError):

            InventoryReservationService.cancel_order(
                user=self.other_customer,
                order_id=self.order.id,
                reason="Unauthorized request",
            )

        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.quantity,
            100,
        )

        self.assertEqual(
            self.inventory.reserved_quantity,
            5,
        )


class InventoryExpiryTests(
    InventoryServiceTestCase
):

    def test_expired_reservation_detected(self):

        self.expire_reservation()

        self.assertTrue(
            self.reservation.is_expired
        )

    def test_expire_pending_order(self):

        self.expire_reservation()

        result = InventoryReservationService.expire_order(
            self.order.id
        )

        self.assertTrue(result)

    def test_expired_order_cancelled(self):

        self.expire_reservation()

        InventoryReservationService.expire_order(
            self.order.id
        )

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.status,
            Order.OrderStatus.CANCELLED,
        )

    def test_reservation_marked_expired(self):

        self.expire_reservation()

        InventoryReservationService.expire_order(
            self.order.id
        )

        self.reservation.refresh_from_db()

        self.assertEqual(
            self.reservation.status,
            InventoryReservation.ReservationStatus.EXPIRED,
        )

    def test_expired_stock_released(self):

        self.expire_reservation()

        InventoryReservationService.expire_order(
            self.order.id
        )

        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.reserved_quantity,
            0,
        )

        self.assertEqual(
            self.inventory.quantity,
            100,
        )

    def test_valid_reservation_not_expired(self):

        result = InventoryReservationService.expire_order(
            self.order.id
        )

        self.assertFalse(result)

    def test_confirmed_order_not_expired(self):

        self.confirm_order()

        result = InventoryReservationService.expire_order(
            self.order.id
        )

        self.assertFalse(result)

    def test_duplicate_expiry_safe(self):

        self.expire_reservation()

        first = InventoryReservationService.expire_order(
            self.order.id
        )

        second = InventoryReservationService.expire_order(
            self.order.id
        )

        self.assertTrue(first)
        self.assertFalse(second)

        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.reserved_quantity,
            0,
        )

    def test_bulk_expire_reservations(self):

        self.expire_reservation()

        count = (
            InventoryReservationService.expire_reservations()
        )

        self.assertEqual(count, 1)

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.status,
            Order.OrderStatus.CANCELLED,
        )

    def test_bulk_expiry_ignores_valid_reservations(self):

        count = (
            InventoryReservationService.expire_reservations()
        )

        self.assertEqual(count, 0)

        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.reserved_quantity,
            5,
        )


class OrderShipmentCancellationTests(InventoryServiceTestCase):
    """Exercise cancellation through the real checkout and shipping services."""

    def create_assigned_shipment(self):
        self.confirm_order()
        partner = DeliveryPartner.objects.create(
            name="Integration Delivery Partner",
            code="integration-delivery-partner",
            supports_standard=True,
            supports_cod=True,
            is_available=True,
        )
        shipment = ShipmentService.create_shipment(
            actor=self.admin,
            order_id=self.order.id,
            shipping_type="standard",
        )
        assignment = DeliveryAssignmentService.assign_delivery_partner(
            actor=self.admin,
            shipment_id=shipment.id,
            partner_id=partner.id,
        )
        DeliveryAssignmentService.update_assignment_status(
            actor=self.admin,
            assignment_id=assignment.id,
            new_status="accepted",
        )
        shipment.refresh_from_db()
        assignment.refresh_from_db()
        return shipment, assignment

    def test_cancellation_synchronizes_shipment_and_restores_inventory(self):
        shipment, assignment = self.create_assigned_shipment()

        self.cancel_order()
        self.order.refresh_from_db()
        shipment.refresh_from_db()
        assignment.refresh_from_db()
        self.reservation.refresh_from_db()
        self.inventory.refresh_from_db()

        self.assertEqual(self.order.status, "cancelled")
        self.assertEqual(shipment.status, "cancelled")
        self.assertEqual(assignment.status, "cancelled")
        self.assertIsNotNone(shipment.cancelled_at)
        self.assertIsNotNone(assignment.cancelled_at)
        self.assertEqual(self.reservation.status, "released")
        self.assertEqual(self.inventory.quantity, 100)
        self.assertEqual(self.inventory.reserved_quantity, 0)
        self.assertTrue(ShipmentTrackingEvent.objects.filter(
            shipment=shipment,
            event_type="cancelled",
            event_source="system",
            is_customer_visible=True,
        ).exists())

    def test_repeated_cancellation_does_not_release_stock_or_duplicate_event(self):
        shipment, assignment = self.create_assigned_shipment()
        self.cancel_order()
        self.cancel_order()
        result = ShipmentCancellationService.synchronize_cancelled_order(
            self.order.id
        )

        self.inventory.refresh_from_db()
        self.assertFalse(result["changed"])
        self.assertEqual(self.inventory.quantity, 100)
        self.assertEqual(ShipmentTrackingEvent.objects.filter(
            shipment=shipment, event_type="cancelled"
        ).count(), 1)

    def test_shipping_conflict_rolls_back_inventory_and_order(self):
        shipment, assignment = self.create_assigned_shipment()
        # Simulate an inconsistent legacy record to exercise rollback.
        Shipment.objects.filter(pk=shipment.pk).update(status="picked_up")
        history_count = self.order.status_history.count()

        with self.assertRaisesMessage(
            ValidationError, "Shipment cannot be cancelled"
        ):
            self.cancel_order()

        self.order.refresh_from_db()
        self.inventory.refresh_from_db()
        self.reservation.refresh_from_db()
        shipment.refresh_from_db()
        assignment.refresh_from_db()
        self.assertEqual(self.order.status, "confirmed")
        self.assertIsNone(self.order.cancelled_at)
        self.assertEqual(self.inventory.quantity, 95)
        self.assertEqual(self.reservation.status, "confirmed")
        self.assertEqual(shipment.status, "picked_up")
        self.assertEqual(assignment.status, "accepted")
        self.assertEqual(self.order.status_history.count(), history_count)

    def test_in_progress_assignment_blocks_cancellation(self):
        shipment, assignment = self.create_assigned_shipment()
        type(assignment).objects.filter(pk=assignment.pk).update(
            status="in_progress", started_at=timezone.now()
        )

        with self.assertRaisesMessage(
            ValidationError, "Delivery assignment requires manual review"
        ):
            self.cancel_order()

        self.order.refresh_from_db()
        self.inventory.refresh_from_db()
        shipment.refresh_from_db()
        self.assertEqual(self.order.status, "confirmed")
        self.assertEqual(shipment.status, "assigned")
        self.assertEqual(self.inventory.quantity, 95)

    def test_expiry_synchronizes_legacy_pending_shipment(self):
        from apps.shipping.models import ShippingZone

        shipment = Shipment.objects.create(
            order=self.order,
            shipping_zone=ShippingZone.objects.get(postal_code_prefix="500"),
            shipping_charge=self.order.shipping_charge,
            currency=self.order.currency,
            shipping_address_snapshot=self.order.shipping_address_snapshot,
        )
        self.expire_reservation()
        self.assertTrue(InventoryReservationService.expire_order(self.order.id))
        self.order.refresh_from_db()
        shipment.refresh_from_db()
        self.reservation.refresh_from_db()
        self.inventory.refresh_from_db()
        self.assertEqual(self.order.status, "cancelled")
        self.assertEqual(shipment.status, "cancelled")
        self.assertEqual(self.reservation.status, "expired")
        self.assertEqual(self.inventory.reserved_quantity, 0)
        self.assertFalse(InventoryReservationService.expire_order(self.order.id))
