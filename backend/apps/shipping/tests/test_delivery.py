"""
Automated delivery status management tests.
"""

import uuid
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.orders.models import Order
from apps.integrations.synchronization import OrderShipmentSyncService

from apps.shipping.models import (
    DeliveryPartner,
    ShippingZone,
    ShipmentTrackingEvent,
)

from apps.shipping.services import ShipmentService
from apps.shipping.assignments import DeliveryAssignmentService
from apps.shipping.delivery import DeliveryStatusService


User = get_user_model()


class DeliveryStatusServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        # Create test customer

        cls.customer = User.objects.create_user(
            username="delivery_customer",
            email="delivery.customer@example.com",
            password="DeliveryTest@12345",
        )

        # Create test administrator

        cls.admin = User.objects.create_superuser(
            username="delivery_admin",
            email="delivery.admin@example.com",
            password="DeliveryAdmin@12345",
        )

        # Create shipping zone

        cls.zone = ShippingZone.objects.create(
            name="Hyderabad Delivery Zone",
            code="hyderabad-delivery",
            country="IN",
            state="Telangana",
            city="Hyderabad",
            postal_code_prefix="500",
            supports_standard=True,
            supports_cod=True,
        )

        # Create delivery partner

        cls.partner = DeliveryPartner.objects.create(
            name="BharatOne Test Delivery",
            code="bharatone-test-delivery",
            supports_standard=True,
            supports_cod=True,
            is_available=True,
        )

        # Create confirmed test order

        cls.order = Order.objects.create(
            user=cls.customer,
            idempotency_key=uuid.uuid4(),
            status="confirmed",
            payment_status="pending",
            payment_method="cod",
            currency="INR",
            subtotal=Decimal("1000.00"),
            discount_amount=Decimal("0.00"),
            tax_amount=Decimal("0.00"),
            shipping_charge=Decimal("0.00"),
            total_amount=Decimal("1000.00"),
            shipping_address_snapshot={
                "full_name": "Test Customer",
                "phone_number": "+919000000000",
                "address_line_1": "Test Street",
                "city": "Hyderabad",
                "state": "Telangana",
                "postal_code": "500001",
                "country": "IN",
            },
        )

        # Create shipment

        cls.shipment = ShipmentService.create_shipment(
            actor=cls.admin,
            order_id=cls.order.pk,
            shipping_type="standard",
        )

        # Assign delivery partner

        cls.assignment = (
            DeliveryAssignmentService.assign_delivery_partner(
                actor=cls.admin,
                shipment_id=cls.shipment.pk,
                partner_id=cls.partner.pk,
            )
        )

        # Accept delivery assignment

        DeliveryAssignmentService.update_assignment_status(
            actor=cls.admin,
            assignment_id=cls.assignment.pk,
            new_status="accepted",
        )

    # ==============================================
    # Test helper methods
    # ==============================================

    def update_status(self, new_status, reason=""):

        return DeliveryStatusService.update_shipment_status(
            actor=self.admin,
            shipment_id=self.shipment.pk,
            new_status=new_status,
            reason=reason,
        )

    def prepare_packed_shipment(self):

        return self.update_status("packed")

    def prepare_picked_up_shipment(self):

        self.prepare_packed_shipment()

        return self.update_status("picked_up")

    def prepare_in_transit_shipment(self):

        self.prepare_picked_up_shipment()

        return self.update_status("in_transit")

    def prepare_out_for_delivery(self):

        self.prepare_in_transit_shipment()

        return self.update_status("out_for_delivery")

    def prepare_delivered_shipment(self):

        self.prepare_out_for_delivery()

        return self.update_status("delivered")

    # ==============================================
    # Packing tests
    # ==============================================

    def test_mark_shipment_packed(self):

        shipment = self.prepare_packed_shipment()

        self.assertEqual(shipment.status, "packed")

    def test_packed_timestamp(self):

        shipment = self.prepare_packed_shipment()

        self.assertIsNotNone(shipment.packed_at)

    def test_packed_order_synchronization(self):

        self.prepare_packed_shipment()

        self.order.refresh_from_db()

        self.assertEqual(self.order.status, "packed")

    def test_packed_tracking_event(self):

        self.prepare_packed_shipment()

        self.assertTrue(
            ShipmentTrackingEvent.objects.filter(
                shipment=self.shipment,
                event_type="packed",
            ).exists()
        )

    # ==============================================
    # Pickup tests
    # ==============================================

    def test_mark_shipment_picked_up(self):

        shipment = self.prepare_picked_up_shipment()

        self.assertEqual(
            shipment.status,
            "picked_up",
        )

    def test_pickup_timestamp(self):

        shipment = self.prepare_picked_up_shipment()

        self.assertIsNotNone(
            shipment.picked_up_at
        )

    def test_shipped_timestamp(self):

        shipment = self.prepare_picked_up_shipment()

        self.assertIsNotNone(
            shipment.shipped_at
        )

    def test_pickup_order_synchronization(self):

        self.prepare_picked_up_shipment()

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.status,
            "shipped",
        )

    def test_pickup_starts_assignment(self):

        self.prepare_picked_up_shipment()

        self.assignment.refresh_from_db()

        self.assertEqual(
            self.assignment.status,
            "in_progress",
        )

        self.assertIsNotNone(
            self.assignment.started_at
        )

    # ==============================================
    # In-transit tests
    # ==============================================

    def test_mark_shipment_in_transit(self):

        shipment = self.prepare_in_transit_shipment()

        self.assertEqual(
            shipment.status,
            "in_transit",
        )

    def test_in_transit_order_remains_shipped(self):

        self.prepare_in_transit_shipment()

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.status,
            "shipped",
        )

    def test_in_transit_tracking_event(self):

        self.prepare_in_transit_shipment()

        self.assertTrue(
            ShipmentTrackingEvent.objects.filter(
                shipment=self.shipment,
                event_type="in_transit",
            ).exists()
        )

    # ==============================================
    # Out-for-delivery tests
    # ==============================================

    def test_mark_out_for_delivery(self):

        shipment = self.prepare_out_for_delivery()

        self.assertEqual(
            shipment.status,
            "out_for_delivery",
        )

    def test_out_for_delivery_timestamp(self):

        shipment = self.prepare_out_for_delivery()

        self.assertIsNotNone(
            shipment.out_for_delivery_at
        )

    def test_first_delivery_attempt(self):

        shipment = self.prepare_out_for_delivery()

        self.assertEqual(
            shipment.delivery_attempts,
            1,
        )

    def test_out_for_delivery_order_synchronization(self):

        self.prepare_out_for_delivery()

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.status,
            "out_for_delivery",
        )

    # ==============================================
    # Successful delivery tests
    # ==============================================

    def test_mark_shipment_delivered(self):

        shipment = self.prepare_delivered_shipment()

        self.assertEqual(
            shipment.status,
            "delivered",
        )

    def test_delivered_timestamp(self):

        shipment = self.prepare_delivered_shipment()

        self.assertIsNotNone(
            shipment.delivered_at
        )

    def test_delivered_order_synchronization(self):

        self.prepare_delivered_shipment()

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.status,
            "delivered",
        )

        self.assertIsNotNone(
            self.order.delivered_at
        )

    def test_delivery_completes_assignment(self):

        self.prepare_delivered_shipment()

        self.assignment.refresh_from_db()

        self.assertEqual(
            self.assignment.status,
            "completed",
        )

    def test_assignment_completion_timestamp(self):

        self.prepare_delivered_shipment()

        self.assignment.refresh_from_db()

        self.assertIsNotNone(
            self.assignment.completed_at
        )

    def test_delivered_tracking_event(self):

        self.prepare_delivered_shipment()

        event = ShipmentTrackingEvent.objects.get(
            shipment=self.shipment,
            event_type="delivered",
        )

        self.assertTrue(
            event.is_customer_visible
        )

    def test_delivery_does_not_mark_cod_paid(self):

        self.prepare_delivered_shipment()

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.payment_status,
            "pending",
        )

    # ==============================================
    # Failed delivery tests
    # ==============================================

    def test_mark_delivery_failed(self):

        self.prepare_out_for_delivery()

        shipment = self.update_status(
            "failed",
            reason="Customer unavailable",
        )

        self.assertEqual(
            shipment.status,
            "failed",
        )

    def test_delivery_failure_reason(self):

        self.prepare_out_for_delivery()

        shipment = self.update_status(
            "failed",
            reason="Customer unavailable",
        )

        self.assertEqual(
            shipment.failure_reason,
            "Customer unavailable",
        )

    def test_failed_delivery_requires_reason(self):

        self.prepare_out_for_delivery()

        with self.assertRaises(ValidationError):

            self.update_status("failed")

    def test_failed_delivery_tracking_event(self):

        self.prepare_out_for_delivery()

        self.update_status(
            "failed",
            reason="Customer unavailable",
        )

        self.assertTrue(
            ShipmentTrackingEvent.objects.filter(
                shipment=self.shipment,
                event_type="delivery_failed",
            ).exists()
        )

    def test_failed_delivery_keeps_assignment_active(self):

        self.prepare_out_for_delivery()

        self.update_status(
            "failed",
            reason="Customer unavailable",
        )

        self.assignment.refresh_from_db()

        self.assertEqual(
            self.assignment.status,
            "in_progress",
        )

    # ==============================================
    # Delivery retry tests
    # ==============================================

    def test_second_delivery_attempt(self):

        self.prepare_out_for_delivery()

        self.update_status(
            "failed",
            reason="Customer unavailable",
        )

        shipment = self.update_status(
            "out_for_delivery"
        )

        self.assertEqual(
            shipment.delivery_attempts,
            2,
        )

    def test_retry_clears_failure_reason(self):

        self.prepare_out_for_delivery()

        self.update_status(
            "failed",
            reason="Customer unavailable",
        )

        shipment = self.update_status(
            "out_for_delivery"
        )

        self.assertEqual(
            shipment.failure_reason,
            "",
        )

    def test_successful_delivery_after_retry(self):

        self.prepare_out_for_delivery()

        self.update_status(
            "failed",
            reason="Customer unavailable",
        )

        self.update_status("out_for_delivery")

        shipment = self.update_status("delivered")

        self.assertEqual(
            shipment.status,
            "delivered",
        )

        self.assertEqual(
            shipment.delivery_attempts,
            2,
        )

    def test_maximum_delivery_attempts(self):

        self.prepare_out_for_delivery()

        for _ in range(2):

            self.update_status(
                "failed",
                reason="Customer unavailable",
            )

            self.update_status(
                "out_for_delivery"
            )

        self.update_status(
            "failed",
            reason="Customer unavailable",
        )

        with self.assertRaises(ValidationError):

            self.update_status(
                "out_for_delivery"
            )

        self.shipment.refresh_from_db()

        self.assertEqual(
            self.shipment.delivery_attempts,
            3,
        )

        self.assertEqual(
            self.shipment.status,
            "failed",
        )

    # ==============================================
    # Shipment cancellation tests
    # ==============================================

    def test_cancel_shipment_after_order_cancellation(self):

        self.order.status = "cancelled"
        self.order.save(update_fields=["status"])

        shipment = self.update_status(
            "cancelled",
            reason="Order cancelled",
        )

        self.assertEqual(
            shipment.status,
            "cancelled",
        )

    def test_cancelled_shipment_timestamp(self):

        self.order.status = "cancelled"
        self.order.save(update_fields=["status"])

        shipment = self.update_status(
            "cancelled",
            reason="Order cancelled",
        )

        self.assertIsNotNone(
            shipment.cancelled_at
        )

    def test_cancellation_cancels_assignment(self):

        self.order.status = "cancelled"
        self.order.save(update_fields=["status"])

        self.update_status(
            "cancelled",
            reason="Order cancelled",
        )

        self.assignment.refresh_from_db()

        self.assertEqual(
            self.assignment.status,
            "cancelled",
        )

    def test_cannot_cancel_active_order_shipment(self):

        with self.assertRaises(ValidationError):

            self.update_status(
                "cancelled",
                reason="Cancellation requested",
            )

    def test_cancellation_requires_reason(self):

        self.order.status = "cancelled"
        self.order.save(update_fields=["status"])

        with self.assertRaises(ValidationError):

            self.update_status("cancelled")

    # ==============================================
    # Invalid status transitions
    # ==============================================

    def test_cannot_skip_directly_to_delivered(self):

        with self.assertRaises(ValidationError):

            self.update_status("delivered")

    def test_cannot_skip_packing(self):

        with self.assertRaises(ValidationError):

            self.update_status("picked_up")

    def test_cannot_reverse_delivered_status(self):

        self.prepare_delivered_shipment()

        with self.assertRaises(ValidationError):

            self.update_status("in_transit")

    def test_cannot_cancel_delivered_shipment(self):

        self.prepare_delivered_shipment()

        with self.assertRaises(ValidationError):

            self.update_status(
                "cancelled",
                reason="Cancellation requested",
            )

    def test_return_processing_not_enabled(self):

        self.prepare_out_for_delivery()

        self.update_status(
            "failed",
            reason="Customer unavailable",
        )

        with self.assertRaises(ValidationError):

            self.update_status("returned")

    def test_cannot_pack_cancelled_order(self):

        self.order.status = "cancelled"
        self.order.save(update_fields=["status"])

        with self.assertRaises(ValidationError):

            self.update_status("packed")

    # ==============================================
    # Security and idempotency tests
    # ==============================================

    def test_customer_cannot_update_delivery_status(self):

        with self.assertRaises(ValidationError):

            DeliveryStatusService.update_shipment_status(
                actor=self.customer,
                shipment_id=self.shipment.pk,
                new_status="packed",
            )

    def test_nonexistent_shipment(self):

        with self.assertRaises(ValidationError):

            DeliveryStatusService.update_shipment_status(
                actor=self.admin,
                shipment_id=uuid.uuid4(),
                new_status="packed",
            )

    def test_duplicate_status_update_is_idempotent(self):

        first = self.prepare_packed_shipment()

        second = self.update_status("packed")

        self.assertEqual(first.pk, second.pk)

        self.assertEqual(
            first.packed_at,
            second.packed_at,
        )

    def test_duplicate_status_does_not_create_event(self):

        self.prepare_packed_shipment()

        self.update_status("packed")

        count = ShipmentTrackingEvent.objects.filter(
            shipment=self.shipment,
            event_type="packed",
        ).count()

        self.assertEqual(count, 1)

    def test_unaccepted_assignment_cannot_pack(self):

        self.assignment.status = "assigned"
        self.assignment.accepted_at = None

        self.assignment.save(
            update_fields=[
                "status",
                "accepted_at",
            ]
        )

        with self.assertRaises(ValidationError):

            self.update_status("packed")


    def test_full_lifecycle_consistency_report(self):
        expected_statuses = (
            ("packed", "packed"),
            ("picked_up", "shipped"),
            ("in_transit", "shipped"),
            ("out_for_delivery", "out_for_delivery"),
            ("delivered", "delivered"),
        )
        for shipment_status, order_status in expected_statuses:
            with self.subTest(shipment_status=shipment_status):
                self.update_status(shipment_status)
                report = OrderShipmentSyncService.check_consistency(
                    self.admin, self.order.id
                )
                self.assertEqual(report["shipment_status"], shipment_status)
                self.assertEqual(report["order_status"], order_status)
                self.assertTrue(report["is_consistent"], report["issues"])

    def test_consistency_reports_mismatches_without_mutation(self):
        from apps.shipping.models import Shipment

        Shipment.objects.filter(pk=self.shipment.pk).update(
            shipping_charge=Decimal("10.00"),
            shipping_address_snapshot={"country": "IN"},
            status="picked_up",
        )
        report = OrderShipmentSyncService.check_consistency(
            self.admin, self.order.id
        )
        self.assertFalse(report["is_consistent"])
        self.assertEqual(set(report["issues"]), {
            "ORDER_SHIPMENT_STATUS_MISMATCH",
            "SHIPPING_CHARGE_MISMATCH",
            "SHIPPING_ADDRESS_MISMATCH",
        })
        self.order.refresh_from_db()
        self.shipment.refresh_from_db()
        self.assertEqual(self.order.status, "confirmed")
        self.assertEqual(self.shipment.status, "picked_up")
        self.assertEqual(self.shipment.shipping_charge, Decimal("10.00"))

    def test_consistency_report_requires_administrator(self):
        with self.assertRaisesMessage(
            ValidationError, "Administrator access is required"
        ):
            OrderShipmentSyncService.check_consistency(
                self.customer, self.order.id
            )

    def test_inconsistent_orders_scan(self):
        self.order.status = "shipped"
        self.order.save(update_fields=["status"])
        result = OrderShipmentSyncService.get_inconsistent_orders(
            self.admin, limit=1
        )
        self.assertEqual(result["scanned_orders"], 1)
        self.assertEqual(result["inconsistent_orders"], 1)
        self.assertEqual(result["results"][0]["order_id"], str(self.order.id))

    def test_consistency_scan_rejects_invalid_limit(self):
        for limit in (0, 101, True, "10"):
            with self.subTest(limit=limit):
                with self.assertRaises(ValidationError):
                    OrderShipmentSyncService.get_inconsistent_orders(
                        self.admin, limit=limit
                    )
