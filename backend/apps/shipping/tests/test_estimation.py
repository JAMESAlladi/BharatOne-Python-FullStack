"""
Automated estimated delivery calculation tests.
"""

import uuid

from datetime import date, datetime, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.orders.models import Order

from apps.shipping.models import (
    ShippingZone,
    Shipment,
)

from apps.shipping.services import ShipmentService
from apps.shipping.estimation import DeliveryEstimationService


User = get_user_model()


class DeliveryEstimationServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        # Create test customer

        cls.customer = User.objects.create_user(
            username="estimation_customer",
            email="estimation.customer@example.com",
            password="EstimationTest@12345",
        )

        # Create another customer

        cls.other_customer = User.objects.create_user(
            username="other_estimation_customer",
            email="other.estimation@example.com",
            password="EstimationTest@12345",
        )

        # Create test administrator

        cls.admin = User.objects.create_superuser(
            username="estimation_admin",
            email="estimation.admin@example.com",
            password="EstimationAdmin@12345",
        )

        # Create shipping zone

        cls.zone = ShippingZone.objects.create(
            name="Hyderabad Estimation Zone",
            code="hyderabad-estimation",
            country="IN",
            state="Telangana",
            city="Hyderabad",
            postal_code_prefix="500",
            minimum_delivery_days=2,
            maximum_delivery_days=5,
            supports_standard=True,
            supports_express=True,
            supports_same_day=True,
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

    # ==============================================
    # Helper methods
    # ==============================================

    def calculate_window(self, **kwargs):

        data = {
            "postal_code": "500001",
            "shipping_type": "standard",
            "payment_method": "cod",
            "start_date": date(2027, 1, 10),
        }

        data.update(kwargs)

        return (
            DeliveryEstimationService.calculate_delivery_window(
                **data
            )
        )

    def update_estimate(self, **kwargs):

        data = {
            "actor": self.admin,
            "shipment_id": self.shipment.pk,
        }

        data.update(kwargs)

        return (
            DeliveryEstimationService.update_shipment_estimate(
                **data
            )
        )

    # ==============================================
    # Standard delivery window tests
    # ==============================================

    def test_standard_minimum_delivery_days(self):

        result = self.calculate_window()

        self.assertEqual(
            result["minimum_delivery_days"],
            2,
        )

    def test_standard_maximum_delivery_days(self):

        result = self.calculate_window()

        self.assertEqual(
            result["maximum_delivery_days"],
            5,
        )

    def test_standard_earliest_delivery_date(self):

        result = self.calculate_window()

        self.assertEqual(
            result["earliest_delivery_date"],
            date(2027, 1, 12),
        )

    def test_standard_latest_delivery_date(self):

        result = self.calculate_window()

        self.assertEqual(
            result["latest_delivery_date"],
            date(2027, 1, 15),
        )

    def test_standard_estimated_delivery_date(self):

        result = self.calculate_window()

        self.assertEqual(
            result["estimated_delivery_date"],
            date(2027, 1, 15),
        )

    # ==============================================
    # Express delivery window tests
    # ==============================================

    def test_express_minimum_delivery_days(self):

        result = self.calculate_window(
            shipping_type="express"
        )

        self.assertEqual(
            result["minimum_delivery_days"],
            1,
        )

    def test_express_maximum_delivery_days(self):

        result = self.calculate_window(
            shipping_type="express"
        )

        self.assertEqual(
            result["maximum_delivery_days"],
            3,
        )

    def test_express_earliest_delivery_date(self):

        result = self.calculate_window(
            shipping_type="express"
        )

        self.assertEqual(
            result["earliest_delivery_date"],
            date(2027, 1, 11),
        )

    def test_express_latest_delivery_date(self):

        result = self.calculate_window(
            shipping_type="express"
        )

        self.assertEqual(
            result["latest_delivery_date"],
            date(2027, 1, 13),
        )

    # ==============================================
    # Same-day delivery tests
    # ==============================================

    def test_same_day_minimum_delivery_days(self):

        result = self.calculate_window(
            shipping_type="same_day"
        )

        self.assertEqual(
            result["minimum_delivery_days"],
            0,
        )

    def test_same_day_maximum_delivery_days(self):

        result = self.calculate_window(
            shipping_type="same_day"
        )

        self.assertEqual(
            result["maximum_delivery_days"],
            0,
        )

    def test_same_day_estimated_delivery_date(self):

        result = self.calculate_window(
            shipping_type="same_day"
        )

        self.assertEqual(
            result["estimated_delivery_date"],
            date(2027, 1, 10),
        )

    # ==============================================
    # Date calculation tests
    # ==============================================

    def test_default_start_date(self):

        result = self.calculate_window(
            start_date=None
        )

        self.assertEqual(
            result["start_date"],
            timezone.localdate(),
        )

    def test_month_boundary(self):

        result = self.calculate_window(
            start_date=date(2027, 1, 30)
        )

        self.assertEqual(
            result["latest_delivery_date"],
            date(2027, 2, 4),
        )

    def test_year_boundary(self):

        result = self.calculate_window(
            start_date=date(2027, 12, 29)
        )

        self.assertEqual(
            result["latest_delivery_date"],
            date(2028, 1, 3),
        )

    def test_leap_year_date_calculation(self):

        result = self.calculate_window(
            start_date=date(2028, 2, 27)
        )

        self.assertEqual(
            result["earliest_delivery_date"],
            date(2028, 2, 29),
        )

    def test_calculate_estimated_delivery_date(self):

        result = (
            DeliveryEstimationService.calculate_estimated_delivery_date(
                postal_code="500001",
                shipping_type="standard",
                start_date=date(2027, 1, 10),
            )
        )

        self.assertEqual(
            result,
            date(2027, 1, 15),
        )

    # ==============================================
    # Invalid estimation requests
    # ==============================================

    def test_invalid_postal_code(self):

        with self.assertRaises(ValidationError):

            self.calculate_window(
                postal_code="INVALID"
            )

    def test_unserviceable_postal_code(self):

        with self.assertRaises(ValidationError):

            self.calculate_window(
                postal_code="110001"
            )

    def test_invalid_shipping_type(self):

        with self.assertRaises(ValidationError):

            self.calculate_window(
                shipping_type="international"
            )

    def test_invalid_start_date(self):

        with self.assertRaises(ValidationError):

            self.calculate_window(
                start_date="2027-01-10"
            )

    def test_datetime_not_accepted(self):

        with self.assertRaises(ValidationError):

            self.calculate_window(
                start_date=datetime(2027, 1, 10, 12, 0)
            )

    def test_unsupported_express_delivery(self):

        self.zone.supports_express = False
        self.zone.save()

        with self.assertRaises(ValidationError):

            self.calculate_window(
                shipping_type="express"
            )

    def test_unsupported_same_day_delivery(self):

        self.zone.supports_same_day = False
        self.zone.save()

        with self.assertRaises(ValidationError):

            self.calculate_window(
                shipping_type="same_day"
            )

    def test_unsupported_cod(self):

        self.zone.supports_cod = False
        self.zone.save()

        with self.assertRaises(ValidationError):

            self.calculate_window()

    # ==============================================
    # Shipment estimate update tests
    # ==============================================

    def test_update_shipment_estimate(self):

        self.update_estimate()

        self.shipment.refresh_from_db()

        self.assertIsNotNone(
            self.shipment.estimated_delivery_date
        )

    def test_estimate_uses_shipment_creation_date(self):

        self.update_estimate()

        self.shipment.refresh_from_db()

        expected_date = (
            timezone.localdate(
                self.shipment.created_at
            ) + timedelta(days=5)
        )

        self.assertEqual(
            self.shipment.estimated_delivery_date,
            expected_date,
        )

    def test_estimate_update_is_idempotent(self):

        self.update_estimate()

        self.shipment.refresh_from_db()

        first_estimate = (
            self.shipment.estimated_delivery_date
        )

        self.update_estimate()

        self.shipment.refresh_from_db()

        self.assertEqual(
            self.shipment.estimated_delivery_date,
            first_estimate,
        )

    def test_existing_estimate_preserved(self):

        existing_date = (
            timezone.localdate() + timedelta(days=10)
        )

        self.shipment.estimated_delivery_date = (
            existing_date
        )

        self.shipment.save(
            update_fields=["estimated_delivery_date"]
        )

        self.update_estimate()

        self.shipment.refresh_from_db()

        self.assertEqual(
            self.shipment.estimated_delivery_date,
            existing_date,
        )

    def test_customer_cannot_update_estimate(self):

        with self.assertRaises(ValidationError):

            self.update_estimate(
                actor=self.customer
            )

    def test_nonexistent_shipment(self):

        with self.assertRaises(ValidationError):

            self.update_estimate(
                shipment_id=uuid.uuid4()
            )

    def test_cancelled_shipment_estimate_rejected(self):

        self.shipment.status = "cancelled"

        self.shipment.save(
            update_fields=["status"]
        )

        with self.assertRaises(ValidationError):

            self.update_estimate()

    def test_cancelled_order_estimate_rejected(self):

        self.order.status = "cancelled"

        self.order.save(
            update_fields=["status"]
        )

        with self.assertRaises(ValidationError):

            self.update_estimate()

    # ==============================================
    # Remaining delivery days
    # ==============================================

    def test_remaining_delivery_days(self):

        shipment = Shipment(
            status="in_transit",
            estimated_delivery_date=(
                timezone.localdate() + timedelta(days=3)
            ),
        )

        self.assertEqual(
            DeliveryEstimationService.get_remaining_delivery_days(
                shipment
            ),
            3,
        )

    def test_delivery_due_today(self):

        shipment = Shipment(
            estimated_delivery_date=timezone.localdate(),
        )

        self.assertEqual(
            DeliveryEstimationService.get_remaining_delivery_days(
                shipment
            ),
            0,
        )

    def test_overdue_shipment_remaining_days(self):

        shipment = Shipment(
            estimated_delivery_date=(
                timezone.localdate() - timedelta(days=3)
            ),
        )

        self.assertEqual(
            DeliveryEstimationService.get_remaining_delivery_days(
                shipment
            ),
            0,
        )

    def test_no_estimated_delivery_date(self):

        shipment = Shipment(
            estimated_delivery_date=None,
        )

        self.assertIsNone(
            DeliveryEstimationService.get_remaining_delivery_days(
                shipment
            )
        )

    def test_delivered_shipment_remaining_days(self):

        shipment = Shipment(
            status="delivered",
            delivered_at=timezone.now(),
            estimated_delivery_date=timezone.localdate(),
        )

        self.assertIsNone(
            DeliveryEstimationService.get_remaining_delivery_days(
                shipment
            )
        )

    # ==============================================
    # Delivery delay calculation
    # ==============================================

    def test_delayed_shipment_days(self):

        shipment = Shipment(
            status="in_transit",
            estimated_delivery_date=(
                timezone.localdate() - timedelta(days=4)
            ),
        )

        self.assertEqual(
            DeliveryEstimationService.get_delay_days(
                shipment
            ),
            4,
        )

    def test_shipment_not_delayed(self):

        shipment = Shipment(
            estimated_delivery_date=(
                timezone.localdate() + timedelta(days=3)
            ),
        )

        self.assertEqual(
            DeliveryEstimationService.get_delay_days(
                shipment
            ),
            0,
        )

    def test_delivered_late_shipment(self):

        shipment = Shipment(
            status="delivered",
            delivered_at=timezone.now(),
            estimated_delivery_date=(
                timezone.localdate() - timedelta(days=2)
            ),
        )

        self.assertEqual(
            DeliveryEstimationService.get_delay_days(
                shipment
            ),
            2,
        )

    def test_cancelled_shipment_not_delayed(self):

        shipment = Shipment(
            status="cancelled",
            estimated_delivery_date=(
                timezone.localdate() - timedelta(days=5)
            ),
        )

        self.assertEqual(
            DeliveryEstimationService.get_delay_days(
                shipment
            ),
            0,
        )

    def test_returned_shipment_not_delayed(self):

        shipment = Shipment(
            status="returned",
            estimated_delivery_date=(
                timezone.localdate() - timedelta(days=5)
            ),
        )

        self.assertEqual(
            DeliveryEstimationService.get_delay_days(
                shipment
            ),
            0,
        )

    # ==============================================
    # Customer delivery estimate tests
    # ==============================================

    def test_customer_delivery_estimate(self):

        self.update_estimate()

        result = (
            DeliveryEstimationService.get_delivery_estimate(
                self.customer,
                self.shipment.pk,
            )
        )

        self.assertEqual(
            result["tracking_number"],
            self.shipment.tracking_number,
        )

        self.assertIsNotNone(
            result["estimated_delivery_date"]
        )

    def test_other_customer_cannot_access_estimate(self):

        with self.assertRaises(ValidationError):

            DeliveryEstimationService.get_delivery_estimate(
                self.other_customer,
                self.shipment.pk,
            )

    # ==============================================
    # Administrator delayed shipment tests
    # ==============================================

    def test_get_delayed_shipments(self):

        self.shipment.estimated_delivery_date = (
            timezone.localdate() - timedelta(days=2)
        )

        self.shipment.save(
            update_fields=["estimated_delivery_date"]
        )

        shipments = (
            DeliveryEstimationService.get_delayed_shipments(
                self.admin
            )
        )

        self.assertIn(
            self.shipment,
            shipments,
        )

    def test_future_shipments_not_delayed(self):

        self.shipment.estimated_delivery_date = (
            timezone.localdate() + timedelta(days=2)
        )

        self.shipment.save(
            update_fields=["estimated_delivery_date"]
        )

        shipments = (
            DeliveryEstimationService.get_delayed_shipments(
                self.admin
            )
        )

        self.assertNotIn(
            self.shipment,
            shipments,
        )

    def test_cancelled_shipments_excluded(self):

        self.shipment.status = "cancelled"

        self.shipment.estimated_delivery_date = (
            timezone.localdate() - timedelta(days=2)
        )

        self.shipment.save(
            update_fields=[
                "status",
                "estimated_delivery_date",
            ]
        )

        shipments = (
            DeliveryEstimationService.get_delayed_shipments(
                self.admin
            )
        )

        self.assertNotIn(
            self.shipment,
            shipments,
        )

    def test_customer_cannot_list_delayed_shipments(self):

        with self.assertRaises(ValidationError):

            DeliveryEstimationService.get_delayed_shipments(
                self.customer
            )
