"""
Automated shipment management service tests.
"""

import uuid
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.orders.models import Order

from apps.shipping.models import (
    ShippingZone,
    Shipment,
    ShipmentTrackingEvent,
)

from apps.shipping.services import ShipmentService


User = get_user_model()


class ShipmentServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        # Create test customer

        cls.customer = User.objects.create_user(
            username="shipping_customer",
            email="shipping.customer@example.com",
            password="ShippingTest@12345",
        )

        # Create another customer

        cls.other_customer = User.objects.create_user(
            username="other_shipping_customer",
            email="other.shipping@example.com",
            password="ShippingTest@12345",
        )

        # Create test administrator

        cls.admin = User.objects.create_superuser(
            username="shipping_admin",
            email="shipping.admin@example.com",
            password="ShippingAdmin@12345",
        )

        # Create shipping zone

        cls.zone = ShippingZone.objects.create(
            name="Hyderabad Test Zone",
            code="hyderabad-service-test",
            country="IN",
            state="Telangana",
            city="Hyderabad",
            postal_code_prefix="500",
            standard_shipping_charge=Decimal("49.00"),
            supports_standard=True,
            supports_cod=True,
        )

        # Create confirmed test order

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

    def create_shipment(self, **kwargs):

        data = {
            "actor": self.admin,
            "order_id": self.order.pk,
            "shipping_type": "standard",
        }

        data.update(kwargs)

        return ShipmentService.create_shipment(**data)

    # ==============================================
    # Shipment creation tests
    # ==============================================

    def test_create_shipment(self):

        shipment = self.create_shipment()

        self.assertIsNotNone(shipment.pk)

        self.assertEqual(
            shipment.order_id,
            self.order.pk,
        )

    def test_shipment_tracking_number(self):

        shipment = self.create_shipment()

        self.assertTrue(
            shipment.tracking_number.startswith(
                "BOSHIP-"
            )
        )

    def test_initial_shipment_status(self):

        shipment = self.create_shipment()

        self.assertEqual(
            shipment.status,
            "pending",
        )

    def test_standard_shipping_type(self):

        shipment = self.create_shipment()

        self.assertEqual(
            shipment.shipping_type,
            "standard",
        )

    def test_shipment_shipping_zone(self):

        shipment = self.create_shipment()

        self.assertEqual(
            shipment.shipping_zone_id,
            self.zone.pk,
        )

    def test_preserve_order_shipping_charge(self):

        shipment = self.create_shipment()

        self.assertEqual(
            shipment.shipping_charge,
            self.order.shipping_charge,
        )

    def test_shipment_currency(self):

        shipment = self.create_shipment()

        self.assertEqual(
            shipment.currency,
            "INR",
        )

    def test_shipping_address_snapshot(self):

        shipment = self.create_shipment()

        self.assertEqual(
            shipment.shipping_address_snapshot,
            self.order.shipping_address_snapshot,
        )

    def test_delivery_instructions(self):

        shipment = self.create_shipment(
            delivery_instructions="Call before delivery."
        )

        self.assertEqual(
            shipment.delivery_instructions,
            "Call before delivery.",
        )

    def test_initial_tracking_event(self):

        shipment = self.create_shipment()

        event = ShipmentTrackingEvent.objects.get(
            shipment=shipment,
            event_type="created",
        )

        self.assertEqual(
            event.current_status,
            "pending",
        )

        self.assertTrue(event.is_customer_visible)

    # ==============================================
    # Duplicate shipment prevention
    # ==============================================

    def test_idempotent_shipment_creation(self):

        first = self.create_shipment()

        second = self.create_shipment()

        self.assertEqual(first.pk, second.pk)

        self.assertEqual(
            Shipment.objects.filter(
                order=self.order
            ).count(),
            1,
        )

    def test_duplicate_creation_does_not_add_event(self):

        shipment = self.create_shipment()

        self.create_shipment()

        self.assertEqual(
            ShipmentTrackingEvent.objects.filter(
                shipment=shipment,
                event_type="created",
            ).count(),
            1,
        )

    def test_conflicting_delivery_instructions(self):

        self.create_shipment(
            delivery_instructions="Call before delivery."
        )

        with self.assertRaises(ValidationError):

            self.create_shipment(
                delivery_instructions="Leave at entrance."
            )

    # ==============================================
    # Invalid shipment creation
    # ==============================================

    def test_customer_cannot_create_shipment(self):

        with self.assertRaises(ValidationError):

            self.create_shipment(
                actor=self.customer
            )

    def test_nonexistent_order(self):

        with self.assertRaises(ValidationError):

            self.create_shipment(
                order_id=uuid.uuid4()
            )

    def test_pending_order_cannot_be_shipped(self):

        self.order.status = "pending"
        self.order.save(update_fields=["status"])

        with self.assertRaises(ValidationError):

            self.create_shipment()

    def test_cancelled_order_cannot_be_shipped(self):

        self.order.status = "cancelled"
        self.order.save(update_fields=["status"])

        with self.assertRaises(ValidationError):

            self.create_shipment()

    def test_inactive_order_cannot_be_shipped(self):

        self.order.is_active = False
        self.order.save(update_fields=["is_active"])

        with self.assertRaises(ValidationError):

            self.create_shipment()

    def test_deleted_order_cannot_be_shipped(self):

        self.order.is_deleted = True
        self.order.save(update_fields=["is_deleted"])

        with self.assertRaises(ValidationError):

            self.create_shipment()

    def test_invalid_shipping_type(self):

        with self.assertRaises(ValidationError):

            self.create_shipment(
                shipping_type="international"
            )

    def test_express_shipping_not_enabled(self):

        self.zone.supports_express = True
        self.zone.save()

        with self.assertRaises(ValidationError):

            self.create_shipment(
                shipping_type="express"
            )

    def test_unavailable_shipping_zone(self):

        self.zone.is_active = False
        self.zone.save()

        with self.assertRaises(ValidationError):

            self.create_shipment()

    def test_excessive_delivery_instructions(self):

        with self.assertRaises(ValidationError):

            self.create_shipment(
                delivery_instructions="A" * 1001
            )

    def test_unpaid_online_order(self):

        self.order.payment_method = "upi"
        self.order.payment_status = "pending"

        self.order.save(
            update_fields=[
                "payment_method",
                "payment_status",
            ]
        )

        with self.assertRaises(ValidationError):

            self.create_shipment()

    # ==============================================
    # Customer shipment retrieval
    # ==============================================

    def test_get_customer_shipments(self):

        shipment = self.create_shipment()

        shipments = ShipmentService.get_shipments(
            self.customer
        )

        self.assertIn(shipment, shipments)

    def test_get_shipment_by_id(self):

        shipment = self.create_shipment()

        result = ShipmentService.get_shipment(
            self.customer,
            shipment.pk,
        )

        self.assertEqual(result.pk, shipment.pk)

    def test_get_shipment_by_tracking_number(self):

        shipment = self.create_shipment()

        result = (
            ShipmentService.get_shipment_by_tracking_number(
                self.customer,
                shipment.tracking_number,
            )
        )

        self.assertEqual(result.pk, shipment.pk)

    def test_tracking_number_case_normalization(self):

        shipment = self.create_shipment()

        result = (
            ShipmentService.get_shipment_by_tracking_number(
                self.customer,
                shipment.tracking_number.lower(),
            )
        )

        self.assertEqual(result.pk, shipment.pk)

    def test_get_shipment_by_order(self):

        shipment = self.create_shipment()

        result = ShipmentService.get_shipment_by_order(
            self.customer,
            self.order.pk,
        )

        self.assertEqual(result.pk, shipment.pk)

    # ==============================================
    # Shipment ownership protection
    # ==============================================

    def test_other_customer_shipment_list_empty(self):

        self.create_shipment()

        shipments = ShipmentService.get_shipments(
            self.other_customer
        )

        self.assertFalse(shipments.exists())

    def test_other_customer_cannot_access_shipment(self):

        shipment = self.create_shipment()

        with self.assertRaises(ValidationError):

            ShipmentService.get_shipment(
                self.other_customer,
                shipment.pk,
            )

    def test_other_customer_cannot_track_shipment(self):

        shipment = self.create_shipment()

        with self.assertRaises(ValidationError):

            ShipmentService.get_shipment_by_tracking_number(
                self.other_customer,
                shipment.tracking_number,
            )

    def test_other_customer_cannot_track_order(self):

        self.create_shipment()

        with self.assertRaises(ValidationError):

            ShipmentService.get_shipment_by_order(
                self.other_customer,
                self.order.pk,
            )

    def test_deleted_shipment_not_accessible(self):

        shipment = self.create_shipment()

        shipment.is_deleted = True
        shipment.save(update_fields=["is_deleted"])

        with self.assertRaises(ValidationError):

            ShipmentService.get_shipment(
                self.customer,
                shipment.pk,
            )

    def test_inactive_shipment_not_accessible(self):

        shipment = self.create_shipment()

        shipment.is_active = False
        shipment.save(update_fields=["is_active"])

        with self.assertRaises(ValidationError):

            ShipmentService.get_shipment(
                self.customer,
                shipment.pk,
            )

    # ==============================================
    # Tracking history tests
    # ==============================================

    def test_customer_tracking_history(self):

        shipment = self.create_shipment()

        history = ShipmentService.get_tracking_history(
            self.customer,
            shipment.pk,
        )

        self.assertEqual(len(history), 1)

    def test_private_tracking_event_hidden(self):

        shipment = self.create_shipment()

        ShipmentTrackingEvent.objects.create(
            shipment=shipment,
            event_type="delayed",
            previous_status="pending",
            current_status="pending",
            title="Internal tracking update",
            is_customer_visible=False,
        )

        history = ShipmentService.get_tracking_history(
            self.customer,
            shipment.pk,
        )

        self.assertEqual(len(history), 1)

    def test_other_customer_cannot_access_history(self):

        shipment = self.create_shipment()

        with self.assertRaises(ValidationError):

            ShipmentService.get_tracking_history(
                self.other_customer,
                shipment.pk,
            )

    # ==============================================
    # Shipment summary tests
    # ==============================================

    def test_shipment_summary(self):

        shipment = self.create_shipment()

        summary = ShipmentService.get_shipment_summary(
            self.customer,
            shipment.pk,
        )

        self.assertEqual(
            summary["tracking_number"],
            shipment.tracking_number,
        )

        self.assertEqual(
            summary["status"],
            "pending",
        )

        self.assertFalse(summary["is_delivered"])

    def test_other_customer_cannot_access_summary(self):

        shipment = self.create_shipment()

        with self.assertRaises(ValidationError):

            ShipmentService.get_shipment_summary(
                self.other_customer,
                shipment.pk,
            )

    # ==============================================
    # Administrator shipment access
    # ==============================================

    def test_administrator_shipment_list(self):

        shipment = self.create_shipment()

        shipments = ShipmentService.get_admin_shipments(
            self.admin
        )

        self.assertIn(shipment, shipments)

    def test_administrator_shipment_detail(self):

        shipment = self.create_shipment()

        result = ShipmentService.get_admin_shipment(
            self.admin,
            shipment.pk,
        )

        self.assertEqual(result.pk, shipment.pk)

    def test_customer_cannot_access_admin_list(self):

        with self.assertRaises(ValidationError):

            ShipmentService.get_admin_shipments(
                self.customer
            )

    def test_customer_cannot_access_admin_detail(self):

        shipment = self.create_shipment()

        with self.assertRaises(ValidationError):

            ShipmentService.get_admin_shipment(
                self.customer,
                shipment.pk,
            )
