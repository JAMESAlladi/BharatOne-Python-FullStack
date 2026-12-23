"""
Automated order tracking service tests.
"""

import uuid
from decimal import Decimal
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.orders.models import Order

from apps.shipping.models import (
    ShippingZone,
    Shipment,
    ShipmentTrackingEvent,
)

from apps.shipping.services import ShipmentService
from apps.shipping.tracking import OrderTrackingService


User = get_user_model()


class OrderTrackingServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        # Create test customer

        cls.customer = User.objects.create_user(
            username="tracking_customer",
            email="tracking.customer@example.com",
            password="TrackingTest@12345",
        )

        # Create another customer

        cls.other_customer = User.objects.create_user(
            username="other_tracking_customer",
            email="other.tracking@example.com",
            password="TrackingTest@12345",
        )

        # Create test administrator

        cls.admin = User.objects.create_superuser(
            username="tracking_admin",
            email="tracking.admin@example.com",
            password="TrackingAdmin@12345",
        )

        # Create shipping zone

        cls.zone = ShippingZone.objects.create(
            name="Hyderabad Tracking Zone",
            code="hyderabad-tracking",
            country="IN",
            state="Telangana",
            city="Hyderabad",
            postal_code_prefix="500",
            supports_standard=True,
            supports_cod=True,
        )

        # Create confirmed order

        cls.order = Order.objects.create(
            user=cls.customer,
            idempotency_key=uuid.uuid4(),
            status="confirmed",
            payment_status="pending",
            payment_method="cod",
            currency="INR",
            subtotal=Decimal("500.00"),
            discount_amount=Decimal("0.00"),
            tax_amount=Decimal("0.00"),
            shipping_charge=Decimal("49.00"),
            total_amount=Decimal("549.00"),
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

    def set_in_transit(self):

        self.order.status = "shipped"
        self.order.shipped_at = timezone.now()

        self.order.save(
            update_fields=["status", "shipped_at"]
        )

        self.shipment.status = "in_transit"
        self.shipment.picked_up_at = timezone.now()
        self.shipment.shipped_at = timezone.now()

        self.shipment.save(
            update_fields=[
                "status",
                "picked_up_at",
                "shipped_at",
            ]
        )

    def create_location_event(self, **kwargs):

        data = {
            "actor": self.admin,
            "shipment_id": self.shipment.pk,
            "event_type": "arrived_at_hub",
            "title": "Package arrived at distribution hub",
            "description": "Package received at test hub.",
            "location": "Central Distribution Hub",
            "city": "Hyderabad",
            "state": "Telangana",
            "postal_code": "500001",
            "is_customer_visible": True,
        }

        data.update(kwargs)

        return OrderTrackingService.record_location_event(
            **data
        )

    # ==============================================
    # Shipment tracking tests
    # ==============================================

    def test_track_by_shipment_id(self):

        result = OrderTrackingService.track_by_shipment_id(
            self.customer,
            self.shipment.pk,
        )

        self.assertEqual(
            result["tracking_number"],
            self.shipment.tracking_number,
        )

    def test_track_by_tracking_number(self):

        result = (
            OrderTrackingService.track_by_tracking_number(
                self.customer,
                self.shipment.tracking_number,
            )
        )

        self.assertEqual(
            result["tracking_number"],
            self.shipment.tracking_number,
        )

    def test_track_by_order(self):

        result = OrderTrackingService.track_by_order(
            self.customer,
            self.order.pk,
        )

        self.assertEqual(
            result["order_number"],
            self.order.order_number,
        )

    def test_tracking_status(self):

        result = OrderTrackingService.track_by_shipment_id(
            self.customer,
            self.shipment.pk,
        )

        self.assertEqual(
            result["status"],
            "pending",
        )

    def test_tracking_shipping_type(self):

        result = OrderTrackingService.track_by_shipment_id(
            self.customer,
            self.shipment.pk,
        )

        self.assertEqual(
            result["shipping_type"],
            "standard",
        )

    def test_tracking_initial_event(self):

        result = OrderTrackingService.track_by_shipment_id(
            self.customer,
            self.shipment.pk,
        )

        self.assertEqual(
            len(result["tracking_events"]),
            1,
        )

    # ==============================================
    # Tracking progress tests
    # ==============================================

    def test_pending_progress(self):

        shipment = Shipment(status="pending")

        self.assertEqual(
            OrderTrackingService.get_tracking_progress(
                shipment
            ),
            0,
        )

    def test_assigned_progress(self):

        shipment = Shipment(status="assigned")

        self.assertEqual(
            OrderTrackingService.get_tracking_progress(
                shipment
            ),
            15,
        )

    def test_packed_progress(self):

        shipment = Shipment(status="packed")

        self.assertEqual(
            OrderTrackingService.get_tracking_progress(
                shipment
            ),
            30,
        )

    def test_picked_up_progress(self):

        shipment = Shipment(status="picked_up")

        self.assertEqual(
            OrderTrackingService.get_tracking_progress(
                shipment
            ),
            45,
        )

    def test_in_transit_progress(self):

        shipment = Shipment(status="in_transit")

        self.assertEqual(
            OrderTrackingService.get_tracking_progress(
                shipment
            ),
            65,
        )

    def test_out_for_delivery_progress(self):

        shipment = Shipment(status="out_for_delivery")

        self.assertEqual(
            OrderTrackingService.get_tracking_progress(
                shipment
            ),
            90,
        )

    def test_delivered_progress(self):

        shipment = Shipment(status="delivered")

        self.assertEqual(
            OrderTrackingService.get_tracking_progress(
                shipment
            ),
            100,
        )

    def test_cancelled_progress(self):

        shipment = Shipment(status="cancelled")

        self.assertIsNone(
            OrderTrackingService.get_tracking_progress(
                shipment
            )
        )

    def test_failed_progress(self):

        shipment = Shipment(status="failed")

        self.assertIsNone(
            OrderTrackingService.get_tracking_progress(
                shipment
            )
        )

    def test_returned_progress(self):

        shipment = Shipment(status="returned")

        self.assertIsNone(
            OrderTrackingService.get_tracking_progress(
                shipment
            )
        )

    # ==============================================
    # Tracking timeline tests
    # ==============================================

    def test_get_tracking_timeline(self):

        timeline = OrderTrackingService.get_tracking_timeline(
            self.customer,
            self.shipment.pk,
        )

        self.assertEqual(len(timeline), 1)

    def test_private_tracking_event_hidden(self):

        ShipmentTrackingEvent.objects.create(
            shipment=self.shipment,
            event_type="delayed",
            previous_status="pending",
            current_status="pending",
            title="Internal tracking information",
            is_customer_visible=False,
        )

        timeline = OrderTrackingService.get_tracking_timeline(
            self.customer,
            self.shipment.pk,
        )

        self.assertEqual(len(timeline), 1)

    def test_deleted_tracking_event_hidden(self):

        ShipmentTrackingEvent.objects.create(
            shipment=self.shipment,
            event_type="delayed",
            current_status="pending",
            title="Deleted tracking event",
            is_deleted=True,
            is_customer_visible=True,
        )

        timeline = OrderTrackingService.get_tracking_timeline(
            self.customer,
            self.shipment.pk,
        )

        self.assertEqual(len(timeline), 1)

    def test_inactive_tracking_event_hidden(self):

        ShipmentTrackingEvent.objects.create(
            shipment=self.shipment,
            event_type="delayed",
            current_status="pending",
            title="Inactive tracking event",
            is_active=False,
            is_customer_visible=True,
        )

        timeline = OrderTrackingService.get_tracking_timeline(
            self.customer,
            self.shipment.pk,
        )

        self.assertEqual(len(timeline), 1)

    # ==============================================
    # Location event tests
    # ==============================================

    def test_create_location_event(self):

        self.set_in_transit()

        event = self.create_location_event()

        self.assertIsNotNone(event.pk)

        self.assertEqual(
            event.event_type,
            "arrived_at_hub",
        )

    def test_location_event_city(self):

        self.set_in_transit()

        event = self.create_location_event()

        self.assertEqual(
            event.city,
            "Hyderabad",
        )

    def test_location_event_state(self):

        self.set_in_transit()

        event = self.create_location_event()

        self.assertEqual(
            event.state,
            "Telangana",
        )

    def test_location_event_does_not_change_status(self):

        self.set_in_transit()

        event = self.create_location_event()

        self.assertEqual(
            event.previous_status,
            "in_transit",
        )

        self.assertEqual(
            event.current_status,
            "in_transit",
        )

        self.shipment.refresh_from_db()

        self.assertEqual(
            self.shipment.status,
            "in_transit",
        )

    def test_departed_hub_event(self):

        self.set_in_transit()

        event = self.create_location_event(
            event_type="departed_hub",
            title="Package departed distribution hub",
        )

        self.assertEqual(
            event.event_type,
            "departed_hub",
        )

    def test_delayed_event(self):

        self.set_in_transit()

        event = self.create_location_event(
            event_type="delayed",
            title="Delivery delayed",
        )

        self.assertEqual(
            event.event_type,
            "delayed",
        )

    # ==============================================
    # Latest location tests
    # ==============================================

    def test_no_initial_location(self):

        result = OrderTrackingService.get_latest_location(
            self.customer,
            self.shipment.pk,
        )

        self.assertIsNone(result)

    def test_get_latest_location(self):

        self.set_in_transit()

        self.create_location_event()

        result = OrderTrackingService.get_latest_location(
            self.customer,
            self.shipment.pk,
        )

        self.assertEqual(
            result["city"],
            "Hyderabad",
        )

    def test_private_location_not_visible(self):

        self.set_in_transit()

        self.create_location_event(
            is_customer_visible=False,
        )

        result = OrderTrackingService.get_latest_location(
            self.customer,
            self.shipment.pk,
        )

        self.assertIsNone(result)

    def test_most_recent_location(self):

        self.set_in_transit()

        first = self.create_location_event(
            location="First Distribution Hub",
        )

        first.event_timestamp = (
            timezone.now() - timedelta(hours=2)
        )

        first.save(
            update_fields=["event_timestamp"]
        )

        self.create_location_event(
            location="Second Distribution Hub",
        )

        result = OrderTrackingService.get_latest_location(
            self.customer,
            self.shipment.pk,
        )

        self.assertIn(
            "Second Distribution Hub",
            result["location"],
        )

    # ==============================================
    # Duplicate tracking event prevention
    # ==============================================

    def test_duplicate_external_event_id(self):

        self.set_in_transit()

        first = self.create_location_event(
            external_event_id="TEST-EVENT-001",
        )

        second = self.create_location_event(
            external_event_id="TEST-EVENT-001",
        )

        self.assertEqual(first.pk, second.pk)

        count = ShipmentTrackingEvent.objects.filter(
            shipment=self.shipment,
            external_event_id="TEST-EVENT-001",
        ).count()

        self.assertEqual(count, 1)

    def test_conflicting_external_event_id(self):

        self.set_in_transit()

        self.create_location_event(
            external_event_id="TEST-EVENT-002",
        )

        with self.assertRaises(ValidationError):

            self.create_location_event(
                external_event_id="TEST-EVENT-002",
                title="Different tracking information",
            )

    # ==============================================
    # Invalid location event tests
    # ==============================================

    def test_pending_shipment_location_rejected(self):

        with self.assertRaises(ValidationError):

            self.create_location_event()

    def test_invalid_event_type(self):

        self.set_in_transit()

        with self.assertRaises(ValidationError):

            self.create_location_event(
                event_type="invalid_event",
            )

    def test_empty_event_title(self):

        self.set_in_transit()

        with self.assertRaises(ValidationError):

            self.create_location_event(title="")

    def test_excessive_title_length(self):

        self.set_in_transit()

        with self.assertRaises(ValidationError):

            self.create_location_event(
                title="A" * 201,
            )

    def test_invalid_location_postal_code(self):

        self.set_in_transit()

        with self.assertRaises(ValidationError):

            self.create_location_event(
                postal_code="INVALID",
            )

    def test_invalid_visibility_value(self):

        self.set_in_transit()

        with self.assertRaises(ValidationError):

            self.create_location_event(
                is_customer_visible="yes",
            )

    def test_cancelled_order_location_rejected(self):

        self.set_in_transit()

        self.order.status = "cancelled"
        self.order.save(update_fields=["status"])

        with self.assertRaises(ValidationError):

            self.create_location_event()

    # ==============================================
    # Tracking security tests
    # ==============================================

    def test_other_customer_cannot_track_shipment(self):

        with self.assertRaises(ValidationError):

            OrderTrackingService.track_by_shipment_id(
                self.other_customer,
                self.shipment.pk,
            )

    def test_other_customer_cannot_use_tracking_number(self):

        with self.assertRaises(ValidationError):

            OrderTrackingService.track_by_tracking_number(
                self.other_customer,
                self.shipment.tracking_number,
            )

    def test_other_customer_cannot_track_order(self):

        with self.assertRaises(ValidationError):

            OrderTrackingService.track_by_order(
                self.other_customer,
                self.order.pk,
            )

    def test_other_customer_cannot_access_timeline(self):

        with self.assertRaises(ValidationError):

            OrderTrackingService.get_tracking_timeline(
                self.other_customer,
                self.shipment.pk,
            )

    def test_other_customer_cannot_access_location(self):

        with self.assertRaises(ValidationError):

            OrderTrackingService.get_latest_location(
                self.other_customer,
                self.shipment.pk,
            )

    def test_customer_cannot_create_location_event(self):

        self.set_in_transit()

        with self.assertRaises(ValidationError):

            self.create_location_event(
                actor=self.customer,
            )

    def test_nonexistent_shipment(self):

        with self.assertRaises(ValidationError):

            OrderTrackingService.track_by_shipment_id(
                self.customer,
                uuid.uuid4(),
            )
