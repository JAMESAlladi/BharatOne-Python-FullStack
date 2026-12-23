"""
Automated delivery assignment service tests.
"""

import uuid
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.orders.models import Order

from apps.shipping.models import (
    DeliveryPartner,
    ShippingZone,
    Shipment,
    ShipmentTrackingEvent,
    DeliveryAssignment,
)

from apps.shipping.services import ShipmentService
from apps.shipping.assignments import DeliveryAssignmentService


User = get_user_model()


class DeliveryAssignmentServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        # Create test customer

        cls.customer = User.objects.create_user(
            username="assignment_customer",
            email="assignment.customer@example.com",
            password="AssignmentTest@12345",
        )

        # Create test administrator

        cls.admin = User.objects.create_superuser(
            username="assignment_admin",
            email="assignment.admin@example.com",
            password="AssignmentAdmin@12345",
        )

        # Create shipping zone

        cls.zone = ShippingZone.objects.create(
            name="Hyderabad Assignment Zone",
            code="hyderabad-assignment",
            country="IN",
            state="Telangana",
            city="Hyderabad",
            postal_code_prefix="500",
            supports_standard=True,
            supports_cod=True,
        )

        # Create delivery partner

        cls.partner = DeliveryPartner.objects.create(
            name="BharatOne Test Logistics",
            code="bharatone-test-logistics",
            partner_type="external",
            supports_standard=True,
            supports_express=True,
            supports_cod=True,
            is_available=True,
        )

        # Create alternative delivery partner

        cls.second_partner = DeliveryPartner.objects.create(
            name="Alternative Test Logistics",
            code="alternative-test-logistics",
            supports_standard=True,
            supports_cod=True,
            is_available=True,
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

    def create_assignment(self, **kwargs):

        data = {
            "actor": self.admin,
            "shipment_id": self.shipment.pk,
            "partner_id": self.partner.pk,
        }

        data.update(kwargs)

        return (
            DeliveryAssignmentService.assign_delivery_partner(
                **data
            )
        )

    def update_status(
        self,
        assignment,
        new_status,
        reason="",
    ):

        return (
            DeliveryAssignmentService.update_assignment_status(
                actor=self.admin,
                assignment_id=assignment.pk,
                new_status=new_status,
                reason=reason,
            )
        )

    # ==============================================
    # Delivery assignment creation
    # ==============================================

    def test_create_delivery_assignment(self):

        assignment = self.create_assignment()

        self.assertIsNotNone(assignment.pk)

    def test_assignment_shipment(self):

        assignment = self.create_assignment()

        self.assertEqual(
            assignment.shipment_id,
            self.shipment.pk,
        )

    def test_assignment_delivery_partner(self):

        assignment = self.create_assignment()

        self.assertEqual(
            assignment.delivery_partner_id,
            self.partner.pk,
        )

    def test_initial_assignment_status(self):

        assignment = self.create_assignment()

        self.assertEqual(
            assignment.status,
            "assigned",
        )

    def test_assignment_administrator(self):

        assignment = self.create_assignment()

        self.assertEqual(
            assignment.assigned_by_id,
            self.admin.pk,
        )

    def test_assignment_reference(self):

        assignment = self.create_assignment()

        self.assertIsNotNone(
            assignment.assignment_reference
        )

    def test_assignment_timestamp(self):

        assignment = self.create_assignment()

        self.assertIsNotNone(
            assignment.assigned_at
        )

    def test_assignment_agent_information(self):

        assignment = self.create_assignment(
            agent_name="Test Delivery Agent",
            agent_phone="+919000000001",
            vehicle_number="TEST-VEHICLE-01",
        )

        self.assertEqual(
            assignment.agent_name,
            "Test Delivery Agent",
        )

        self.assertEqual(
            assignment.agent_phone,
            "+919000000001",
        )

        self.assertEqual(
            assignment.vehicle_number,
            "TEST-VEHICLE-01",
        )

    def test_assignment_notes(self):

        assignment = self.create_assignment(
            notes="Handle package carefully."
        )

        self.assertEqual(
            assignment.notes,
            "Handle package carefully.",
        )

    # ==============================================
    # Shipment synchronization
    # ==============================================

    def test_shipment_status_after_assignment(self):

        self.create_assignment()

        self.shipment.refresh_from_db()

        self.assertEqual(
            self.shipment.status,
            "assigned",
        )

    def test_shipment_partner_after_assignment(self):

        self.create_assignment()

        self.shipment.refresh_from_db()

        self.assertEqual(
            self.shipment.delivery_partner_id,
            self.partner.pk,
        )

    def test_shipment_assignment_timestamp(self):

        self.create_assignment()

        self.shipment.refresh_from_db()

        self.assertIsNotNone(
            self.shipment.assigned_at
        )

    def test_assignment_tracking_event(self):

        self.create_assignment()

        event = ShipmentTrackingEvent.objects.get(
            shipment=self.shipment,
            event_type="assigned",
        )

        self.assertEqual(
            event.previous_status,
            "pending",
        )

        self.assertEqual(
            event.current_status,
            "assigned",
        )

        self.assertTrue(
            event.is_customer_visible
        )

    # ==============================================
    # Invalid assignment requests
    # ==============================================

    def test_duplicate_assignment_rejected(self):

        self.create_assignment()

        with self.assertRaises(ValidationError):

            self.create_assignment()

    def test_second_active_assignment_rejected(self):

        self.create_assignment()

        with self.assertRaises(ValidationError):

            self.create_assignment(
                partner_id=self.second_partner.pk
            )

    def test_nonexistent_shipment(self):

        with self.assertRaises(ValidationError):

            self.create_assignment(
                shipment_id=uuid.uuid4()
            )

    def test_nonexistent_delivery_partner(self):

        with self.assertRaises(ValidationError):

            self.create_assignment(
                partner_id=uuid.uuid4()
            )

    def test_unavailable_delivery_partner(self):

        self.partner.is_available = False
        self.partner.save()

        with self.assertRaises(ValidationError):

            self.create_assignment()

    def test_inactive_delivery_partner(self):

        self.partner.is_active = False
        self.partner.save()

        with self.assertRaises(ValidationError):

            self.create_assignment()

    def test_deleted_delivery_partner(self):

        self.partner.is_deleted = True
        self.partner.save()

        with self.assertRaises(ValidationError):

            self.create_assignment()

    def test_unsupported_standard_shipping(self):

        self.partner.supports_standard = False
        self.partner.save()

        with self.assertRaises(ValidationError):

            self.create_assignment()

    def test_unsupported_cod(self):

        self.partner.supports_cod = False
        self.partner.save()

        with self.assertRaises(ValidationError):

            self.create_assignment()

    def test_customer_cannot_assign_partner(self):

        with self.assertRaises(ValidationError):

            self.create_assignment(
                actor=self.customer
            )

    def test_invalid_agent_phone(self):

        with self.assertRaises(ValidationError):

            self.create_assignment(
                agent_phone="INVALID"
            )

    def test_cancelled_order_assignment_rejected(self):

        self.order.status = "cancelled"
        self.order.save(update_fields=["status"])

        with self.assertRaises(ValidationError):

            self.create_assignment()

    # ==============================================
    # Assignment acceptance
    # ==============================================

    def test_accept_assignment(self):

        assignment = self.create_assignment()

        result = self.update_status(
            assignment,
            "accepted",
        )

        self.assertEqual(
            result.status,
            "accepted",
        )

    def test_acceptance_timestamp(self):

        assignment = self.create_assignment()

        result = self.update_status(
            assignment,
            "accepted",
        )

        self.assertIsNotNone(
            result.accepted_at
        )

    def test_acceptance_is_idempotent(self):

        assignment = self.create_assignment()

        first = self.update_status(
            assignment,
            "accepted",
        )

        second = self.update_status(
            assignment,
            "accepted",
        )

        self.assertEqual(first.pk, second.pk)

        self.assertEqual(
            first.accepted_at,
            second.accepted_at,
        )

    # ==============================================
    # Assignment rejection
    # ==============================================

    def test_reject_assignment(self):

        assignment = self.create_assignment()

        result = self.update_status(
            assignment,
            "rejected",
            reason="Partner unavailable",
        )

        self.assertEqual(
            result.status,
            "rejected",
        )

        self.assertEqual(
            result.rejection_reason,
            "Partner unavailable",
        )

    def test_rejected_assignment_resets_shipment(self):

        assignment = self.create_assignment()

        self.update_status(
            assignment,
            "rejected",
            reason="Partner unavailable",
        )

        self.shipment.refresh_from_db()

        self.assertEqual(
            self.shipment.status,
            "pending",
        )

        self.assertIsNone(
            self.shipment.delivery_partner_id
        )

        self.assertIsNone(
            self.shipment.assigned_at
        )

    def test_rejection_requires_reason(self):

        assignment = self.create_assignment()

        with self.assertRaises(ValidationError):

            self.update_status(
                assignment,
                "rejected",
            )

    def test_reassign_after_rejection(self):

        assignment = self.create_assignment()

        self.update_status(
            assignment,
            "rejected",
            reason="Partner unavailable",
        )

        replacement = self.create_assignment(
            partner_id=self.second_partner.pk
        )

        self.assertNotEqual(
            replacement.pk,
            assignment.pk,
        )

        self.assertEqual(
            replacement.delivery_partner_id,
            self.second_partner.pk,
        )

    # ==============================================
    # Assignment cancellation
    # ==============================================

    def test_cancel_assignment(self):

        assignment = self.create_assignment()

        result = self.update_status(
            assignment,
            "cancelled",
            reason="Delivery partner changed",
        )

        self.assertEqual(
            result.status,
            "cancelled",
        )

        self.assertIsNotNone(
            result.cancelled_at
        )

    def test_cancellation_requires_reason(self):

        assignment = self.create_assignment()

        with self.assertRaises(ValidationError):

            self.update_status(
                assignment,
                "cancelled",
            )

    def test_cancelled_assignment_resets_shipment(self):

        assignment = self.create_assignment()

        self.update_status(
            assignment,
            "cancelled",
            reason="Partner changed",
        )

        self.shipment.refresh_from_db()

        self.assertEqual(
            self.shipment.status,
            "pending",
        )

        self.assertIsNone(
            self.shipment.delivery_partner_id
        )

    def test_reassign_after_cancellation(self):

        assignment = self.create_assignment()

        self.update_status(
            assignment,
            "cancelled",
            reason="Partner changed",
        )

        replacement = self.create_assignment(
            partner_id=self.second_partner.pk
        )

        self.assertEqual(
            replacement.status,
            "assigned",
        )

    # ==============================================
    # Invalid status transitions
    # ==============================================

    def test_cannot_complete_unaccepted_assignment(self):

        assignment = self.create_assignment()

        with self.assertRaises(ValidationError):

            self.update_status(
                assignment,
                "completed",
            )

    def test_cannot_start_unaccepted_assignment(self):

        assignment = self.create_assignment()

        with self.assertRaises(ValidationError):

            self.update_status(
                assignment,
                "in_progress",
            )

    def test_cannot_start_unpacked_shipment(self):

        assignment = self.create_assignment()

        self.update_status(
            assignment,
            "accepted",
        )

        with self.assertRaises(ValidationError):

            self.update_status(
                assignment,
                "in_progress",
            )

    def test_cannot_accept_cancelled_assignment(self):

        assignment = self.create_assignment()

        self.update_status(
            assignment,
            "cancelled",
            reason="Partner changed",
        )

        with self.assertRaises(ValidationError):

            self.update_status(
                assignment,
                "accepted",
            )

    def test_customer_cannot_update_assignment(self):

        assignment = self.create_assignment()

        with self.assertRaises(ValidationError):

            DeliveryAssignmentService.update_assignment_status(
                actor=self.customer,
                assignment_id=assignment.pk,
                new_status="accepted",
            )

    # ==============================================
    # Assignment retrieval
    # ==============================================

    def test_administrator_assignment_list(self):

        assignment = self.create_assignment()

        assignments = (
            DeliveryAssignmentService.get_assignments(
                actor=self.admin,
                shipment_id=self.shipment.pk,
            )
        )

        self.assertIn(
            assignment,
            assignments,
        )

    def test_customer_cannot_list_assignments(self):

        self.create_assignment()

        with self.assertRaises(ValidationError):

            DeliveryAssignmentService.get_assignments(
                actor=self.customer,
                shipment_id=self.shipment.pk,
            )

    def test_only_one_active_assignment(self):

        self.create_assignment()

        count = DeliveryAssignment.objects.filter(
            shipment=self.shipment,
            status__in=[
                "assigned",
                "accepted",
                "in_progress",
            ],
        ).count()

        self.assertEqual(count, 1)
