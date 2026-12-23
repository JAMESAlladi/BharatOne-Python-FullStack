"""
Database model tests for BharatOne Shipping.
"""

from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from apps.shipping.models import (
    DeliveryPartner,
    ShippingZone,
    Shipment,
    ShipmentTrackingEvent,
    DeliveryAssignment,
    generate_tracking_number,
)


# ==================================================
# Delivery partner model tests
# ==================================================


class DeliveryPartnerModelTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.partner = DeliveryPartner.objects.create(
            name="BharatOne Express",
            code="bharatone-express",
            partner_type="external",
            supports_standard=True,
            supports_express=True,
            supports_same_day=False,
            supports_cod=True,
            is_available=True,
        )

    def test_partner_creation(self):

        self.assertIsNotNone(self.partner.pk)

        self.assertEqual(
            self.partner.name,
            "BharatOne Express",
        )

    def test_partner_code(self):

        self.assertEqual(
            self.partner.code,
            "bharatone-express",
        )

    def test_partner_type(self):

        self.assertEqual(
            self.partner.partner_type,
            "external",
        )

    def test_partner_is_available(self):

        self.assertTrue(self.partner.is_available)

    def test_partner_can_accept_shipments(self):

        self.assertTrue(
            self.partner.can_accept_shipments
        )

    def test_unavailable_partner(self):

        self.partner.is_available = False

        self.assertFalse(
            self.partner.can_accept_shipments
        )

    def test_inactive_partner(self):

        self.partner.is_active = False

        self.assertFalse(
            self.partner.can_accept_shipments
        )

    def test_deleted_partner(self):

        self.partner.is_deleted = True

        self.assertFalse(
            self.partner.can_accept_shipments
        )

    def test_standard_shipping_support(self):

        self.assertIn(
            "standard",
            self.partner.supported_shipping_types,
        )

    def test_express_shipping_support(self):

        self.assertIn(
            "express",
            self.partner.supported_shipping_types,
        )

    def test_same_day_shipping_not_supported(self):

        self.assertNotIn(
            "same_day",
            self.partner.supported_shipping_types,
        )

    def test_cod_support(self):

        self.assertTrue(self.partner.supports_cod)

    def test_duplicate_partner_code(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                DeliveryPartner.objects.create(
                    name="Duplicate Partner",
                    code="bharatone-express",
                )

    def test_invalid_phone_number(self):

        self.partner.phone_number = "invalid-phone"

        with self.assertRaises(ValidationError):

            self.partner.full_clean()


# ==================================================
# Shipping zone model tests
# ==================================================


class ShippingZoneModelTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.zone = ShippingZone.objects.create(
            name="Hyderabad Central",
            code="hyderabad-central",
            country="IN",
            state="Telangana",
            city="Hyderabad",
            postal_code_prefix="500",
            standard_shipping_charge=Decimal("49.00"),
            express_shipping_charge=Decimal("99.00"),
            same_day_shipping_charge=Decimal("149.00"),
            free_shipping_threshold=Decimal("999.00"),
            minimum_delivery_days=2,
            maximum_delivery_days=5,
            supports_standard=True,
            supports_express=True,
            supports_same_day=True,
            supports_cod=True,
        )

    def test_zone_creation(self):

        self.assertIsNotNone(self.zone.pk)

    def test_zone_country(self):

        self.assertEqual(self.zone.country, "IN")

    def test_zone_state(self):

        self.assertEqual(
            self.zone.state,
            "Telangana",
        )

    def test_zone_city(self):

        self.assertEqual(
            self.zone.city,
            "Hyderabad",
        )

    def test_standard_shipping_charge(self):

        self.assertEqual(
            self.zone.standard_shipping_charge,
            Decimal("49.00"),
        )

    def test_express_shipping_charge(self):

        self.assertEqual(
            self.zone.express_shipping_charge,
            Decimal("99.00"),
        )

    def test_same_day_shipping_charge(self):

        self.assertEqual(
            self.zone.same_day_shipping_charge,
            Decimal("149.00"),
        )

    def test_free_shipping_threshold(self):

        self.assertEqual(
            self.zone.free_shipping_threshold,
            Decimal("999.00"),
        )

    def test_minimum_delivery_days(self):

        self.assertEqual(
            self.zone.minimum_delivery_days,
            2,
        )

    def test_maximum_delivery_days(self):

        self.assertEqual(
            self.zone.maximum_delivery_days,
            5,
        )

    def test_zone_is_serviceable(self):

        self.assertTrue(self.zone.is_serviceable)

    def test_inactive_zone(self):

        self.zone.is_active = False

        self.assertFalse(self.zone.is_serviceable)

    def test_deleted_zone(self):

        self.zone.is_deleted = True

        self.assertFalse(self.zone.is_serviceable)

    def test_matching_postal_code(self):

        self.assertTrue(
            self.zone.matches_postal_code("500001")
        )

    def test_non_matching_postal_code(self):

        self.assertFalse(
            self.zone.matches_postal_code("110001")
        )

    def test_invalid_postal_code_prefix(self):

        self.zone.postal_code_prefix = "ABC"

        with self.assertRaises(ValidationError):

            self.zone.full_clean()

    def test_negative_shipping_charge(self):

        self.zone.standard_shipping_charge = Decimal(
            "-10.00"
        )

        with self.assertRaises(ValidationError):

            self.zone.full_clean()

    def test_invalid_delivery_range(self):

        self.zone.minimum_delivery_days = 10
        self.zone.maximum_delivery_days = 2

        with self.assertRaises(ValidationError):

            self.zone.full_clean()

    def test_duplicate_postal_code_prefix(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                ShippingZone.objects.create(
                    name="Duplicate Zone",
                    code="duplicate-zone",
                    state="Telangana",
                    postal_code_prefix="500",
                )


# ==================================================
# Shipment model property tests
# ==================================================


class ShipmentModelTests(TestCase):

    def test_tracking_number_generation(self):

        tracking_number = generate_tracking_number()

        self.assertTrue(
            tracking_number.startswith("BOSHIP-")
        )

    def test_unique_tracking_numbers(self):

        numbers = {
            generate_tracking_number()
            for _ in range(100)
        }

        self.assertEqual(len(numbers), 100)

    def test_default_shipment_status(self):

        shipment = Shipment()

        self.assertEqual(
            shipment.status,
            Shipment.ShipmentStatus.PENDING,
        )

    def test_default_shipping_type(self):

        shipment = Shipment()

        self.assertEqual(
            shipment.shipping_type,
            Shipment.ShippingType.STANDARD,
        )

    def test_default_currency(self):

        shipment = Shipment()

        self.assertEqual(shipment.currency, "INR")

    def test_delivered_shipment(self):

        shipment = Shipment(
            status=Shipment.ShipmentStatus.DELIVERED,
            delivered_at=timezone.now(),
        )

        self.assertTrue(shipment.is_delivered)

    def test_cancelled_shipment(self):

        shipment = Shipment(
            status=Shipment.ShipmentStatus.CANCELLED,
        )

        self.assertTrue(shipment.is_cancelled)

    def test_shipment_in_transit(self):

        shipment = Shipment(
            status=Shipment.ShipmentStatus.IN_TRANSIT,
        )

        self.assertTrue(shipment.is_in_transit)

    def test_pending_shipment_not_in_transit(self):

        shipment = Shipment(
            status=Shipment.ShipmentStatus.PENDING,
        )

        self.assertFalse(shipment.is_in_transit)

    def test_delayed_shipment(self):

        shipment = Shipment(
            status=Shipment.ShipmentStatus.IN_TRANSIT,
            estimated_delivery_date=(
                timezone.localdate() - timedelta(days=2)
            ),
        )

        self.assertTrue(shipment.is_delayed)

    def test_shipment_not_delayed(self):

        shipment = Shipment(
            estimated_delivery_date=(
                timezone.localdate() + timedelta(days=2)
            ),
        )

        self.assertFalse(shipment.is_delayed)

    def test_delivered_shipment_not_delayed(self):

        shipment = Shipment(
            status=Shipment.ShipmentStatus.DELIVERED,
            delivered_at=timezone.now(),
            estimated_delivery_date=(
                timezone.localdate() - timedelta(days=2)
            ),
        )

        self.assertFalse(shipment.is_delayed)

    def test_delivery_duration(self):

        now = timezone.now()

        shipment = Shipment(
            picked_up_at=now - timedelta(hours=24),
            delivered_at=now,
        )

        self.assertAlmostEqual(
            shipment.delivery_duration_hours,
            24,
        )


# ==================================================
# Shipment tracking event model tests
# ==================================================


class ShipmentTrackingEventModelTests(TestCase):

    def test_status_changed(self):

        event = ShipmentTrackingEvent(
            previous_status="packed",
            current_status="picked_up",
        )

        self.assertTrue(event.is_status_changed)

    def test_status_not_changed(self):

        event = ShipmentTrackingEvent(
            previous_status="in_transit",
            current_status="in_transit",
        )

        self.assertFalse(event.is_status_changed)

    def test_formatted_location(self):

        event = ShipmentTrackingEvent(
            location="Distribution Hub",
            city="Hyderabad",
            state="Telangana",
            postal_code="500001",
        )

        self.assertIn(
            "Hyderabad",
            event.formatted_location,
        )

        self.assertIn(
            "Telangana",
            event.formatted_location,
        )

    def test_delivery_event(self):

        event = ShipmentTrackingEvent(
            event_type="delivered",
        )

        self.assertTrue(event.is_delivery_event)

    def test_non_delivery_event(self):

        event = ShipmentTrackingEvent(
            event_type="created",
        )

        self.assertFalse(event.is_delivery_event)

    def test_default_customer_visibility(self):

        event = ShipmentTrackingEvent()

        self.assertTrue(event.is_customer_visible)


# ==================================================
# Delivery assignment model tests
# ==================================================


class DeliveryAssignmentModelTests(TestCase):

    def test_default_assignment_status(self):

        assignment = DeliveryAssignment()

        self.assertEqual(
            assignment.status,
            DeliveryAssignment.AssignmentStatus.ASSIGNED,
        )

    def test_assignment_reference_generation(self):

        assignment = DeliveryAssignment()

        self.assertIsNotNone(
            assignment.assignment_reference
        )

    def test_unique_assignment_references(self):

        first = DeliveryAssignment()
        second = DeliveryAssignment()

        self.assertNotEqual(
            first.assignment_reference,
            second.assignment_reference,
        )

    def test_ongoing_assignment(self):

        assignment = DeliveryAssignment(
            status="accepted",
        )

        self.assertTrue(assignment.is_ongoing)

    def test_completed_assignment(self):

        assignment = DeliveryAssignment(
            status="completed",
            completed_at=timezone.now(),
        )

        self.assertTrue(assignment.is_completed)

        self.assertFalse(assignment.is_ongoing)

    def test_assignment_can_cancel(self):

        assignment = DeliveryAssignment(
            status="assigned",
        )

        self.assertTrue(assignment.can_cancel)

    def test_completed_assignment_cannot_cancel(self):

        assignment = DeliveryAssignment(
            status="completed",
        )

        self.assertFalse(assignment.can_cancel)

    def test_deleted_assignment_not_ongoing(self):

        assignment = DeliveryAssignment(
            status="accepted",
            is_deleted=True,
        )

        self.assertFalse(assignment.is_ongoing)

    def test_assignment_duration(self):

        now = timezone.now()

        assignment = DeliveryAssignment(
            assigned_at=now - timedelta(hours=5),
            completed_at=now,
        )

        self.assertAlmostEqual(
            assignment.assignment_duration_hours,
            5,
        )
