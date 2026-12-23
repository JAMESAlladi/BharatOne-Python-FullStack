"""
Automated security and permission tests for BharatOne Shipping.
"""

import uuid

from decimal import Decimal
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.cache import cache
from django.test import TestCase, SimpleTestCase

from rest_framework.test import APIRequestFactory

from apps.orders.models import Order

from apps.shipping.models import (
    ShippingZone,
    Shipment,
    ShipmentTrackingEvent,
)

from apps.shipping.services import ShipmentService

from apps.shipping.permissions import (
    IsShippingCustomer,
    IsShippingAdministrator,
    IsShipmentOwner,
    IsCustomerVisibleTrackingEvent,
    ShippingQuoteThrottle,
    ShippingTrackingThrottle,
    ShippingAdminThrottle,
)


User = get_user_model()


# ==================================================
# Customer permission tests
# ==================================================


class ShippingCustomerPermissionTests(SimpleTestCase):

    def setUp(self):

        self.permission = IsShippingCustomer()

    def create_request(self, **kwargs):

        data = {
            "is_authenticated": True,
            "is_active": True,
            "role": "customer",
            "is_superuser": False,
        }

        data.update(kwargs)

        return SimpleNamespace(
            user=SimpleNamespace(**data)
        )

    def test_authenticated_customer_allowed(self):

        request = self.create_request()

        self.assertTrue(
            self.permission.has_permission(
                request,
                None,
            )
        )

    def test_anonymous_user_denied(self):

        request = SimpleNamespace(
            user=AnonymousUser()
        )

        self.assertFalse(
            self.permission.has_permission(
                request,
                None,
            )
        )

    def test_inactive_customer_denied(self):

        request = self.create_request(
            is_active=False
        )

        self.assertFalse(
            self.permission.has_permission(
                request,
                None,
            )
        )

    def test_unauthenticated_customer_denied(self):

        request = self.create_request(
            is_authenticated=False
        )

        self.assertFalse(
            self.permission.has_permission(
                request,
                None,
            )
        )

    def test_seller_denied(self):

        request = self.create_request(
            role="seller"
        )

        self.assertFalse(
            self.permission.has_permission(
                request,
                None,
            )
        )

    def test_administrator_role_denied(self):

        request = self.create_request(
            role="administrator",
            is_superuser=True,
        )

        self.assertFalse(
            self.permission.has_permission(
                request,
                None,
            )
        )

    def test_support_agent_denied(self):

        request = self.create_request(
            role="support_agent"
        )

        self.assertFalse(
            self.permission.has_permission(
                request,
                None,
            )
        )


# ==================================================
# Administrator permission tests
# ==================================================


class ShippingAdministratorPermissionTests(
    SimpleTestCase
):

    def setUp(self):

        self.permission = IsShippingAdministrator()

    def create_request(self, **kwargs):

        data = {
            "is_authenticated": True,
            "is_active": True,
            "role": "administrator",
            "is_superuser": True,
            "is_staff": True,
        }

        data.update(kwargs)

        return SimpleNamespace(
            user=SimpleNamespace(**data)
        )

    def test_superuser_allowed(self):

        request = self.create_request()

        self.assertTrue(
            self.permission.has_permission(
                request,
                None,
            )
        )

    def test_regular_customer_denied(self):

        request = self.create_request(
            role="customer",
            is_superuser=False,
            is_staff=False,
        )

        self.assertFalse(
            self.permission.has_permission(
                request,
                None,
            )
        )

    def test_staff_without_superuser_denied(self):

        request = self.create_request(
            is_superuser=False,
            is_staff=True,
        )

        self.assertFalse(
            self.permission.has_permission(
                request,
                None,
            )
        )

    def test_inactive_superuser_denied(self):

        request = self.create_request(
            is_active=False
        )

        self.assertFalse(
            self.permission.has_permission(
                request,
                None,
            )
        )

    def test_unauthenticated_superuser_denied(self):

        request = self.create_request(
            is_authenticated=False
        )

        self.assertFalse(
            self.permission.has_permission(
                request,
                None,
            )
        )

    def test_anonymous_user_denied(self):

        request = SimpleNamespace(
            user=AnonymousUser()
        )

        self.assertFalse(
            self.permission.has_permission(
                request,
                None,
            )
        )


# ==================================================
# Shipment ownership permission tests
# ==================================================


class ShipmentOwnershipPermissionTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.customer = User.objects.create_user(
            username="permission_customer",
            email="permission.customer@example.com",
            password="PermissionTest@12345",
        )

        cls.other_customer = User.objects.create_user(
            username="other_permission_customer",
            email="other.permission@example.com",
            password="PermissionTest@12345",
        )

        cls.admin = User.objects.create_superuser(
            username="permission_admin",
            email="permission.admin@example.com",
            password="PermissionAdmin@12345",
        )

        cls.zone = ShippingZone.objects.create(
            name="Hyderabad Permission Zone",
            code="hyderabad-permission",
            country="IN",
            state="Telangana",
            city="Hyderabad",
            postal_code_prefix="500",
            supports_standard=True,
            supports_cod=True,
        )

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

        cls.shipment = ShipmentService.create_shipment(
            actor=cls.admin,
            order_id=cls.order.pk,
            shipping_type="standard",
        )

    def setUp(self):

        self.permission = IsShipmentOwner()

    def request_for(self, user):

        return SimpleNamespace(user=user)

    def test_customer_permission_allowed(self):

        request = self.request_for(self.customer)

        self.assertTrue(
            self.permission.has_permission(
                request,
                None,
            )
        )

    def test_owner_can_access_shipment(self):

        request = self.request_for(self.customer)

        self.assertTrue(
            self.permission.has_object_permission(
                request,
                None,
                self.shipment,
            )
        )

    def test_other_customer_cannot_access_shipment(self):

        request = self.request_for(
            self.other_customer
        )

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.shipment,
            )
        )

    def test_anonymous_user_denied(self):

        request = self.request_for(
            AnonymousUser()
        )

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.shipment,
            )
        )

    def test_administrator_denied_customer_ownership(self):

        request = self.request_for(self.admin)

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.shipment,
            )
        )

    def test_inactive_customer_denied(self):

        self.customer.is_active = False

        request = self.request_for(self.customer)

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.shipment,
            )
        )

    def test_deleted_shipment_denied(self):

        self.shipment.is_deleted = True

        request = self.request_for(self.customer)

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.shipment,
            )
        )

    def test_inactive_shipment_denied(self):

        self.shipment.is_active = False

        request = self.request_for(self.customer)

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.shipment,
            )
        )

    def test_deleted_order_denied(self):

        self.order.is_deleted = True

        self.shipment.order = self.order

        request = self.request_for(self.customer)

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.shipment,
            )
        )

    def test_inactive_order_denied(self):

        self.order.is_active = False

        self.shipment.order = self.order

        request = self.request_for(self.customer)

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.shipment,
            )
        )

    def test_invalid_object_denied(self):

        request = self.request_for(self.customer)

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.order,
            )
        )


# ==================================================
# Tracking event visibility permission tests
# ==================================================


class TrackingEventVisibilityTests(SimpleTestCase):

    def setUp(self):

        self.permission = (
            IsCustomerVisibleTrackingEvent()
        )

        self.customer = User(
            username="tracking_owner",
            role="customer",
            is_active=True,
        )

        self.customer.pk = 1001

        self.other_customer = User(
            username="other_tracking_owner",
            role="customer",
            is_active=True,
        )

        self.other_customer.pk = 1002

        self.order = Order(
            user=self.customer,
            is_active=True,
            is_deleted=False,
        )

        self.shipment = Shipment(
            order=self.order,
            is_active=True,
            is_deleted=False,
        )

        self.event = ShipmentTrackingEvent(
            shipment=self.shipment,
            event_type="created",
            current_status="pending",
            title="Shipment created",
            is_customer_visible=True,
            is_active=True,
            is_deleted=False,
        )

    def request_for(self, user):

        return SimpleNamespace(user=user)

    def test_customer_permission_allowed(self):

        request = self.request_for(self.customer)

        self.assertTrue(
            self.permission.has_permission(
                request,
                None,
            )
        )

    def test_visible_event_allowed(self):

        request = self.request_for(self.customer)

        self.assertTrue(
            self.permission.has_object_permission(
                request,
                None,
                self.event,
            )
        )

    def test_private_event_denied(self):

        self.event.is_customer_visible = False

        request = self.request_for(self.customer)

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.event,
            )
        )

    def test_deleted_event_denied(self):

        self.event.is_deleted = True

        request = self.request_for(self.customer)

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.event,
            )
        )

    def test_inactive_event_denied(self):

        self.event.is_active = False

        request = self.request_for(self.customer)

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.event,
            )
        )

    def test_other_customer_event_denied(self):

        request = self.request_for(
            self.other_customer
        )

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.event,
            )
        )

    def test_anonymous_user_event_denied(self):

        request = self.request_for(
            AnonymousUser()
        )

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.event,
            )
        )

    def test_deleted_shipment_event_denied(self):

        self.shipment.is_deleted = True

        request = self.request_for(self.customer)

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.event,
            )
        )

    def test_invalid_event_object_denied(self):

        request = self.request_for(self.customer)

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.shipment,
            )
        )


# ==================================================
# API throttle configuration tests
# ==================================================


class ShippingThrottleConfigurationTests(
    SimpleTestCase
):

    def test_quote_throttle_rate(self):

        throttle = ShippingQuoteThrottle()

        self.assertEqual(
            throttle.rate,
            "30/min",
        )

    def test_tracking_throttle_rate(self):

        throttle = ShippingTrackingThrottle()

        self.assertEqual(
            throttle.rate,
            "60/min",
        )

    def test_admin_throttle_rate(self):

        throttle = ShippingAdminThrottle()

        self.assertEqual(
            throttle.rate,
            "120/min",
        )

    def test_quote_throttle_scope(self):

        self.assertEqual(
            ShippingQuoteThrottle.scope,
            "shipping_quote",
        )

    def test_tracking_throttle_scope(self):

        self.assertEqual(
            ShippingTrackingThrottle.scope,
            "shipping_tracking",
        )

    def test_admin_throttle_scope(self):

        self.assertEqual(
            ShippingAdminThrottle.scope,
            "shipping_admin",
        )

    def test_quote_throttle_duration(self):

        throttle = ShippingQuoteThrottle()

        self.assertEqual(throttle.num_requests, 30)
        self.assertEqual(throttle.duration, 60)

    def test_tracking_throttle_duration(self):

        throttle = ShippingTrackingThrottle()

        self.assertEqual(throttle.num_requests, 60)
        self.assertEqual(throttle.duration, 60)

    def test_admin_throttle_duration(self):

        throttle = ShippingAdminThrottle()

        self.assertEqual(throttle.num_requests, 120)
        self.assertEqual(throttle.duration, 60)


# ==================================================
# API throttle enforcement tests
# ==================================================


class ShippingThrottleEnforcementTests(
    SimpleTestCase
):

    def setUp(self):

        self.factory = APIRequestFactory()

        self.user = SimpleNamespace(
            pk=uuid.uuid4(),
            is_authenticated=True,
        )

    def create_request(self, user=None):

        request = self.factory.get(
            "/api/v1/shipping/shipments/"
        )

        request.user = user or self.user

        return request

    def check_rate_limit(
        self,
        throttle_class,
        limit,
    ):

        request = self.create_request()

        throttle = throttle_class()

        cache_key = throttle.get_cache_key(
            request,
            None,
        )

        cache.delete(cache_key)

        self.addCleanup(
            cache.delete,
            cache_key,
        )

        for _ in range(limit):

            self.assertTrue(
                throttle_class().allow_request(
                    request,
                    None,
                )
            )

        self.assertFalse(
            throttle_class().allow_request(
                request,
                None,
            )
        )

    def test_quote_rate_limit_enforced(self):

        self.check_rate_limit(
            ShippingQuoteThrottle,
            30,
        )

    def test_tracking_rate_limit_enforced(self):

        self.check_rate_limit(
            ShippingTrackingThrottle,
            60,
        )

    def test_admin_rate_limit_enforced(self):

        self.check_rate_limit(
            ShippingAdminThrottle,
            120,
        )

    def test_different_users_have_separate_limits(self):

        first_request = self.create_request()

        second_user = SimpleNamespace(
            pk=uuid.uuid4(),
            is_authenticated=True,
        )

        second_request = self.create_request(
            second_user
        )

        throttle = ShippingQuoteThrottle()

        first_key = throttle.get_cache_key(
            first_request,
            None,
        )

        second_key = throttle.get_cache_key(
            second_request,
            None,
        )

        self.assertNotEqual(
            first_key,
            second_key,
        )

    def test_different_scopes_have_separate_limits(self):

        request = self.create_request()

        quote_key = ShippingQuoteThrottle().get_cache_key(
            request,
            None,
        )

        tracking_key = (
            ShippingTrackingThrottle().get_cache_key(
                request,
                None,
            )
        )

        admin_key = ShippingAdminThrottle().get_cache_key(
            request,
            None,
        )

        self.assertEqual(
            len({
                quote_key,
                tracking_key,
                admin_key,
            }),
            3,
        )
