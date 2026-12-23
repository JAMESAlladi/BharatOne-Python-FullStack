"""
REST API integration tests for BharatOne Shipping.
"""

import uuid

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.test import override_settings
from django.core.cache import cache

from rest_framework import status
from rest_framework.test import APITestCase

from apps.orders.models import Order

from apps.shipping.models import (
    DeliveryPartner,
    ShippingZone,
    Shipment,
)

from apps.shipping.services import ShipmentService
from apps.shipping.permissions import ShippingQuoteThrottle


User = get_user_model()


@override_settings(
    CACHES={
        "default": {
            "BACKEND": (
                "django.core.cache.backends.locmem.LocMemCache"
            ),
            "LOCATION": "shipping-api-test-cache",
        }
    }
)
class ShippingAPITests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        # Create test customer

        cls.customer = User.objects.create_user(
            username="shipping_api_customer",
            email="shipping.api@example.com",
            password="ShippingAPITest@12345",
        )

        # Create another customer

        cls.other_customer = User.objects.create_user(
            username="other_shipping_api_customer",
            email="other.shipping.api@example.com",
            password="ShippingAPITest@12345",
        )

        # Create administrator

        cls.admin = User.objects.create_superuser(
            username="shipping_api_admin",
            email="shipping.api.admin@example.com",
            password="ShippingAPIAdmin@12345",
        )

        # Create delivery partner

        cls.partner = DeliveryPartner.objects.create(
            name="BharatOne API Test Logistics",
            code="bharatone-api-logistics",
            supports_standard=True,
            supports_express=True,
            supports_cod=True,
            is_available=True,
        )

        # Create shipping zone

        cls.zone = ShippingZone.objects.create(
            name="Hyderabad API Test Zone",
            code="hyderabad-api-test",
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

    def setUp(self):

        cache.clear()

        self.addCleanup(cache.clear)

        self.client.force_authenticate(
            user=self.customer
        )

        self.base_url = "/api/v1/shipping/"

    # ==============================================
    # Helper methods
    # ==============================================

    def create_shipment(self):

        return ShipmentService.create_shipment(
            actor=self.admin,
            order_id=self.order.pk,
            shipping_type="standard",
        )

    def authenticate_admin(self):

        self.client.force_authenticate(
            user=self.admin
        )

    def authenticate_customer(self):

        self.client.force_authenticate(
            user=self.customer
        )

    def quote_data(self):

        return {
            "postal_code": "500001",
            "subtotal": "500.00",
            "shipping_type": "standard",
            "payment_method": "cod",
        }

    def assign_partner(self, shipment):

        self.authenticate_admin()

        return self.client.post(
            f"{self.base_url}admin/shipments/"
            f"{shipment.pk}/assign/",
            {
                "partner_id": str(self.partner.pk),
                "agent_name": "Test Delivery Agent",
            },
            format="json",
        )

    def accept_assignment(self, assignment_id):

        return self.client.post(
            f"{self.base_url}admin/assignments/"
            f"{assignment_id}/status/",
            {
                "new_status": "accepted",
            },
            format="json",
        )

    def update_shipment_status(
        self,
        shipment,
        new_status,
        reason="",
    ):

        return self.client.post(
            f"{self.base_url}admin/shipments/"
            f"{shipment.pk}/status/",
            {
                "new_status": new_status,
                "reason": reason,
            },
            format="json",
        )

    # ==============================================
    # Authentication tests
    # ==============================================

    def test_anonymous_partner_list_denied(self):

        self.client.force_authenticate(user=None)

        response = self.client.get(
            f"{self.base_url}partners/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_anonymous_shipment_list_denied(self):

        self.client.force_authenticate(user=None)

        response = self.client.get(
            f"{self.base_url}shipments/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_anonymous_quote_denied(self):

        self.client.force_authenticate(user=None)

        response = self.client.post(
            f"{self.base_url}quote/",
            self.quote_data(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    # ==============================================
    # Delivery partner API tests
    # ==============================================

    def test_delivery_partner_list(self):

        response = self.client.get(
            f"{self.base_url}partners/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["count"],
            1,
        )

    def test_unavailable_partner_hidden(self):

        self.partner.is_available = False
        self.partner.save()

        response = self.client.get(
            f"{self.base_url}partners/"
        )

        self.assertEqual(
            response.data["count"],
            0,
        )

    def test_partner_private_information_hidden(self):

        response = self.client.get(
            f"{self.base_url}partners/"
        )

        partner = response.data["results"][0]

        self.assertNotIn("email", partner)
        self.assertNotIn("phone_number", partner)

    # ==============================================
    # Shipping zone API tests
    # ==============================================

    def test_shipping_zone_list(self):

        response = self.client.get(
            f"{self.base_url}zones/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["count"],
            1,
        )

    def test_inactive_shipping_zone_hidden(self):

        self.zone.is_active = False
        self.zone.save()

        response = self.client.get(
            f"{self.base_url}zones/"
        )

        self.assertEqual(
            response.data["count"],
            0,
        )

    # ==============================================
    # Shipping quote API tests
    # ==============================================

    def test_standard_shipping_quote(self):

        response = self.client.post(
            f"{self.base_url}quote/",
            self.quote_data(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            Decimal(str(response.data["shipping_charge"])),
            Decimal("49.00"),
        )

    def test_free_shipping_quote(self):

        data = self.quote_data()

        data["subtotal"] = "1500.00"

        response = self.client.post(
            f"{self.base_url}quote/",
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(
            response.data["is_free_shipping"]
        )

    def test_express_shipping_quote(self):

        data = self.quote_data()

        data["shipping_type"] = "express"

        response = self.client.post(
            f"{self.base_url}quote/",
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            Decimal(str(response.data["shipping_charge"])),
            Decimal("99.00"),
        )

    def test_invalid_shipping_quote(self):

        data = self.quote_data()

        data["postal_code"] = "INVALID"

        response = self.client.post(
            f"{self.base_url}quote/",
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_negative_shipping_subtotal(self):

        data = self.quote_data()

        data["subtotal"] = "-100.00"

        response = self.client.post(
            f"{self.base_url}quote/",
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    # ==============================================
    # Serviceability API tests
    # ==============================================

    def test_serviceable_postal_code(self):

        response = self.client.post(
            f"{self.base_url}serviceability/",
            {"postal_code": "500001"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(
            response.data["is_serviceable"]
        )

    def test_unserviceable_postal_code(self):

        response = self.client.post(
            f"{self.base_url}serviceability/",
            {"postal_code": "110001"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertFalse(
            response.data["is_serviceable"]
        )

    # ==============================================
    # Customer shipment API tests
    # ==============================================

    def test_customer_shipment_list(self):

        self.create_shipment()

        response = self.client.get(
            f"{self.base_url}shipments/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["count"],
            1,
        )

    def test_customer_shipment_detail(self):

        shipment = self.create_shipment()

        response = self.client.get(
            f"{self.base_url}shipments/{shipment.pk}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["tracking_number"],
            shipment.tracking_number,
        )

    def test_track_by_tracking_number(self):

        shipment = self.create_shipment()

        response = self.client.get(
            f"{self.base_url}shipments/tracking/"
            f"{shipment.tracking_number}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_track_by_order(self):

        self.create_shipment()

        response = self.client.get(
            f"{self.base_url}shipments/order/"
            f"{self.order.pk}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_shipment_timeline(self):

        shipment = self.create_shipment()

        response = self.client.get(
            f"{self.base_url}shipments/"
            f"{shipment.pk}/timeline/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_shipment_summary(self):

        shipment = self.create_shipment()

        response = self.client.get(
            f"{self.base_url}shipments/"
            f"{shipment.pk}/summary/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["status"],
            "pending",
        )

    def test_shipment_estimate(self):

        shipment = self.create_shipment()

        response = self.client.get(
            f"{self.base_url}shipments/"
            f"{shipment.pk}/estimate/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_shipment_latest_location(self):

        shipment = self.create_shipment()

        response = self.client.get(
            f"{self.base_url}shipments/"
            f"{shipment.pk}/location/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIsNone(
            response.data["latest_location"]
        )

    # ==============================================
    # Shipment ownership tests
    # ==============================================

    def test_other_customer_shipment_list_empty(self):

        self.create_shipment()

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.get(
            f"{self.base_url}shipments/"
        )

        self.assertEqual(
            response.data["count"],
            0,
        )

    def test_other_customer_shipment_access_denied(self):

        shipment = self.create_shipment()

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.get(
            f"{self.base_url}shipments/{shipment.pk}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_other_customer_tracking_denied(self):

        shipment = self.create_shipment()

        self.client.force_authenticate(
            user=self.other_customer
        )

        response = self.client.get(
            f"{self.base_url}shipments/tracking/"
            f"{shipment.tracking_number}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    # ==============================================
    # Administrator API tests
    # ==============================================

    def test_customer_admin_list_denied(self):

        response = self.client.get(
            f"{self.base_url}admin/shipments/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_shipment_list(self):

        self.create_shipment()

        self.authenticate_admin()

        response = self.client.get(
            f"{self.base_url}admin/shipments/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_admin_shipment_detail(self):

        shipment = self.create_shipment()

        self.authenticate_admin()

        response = self.client.get(
            f"{self.base_url}admin/shipments/"
            f"{shipment.pk}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_admin_create_shipment(self):

        self.authenticate_admin()

        response = self.client.post(
            f"{self.base_url}admin/shipments/create/",
            {
                "order_id": str(self.order.pk),
                "shipping_type": "standard",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(
            Shipment.objects.filter(
                order=self.order
            ).exists()
        )

    def test_customer_cannot_create_shipment(self):

        response = self.client.post(
            f"{self.base_url}admin/shipments/create/",
            {
                "order_id": str(self.order.pk),
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_assign_delivery_partner(self):

        shipment = self.create_shipment()

        response = self.assign_partner(shipment)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

    def test_admin_accept_assignment(self):

        shipment = self.create_shipment()

        response = self.assign_partner(shipment)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        assignment_id = response.data["id"]

        response = self.accept_assignment(
            assignment_id
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["status"],
            "accepted",
        )

    def test_admin_assignment_list(self):

        shipment = self.create_shipment()

        self.assign_partner(shipment)

        response = self.client.get(
            f"{self.base_url}admin/shipments/"
            f"{shipment.pk}/assignments/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_admin_update_delivery_estimate(self):

        shipment = self.create_shipment()

        self.authenticate_admin()

        response = self.client.post(
            f"{self.base_url}admin/shipments/"
            f"{shipment.pk}/estimate/",
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        shipment.refresh_from_db()

        self.assertIsNotNone(
            shipment.estimated_delivery_date
        )

    def test_admin_delayed_shipments(self):

        self.authenticate_admin()

        response = self.client.get(
            f"{self.base_url}admin/shipments/delayed/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # ==============================================
    # Complete delivery lifecycle API test
    # ==============================================

    def test_complete_delivery_lifecycle(self):

        shipment = self.create_shipment()

        response = self.assign_partner(shipment)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        assignment_id = response.data["id"]

        response = self.accept_assignment(
            assignment_id
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        delivery_statuses = [
            "packed",
            "picked_up",
            "in_transit",
            "out_for_delivery",
            "delivered",
        ]

        for new_status in delivery_statuses:

            with self.subTest(new_status=new_status):

                response = self.update_shipment_status(
                    shipment,
                    new_status,
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK,
                    response.data,
                )

        shipment.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(
            shipment.status,
            "delivered",
        )

        self.assertEqual(
            self.order.status,
            "delivered",
        )

        self.authenticate_customer()

        response = self.client.get(
            f"{self.base_url}shipments/"
            f"{shipment.pk}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(
            response.data["is_delivered"]
        )

    # ==============================================
    # API rate limiting tests
    # ==============================================

    def test_quote_api_rate_limit(self):

        for _ in range(30):

            response = self.client.post(
                f"{self.base_url}quote/",
                self.quote_data(),
                format="json",
            )

            self.assertEqual(
                response.status_code,
                status.HTTP_200_OK,
            )

        response = self.client.post(
            f"{self.base_url}quote/",
            self.quote_data(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
        )
