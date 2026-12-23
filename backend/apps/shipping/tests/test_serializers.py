"""
Automated REST API serializer tests for BharatOne Shipping.
"""

import uuid
from decimal import Decimal

from django.test import SimpleTestCase

from apps.shipping.models import (
    DeliveryPartner,
    ShippingZone,
    ShipmentTrackingEvent,
)

from apps.shipping.serializers import (
    DeliveryPartnerSerializer,
    ShippingZoneSerializer,
    ShipmentTrackingEventSerializer,
    ShippingQuoteRequestSerializer,
    ShipmentCreateSerializer,
    DeliveryAssignmentCreateSerializer,
    AssignmentStatusUpdateSerializer,
    ShipmentStatusUpdateSerializer,
    TrackingEventCreateSerializer,
    ShippingServiceabilitySerializer,
)


# ==================================================
# Shipping quote serializer tests
# ==================================================


class ShippingQuoteSerializerTests(SimpleTestCase):

    def setUp(self):

        self.data = {
            "postal_code": "500001",
            "subtotal": "500.00",
            "shipping_type": "standard",
            "payment_method": "cod",
        }

    def test_valid_shipping_quote(self):

        serializer = ShippingQuoteRequestSerializer(
            data=self.data
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

    def test_subtotal_decimal_conversion(self):

        serializer = ShippingQuoteRequestSerializer(
            data=self.data
        )

        serializer.is_valid(raise_exception=True)

        self.assertEqual(
            serializer.validated_data["subtotal"],
            Decimal("500.00"),
        )

    def test_invalid_postal_code(self):

        self.data["postal_code"] = "INVALID"

        serializer = ShippingQuoteRequestSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            "postal_code",
            serializer.errors,
        )

    def test_negative_subtotal(self):

        self.data["subtotal"] = "-100.00"

        serializer = ShippingQuoteRequestSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_invalid_shipping_type(self):

        self.data["shipping_type"] = "international"

        serializer = ShippingQuoteRequestSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_invalid_payment_method(self):

        self.data["payment_method"] = "invalid"

        serializer = ShippingQuoteRequestSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_missing_postal_code(self):

        del self.data["postal_code"]

        serializer = ShippingQuoteRequestSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_missing_subtotal(self):

        del self.data["subtotal"]

        serializer = ShippingQuoteRequestSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_default_shipping_type(self):

        del self.data["shipping_type"]

        serializer = ShippingQuoteRequestSerializer(
            data=self.data
        )

        serializer.is_valid(raise_exception=True)

        self.assertEqual(
            serializer.validated_data["shipping_type"],
            "standard",
        )

    def test_default_payment_method(self):

        del self.data["payment_method"]

        serializer = ShippingQuoteRequestSerializer(
            data=self.data
        )

        serializer.is_valid(raise_exception=True)

        self.assertEqual(
            serializer.validated_data["payment_method"],
            "cod",
        )

    def test_zero_subtotal(self):

        self.data["subtotal"] = "0.00"

        serializer = ShippingQuoteRequestSerializer(
            data=self.data
        )

        self.assertTrue(serializer.is_valid())

    def test_excessive_decimal_places(self):

        self.data["subtotal"] = "100.999"

        serializer = ShippingQuoteRequestSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())


# ==================================================
# Shipment creation serializer tests
# ==================================================


class ShipmentCreateSerializerTests(SimpleTestCase):

    def setUp(self):

        self.data = {
            "order_id": str(uuid.uuid4()),
            "shipping_type": "standard",
            "delivery_instructions": "Call before delivery.",
        }

    def test_valid_shipment_creation(self):

        serializer = ShipmentCreateSerializer(
            data=self.data
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

    def test_invalid_order_uuid(self):

        self.data["order_id"] = "invalid-uuid"

        serializer = ShipmentCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_missing_order_id(self):

        del self.data["order_id"]

        serializer = ShipmentCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_default_shipping_type(self):

        del self.data["shipping_type"]

        serializer = ShipmentCreateSerializer(
            data=self.data
        )

        serializer.is_valid(raise_exception=True)

        self.assertEqual(
            serializer.validated_data["shipping_type"],
            "standard",
        )

    def test_express_shipping_rejected(self):

        self.data["shipping_type"] = "express"

        serializer = ShipmentCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_same_day_shipping_rejected(self):

        self.data["shipping_type"] = "same_day"

        serializer = ShipmentCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_excessive_delivery_instructions(self):

        self.data["delivery_instructions"] = "A" * 1001

        serializer = ShipmentCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_optional_delivery_instructions(self):

        del self.data["delivery_instructions"]

        serializer = ShipmentCreateSerializer(
            data=self.data
        )

        serializer.is_valid(raise_exception=True)

        self.assertEqual(
            serializer.validated_data["delivery_instructions"],
            "",
        )


# ==================================================
# Delivery assignment serializer tests
# ==================================================


class DeliveryAssignmentSerializerTests(SimpleTestCase):

    def setUp(self):

        self.data = {
            "partner_id": str(uuid.uuid4()),
            "agent_name": "Test Delivery Agent",
            "agent_phone": "+919000000001",
            "vehicle_number": "TEST-VEHICLE-01",
            "notes": "Handle package carefully.",
        }

    def test_valid_assignment(self):

        serializer = DeliveryAssignmentCreateSerializer(
            data=self.data
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

    def test_invalid_partner_uuid(self):

        self.data["partner_id"] = "invalid"

        serializer = DeliveryAssignmentCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_missing_partner_id(self):

        del self.data["partner_id"]

        serializer = DeliveryAssignmentCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_invalid_agent_phone(self):

        self.data["agent_phone"] = "invalid-phone"

        serializer = DeliveryAssignmentCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_excessive_agent_name(self):

        self.data["agent_name"] = "A" * 151

        serializer = DeliveryAssignmentCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_excessive_vehicle_number(self):

        self.data["vehicle_number"] = "A" * 31

        serializer = DeliveryAssignmentCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_excessive_notes(self):

        self.data["notes"] = "A" * 1001

        serializer = DeliveryAssignmentCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_optional_assignment_fields(self):

        serializer = DeliveryAssignmentCreateSerializer(
            data={
                "partner_id": str(uuid.uuid4())
            }
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )


# ==================================================
# Assignment status serializer tests
# ==================================================


class AssignmentStatusSerializerTests(SimpleTestCase):

    def test_valid_accepted_status(self):

        serializer = AssignmentStatusUpdateSerializer(
            data={"new_status": "accepted"}
        )

        self.assertTrue(serializer.is_valid())

    def test_valid_in_progress_status(self):

        serializer = AssignmentStatusUpdateSerializer(
            data={"new_status": "in_progress"}
        )

        self.assertTrue(serializer.is_valid())

    def test_valid_completed_status(self):

        serializer = AssignmentStatusUpdateSerializer(
            data={"new_status": "completed"}
        )

        self.assertTrue(serializer.is_valid())

    def test_rejection_with_reason(self):

        serializer = AssignmentStatusUpdateSerializer(
            data={
                "new_status": "rejected",
                "reason": "Partner unavailable",
            }
        )

        self.assertTrue(serializer.is_valid())

    def test_rejection_without_reason(self):

        serializer = AssignmentStatusUpdateSerializer(
            data={"new_status": "rejected"}
        )

        self.assertFalse(serializer.is_valid())

    def test_cancellation_with_reason(self):

        serializer = AssignmentStatusUpdateSerializer(
            data={
                "new_status": "cancelled",
                "reason": "Partner changed",
            }
        )

        self.assertTrue(serializer.is_valid())

    def test_cancellation_without_reason(self):

        serializer = AssignmentStatusUpdateSerializer(
            data={"new_status": "cancelled"}
        )

        self.assertFalse(serializer.is_valid())

    def test_invalid_assignment_status(self):

        serializer = AssignmentStatusUpdateSerializer(
            data={"new_status": "invalid"}
        )

        self.assertFalse(serializer.is_valid())


# ==================================================
# Shipment status serializer tests
# ==================================================


class ShipmentStatusSerializerTests(SimpleTestCase):

    def test_valid_shipment_statuses(self):

        statuses = [
            "packed",
            "picked_up",
            "in_transit",
            "out_for_delivery",
            "delivered",
        ]

        for status in statuses:

            with self.subTest(status=status):

                serializer = ShipmentStatusUpdateSerializer(
                    data={"new_status": status}
                )

                self.assertTrue(
                    serializer.is_valid(),
                    serializer.errors,
                )

    def test_failed_status_with_reason(self):

        serializer = ShipmentStatusUpdateSerializer(
            data={
                "new_status": "failed",
                "reason": "Customer unavailable",
            }
        )

        self.assertTrue(serializer.is_valid())

    def test_failed_status_without_reason(self):

        serializer = ShipmentStatusUpdateSerializer(
            data={"new_status": "failed"}
        )

        self.assertFalse(serializer.is_valid())

    def test_cancelled_status_with_reason(self):

        serializer = ShipmentStatusUpdateSerializer(
            data={
                "new_status": "cancelled",
                "reason": "Order cancelled",
            }
        )

        self.assertTrue(serializer.is_valid())

    def test_cancelled_status_without_reason(self):

        serializer = ShipmentStatusUpdateSerializer(
            data={"new_status": "cancelled"}
        )

        self.assertFalse(serializer.is_valid())

    def test_invalid_shipment_status(self):

        serializer = ShipmentStatusUpdateSerializer(
            data={"new_status": "invalid"}
        )

        self.assertFalse(serializer.is_valid())

    def test_returned_status_not_enabled(self):

        serializer = ShipmentStatusUpdateSerializer(
            data={"new_status": "returned"}
        )

        self.assertFalse(serializer.is_valid())

    def test_missing_shipment_status(self):

        serializer = ShipmentStatusUpdateSerializer(
            data={}
        )

        self.assertFalse(serializer.is_valid())


# ==================================================
# Tracking event serializer tests
# ==================================================


class TrackingEventSerializerTests(SimpleTestCase):

    def setUp(self):

        self.data = {
            "event_type": "arrived_at_hub",
            "title": "Package arrived at test hub",
            "description": "Package received.",
            "location": "Test Distribution Hub",
            "city": "Hyderabad",
            "state": "Telangana",
            "postal_code": "500001",
            "external_event_id": "TEST-EVENT-001",
            "is_customer_visible": True,
        }

    def test_valid_tracking_event(self):

        serializer = TrackingEventCreateSerializer(
            data=self.data
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

    def test_invalid_event_type(self):

        self.data["event_type"] = "invalid"

        serializer = TrackingEventCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_missing_event_title(self):

        del self.data["title"]

        serializer = TrackingEventCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_empty_event_title(self):

        self.data["title"] = ""

        serializer = TrackingEventCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_excessive_event_title(self):

        self.data["title"] = "A" * 201

        serializer = TrackingEventCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_invalid_postal_code(self):

        self.data["postal_code"] = "INVALID"

        serializer = TrackingEventCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_default_customer_visibility(self):

        del self.data["is_customer_visible"]

        serializer = TrackingEventCreateSerializer(
            data=self.data
        )

        serializer.is_valid(raise_exception=True)

        self.assertFalse(
            serializer.validated_data["is_customer_visible"]
        )

    def test_excessive_external_event_id(self):

        self.data["external_event_id"] = "A" * 151

        serializer = TrackingEventCreateSerializer(
            data=self.data
        )

        self.assertFalse(serializer.is_valid())

    def test_optional_tracking_fields(self):

        serializer = TrackingEventCreateSerializer(
            data={
                "event_type": "delayed",
                "title": "Delivery delayed",
            }
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )


# ==================================================
# Shipping serviceability serializer tests
# ==================================================


class ServiceabilitySerializerTests(SimpleTestCase):

    def test_valid_postal_code(self):

        serializer = ShippingServiceabilitySerializer(
            data={"postal_code": "500001"}
        )

        self.assertTrue(serializer.is_valid())

    def test_invalid_postal_code(self):

        serializer = ShippingServiceabilitySerializer(
            data={"postal_code": "ABCDEF"}
        )

        self.assertFalse(serializer.is_valid())

    def test_missing_postal_code(self):

        serializer = ShippingServiceabilitySerializer(
            data={}
        )

        self.assertFalse(serializer.is_valid())

    def test_short_postal_code(self):

        serializer = ShippingServiceabilitySerializer(
            data={"postal_code": "500"}
        )

        self.assertFalse(serializer.is_valid())


# ==================================================
# Response serialization and privacy tests
# ==================================================


class ShippingResponseSerializerTests(SimpleTestCase):

    def test_delivery_partner_serialization(self):

        partner = DeliveryPartner(
            name="Test Logistics",
            code="test-logistics",
            supports_standard=True,
            supports_cod=True,
        )

        data = DeliveryPartnerSerializer(partner).data

        self.assertEqual(
            data["name"],
            "Test Logistics",
        )

        self.assertTrue(data["supports_cod"])

    def test_partner_contact_information_hidden(self):

        partner = DeliveryPartner(
            name="Test Logistics",
            code="test-logistics",
            email="private@example.com",
            phone_number="+919000000001",
        )

        data = DeliveryPartnerSerializer(partner).data

        self.assertNotIn("email", data)
        self.assertNotIn("phone_number", data)

    def test_partner_fields_are_read_only(self):

        serializer = DeliveryPartnerSerializer()

        for field in serializer.fields.values():

            self.assertTrue(field.read_only)

    def test_shipping_zone_serialization(self):

        zone = ShippingZone(
            name="Hyderabad Test Zone",
            code="hyderabad-test",
            country="IN",
            state="Telangana",
            postal_code_prefix="500",
            standard_shipping_charge=Decimal("49.00"),
        )

        data = ShippingZoneSerializer(zone).data

        self.assertEqual(
            data["country"],
            "IN",
        )

        self.assertEqual(
            data["postal_code_prefix"],
            "500",
        )

        self.assertEqual(
            Decimal(str(data["standard_shipping_charge"])),
            Decimal("49.00"),
        )

    def test_tracking_event_serialization(self):

        event = ShipmentTrackingEvent(
            event_type="arrived_at_hub",
            current_status="in_transit",
            title="Package arrived",
            city="Hyderabad",
            state="Telangana",
        )

        data = ShipmentTrackingEventSerializer(
            event
        ).data

        self.assertEqual(
            data["event_type"],
            "arrived_at_hub",
        )

        self.assertEqual(
            data["city"],
            "Hyderabad",
        )

    def test_tracking_internal_information_hidden(self):

        event = ShipmentTrackingEvent(
            event_type="delayed",
            current_status="in_transit",
            title="Delivery update",
            external_event_id="PRIVATE-001",
            metadata={
                "internal_note": "Private information"
            },
        )

        data = ShipmentTrackingEventSerializer(
            event
        ).data

        self.assertNotIn("metadata", data)
        self.assertNotIn("recorded_by", data)
        self.assertNotIn("external_event_id", data)
        self.assertNotIn("is_customer_visible", data)
