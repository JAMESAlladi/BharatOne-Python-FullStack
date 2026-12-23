"""
BharatOne - Order Management Security and Permission Tests.
"""

from decimal import Decimal
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase

from apps.orders.models import ShippingAddress, Order

from apps.orders.permissions import (
    IsCustomer,
    IsOrderAdministrator,
    IsShippingAddressOwner,
    IsOrderOwner,
    CanCancelOrder,
    CanManageOrder,
)


User = get_user_model()


class PermissionTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        from apps.orders.tests.shipping_fixtures import create_test_shipping_zones
        create_test_shipping_zones()

        cls.customer = User.objects.create_user(
            username="permission_customer",
            email="permission.customer@example.com",
            password="TestPassword123!",
        )

        cls.other_customer = User.objects.create_user(
            username="permission_other",
            email="permission.other@example.com",
            password="TestPassword123!",
        )

        cls.seller = User.objects.create_user(
            username="permission_seller",
            email="permission.seller@example.com",
            password="TestPassword123!",
        )

        cls.seller.role = "seller"
        cls.seller.save(update_fields=["role"])

        cls.admin = User.objects.create_superuser(
            username="permission_admin",
            email="permission.admin@example.com",
            password="AdminPassword123!",
        )

        cls.staff = User.objects.create_user(
            username="permission_staff",
            email="permission.staff@example.com",
            password="TestPassword123!",
        )

        cls.staff.is_staff = True
        cls.staff.save(update_fields=["is_staff"])

        cls.address = ShippingAddress.objects.create(
            user=cls.customer,
            full_name="Test Customer",
            phone_number="+919876543210",
            address_type="home",
            address_line_1="Test Street",
            city="Hyderabad",
            state="Telangana",
            postal_code="500001",
            country="IN",
            is_default=True,
        )

        cls.order = Order.objects.create(
            user=cls.customer,
            shipping_address=cls.address,
            subtotal=Decimal("2000.00"),
            discount_amount=Decimal("200.00"),
            total_amount=Decimal("1800.00"),
        )

    def request_for(self, user):

        return SimpleNamespace(
            user=user,
            method="GET",
        )

    def check_permission(self, permission, user):

        return permission().has_permission(
            self.request_for(user),
            None,
        )

    def check_object_permission(
        self,
        permission,
        user,
        obj,
    ):

        return permission().has_object_permission(
            self.request_for(user),
            None,
            obj,
        )


class CustomerPermissionTests(PermissionTestCase):

    def test_active_customer_allowed(self):

        self.assertTrue(
            self.check_permission(
                IsCustomer,
                self.customer,
            )
        )

    def test_anonymous_user_denied(self):

        self.assertFalse(
            self.check_permission(
                IsCustomer,
                AnonymousUser(),
            )
        )

    def test_seller_denied(self):

        self.assertFalse(
            self.check_permission(
                IsCustomer,
                self.seller,
            )
        )

    def test_administrator_denied(self):

        self.assertFalse(
            self.check_permission(
                IsCustomer,
                self.admin,
            )
        )

    def test_inactive_customer_denied(self):

        self.customer.is_active = False

        self.assertFalse(
            self.check_permission(
                IsCustomer,
                self.customer,
            )
        )


class AdministratorPermissionTests(PermissionTestCase):

    def test_active_superuser_allowed(self):

        self.assertTrue(
            self.check_permission(
                IsOrderAdministrator,
                self.admin,
            )
        )

    def test_customer_denied(self):

        self.assertFalse(
            self.check_permission(
                IsOrderAdministrator,
                self.customer,
            )
        )

    def test_seller_denied(self):

        self.assertFalse(
            self.check_permission(
                IsOrderAdministrator,
                self.seller,
            )
        )

    def test_regular_staff_denied(self):

        self.assertFalse(
            self.check_permission(
                IsOrderAdministrator,
                self.staff,
            )
        )

    def test_anonymous_user_denied(self):

        self.assertFalse(
            self.check_permission(
                IsOrderAdministrator,
                AnonymousUser(),
            )
        )

    def test_inactive_superuser_denied(self):

        self.admin.is_active = False

        self.assertFalse(
            self.check_permission(
                IsOrderAdministrator,
                self.admin,
            )
        )


class ShippingAddressOwnershipTests(PermissionTestCase):

    def test_address_owner_allowed(self):

        self.assertTrue(
            self.check_object_permission(
                IsShippingAddressOwner,
                self.customer,
                self.address,
            )
        )

    def test_other_customer_denied(self):

        self.assertFalse(
            self.check_object_permission(
                IsShippingAddressOwner,
                self.other_customer,
                self.address,
            )
        )

    def test_anonymous_user_denied(self):

        self.assertFalse(
            self.check_object_permission(
                IsShippingAddressOwner,
                AnonymousUser(),
                self.address,
            )
        )

    def test_seller_denied(self):

        self.assertFalse(
            self.check_object_permission(
                IsShippingAddressOwner,
                self.seller,
                self.address,
            )
        )

    def test_deleted_address_denied(self):

        self.address.is_deleted = True

        self.assertFalse(
            self.check_object_permission(
                IsShippingAddressOwner,
                self.customer,
                self.address,
            )
        )

    def test_inactive_address_denied(self):

        self.address.is_active = False

        self.assertFalse(
            self.check_object_permission(
                IsShippingAddressOwner,
                self.customer,
                self.address,
            )
        )

    def test_inactive_owner_denied(self):

        self.customer.is_active = False

        self.assertFalse(
            self.check_object_permission(
                IsShippingAddressOwner,
                self.customer,
                self.address,
            )
        )

    def test_invalid_object_type_denied(self):

        self.assertFalse(
            self.check_object_permission(
                IsShippingAddressOwner,
                self.customer,
                self.order,
            )
        )


class OrderOwnershipTests(PermissionTestCase):

    def test_order_owner_allowed(self):

        self.assertTrue(
            self.check_object_permission(
                IsOrderOwner,
                self.customer,
                self.order,
            )
        )

    def test_other_customer_denied(self):

        self.assertFalse(
            self.check_object_permission(
                IsOrderOwner,
                self.other_customer,
                self.order,
            )
        )

    def test_seller_denied(self):

        self.assertFalse(
            self.check_object_permission(
                IsOrderOwner,
                self.seller,
                self.order,
            )
        )

    def test_anonymous_user_denied(self):

        self.assertFalse(
            self.check_object_permission(
                IsOrderOwner,
                AnonymousUser(),
                self.order,
            )
        )

    def test_deleted_order_denied(self):

        self.order.is_deleted = True

        self.assertFalse(
            self.check_object_permission(
                IsOrderOwner,
                self.customer,
                self.order,
            )
        )

    def test_inactive_order_denied(self):

        self.order.is_active = False

        self.assertFalse(
            self.check_object_permission(
                IsOrderOwner,
                self.customer,
                self.order,
            )
        )

    def test_inactive_owner_denied(self):

        self.customer.is_active = False

        self.assertFalse(
            self.check_object_permission(
                IsOrderOwner,
                self.customer,
                self.order,
            )
        )

    def test_invalid_object_type_denied(self):

        self.assertFalse(
            self.check_object_permission(
                IsOrderOwner,
                self.customer,
                self.address,
            )
        )


class OrderCancellationPermissionTests(PermissionTestCase):

    def can_cancel(self, user=None):

        return self.check_object_permission(
            CanCancelOrder,
            user if user is not None else self.customer,
            self.order,
        )

    def test_pending_order_allowed(self):

        self.assertTrue(self.can_cancel())

    def test_confirmed_order_allowed(self):

        self.order.status = Order.OrderStatus.CONFIRMED

        self.assertTrue(self.can_cancel())

    def test_processing_order_allowed(self):

        self.order.status = Order.OrderStatus.PROCESSING

        self.assertTrue(self.can_cancel())

    def test_packed_order_denied(self):

        self.order.status = Order.OrderStatus.PACKED

        self.assertFalse(self.can_cancel())

    def test_shipped_order_denied(self):

        self.order.status = Order.OrderStatus.SHIPPED

        self.assertFalse(self.can_cancel())

    def test_delivered_order_denied(self):

        self.order.status = Order.OrderStatus.DELIVERED

        self.assertFalse(self.can_cancel())

    def test_cancelled_order_denied(self):

        self.order.status = Order.OrderStatus.CANCELLED

        self.assertFalse(self.can_cancel())

    def test_returned_order_denied(self):

        self.order.status = Order.OrderStatus.RETURNED

        self.assertFalse(self.can_cancel())

    def test_paid_order_denied(self):

        self.order.payment_status = Order.PaymentStatus.PAID

        self.assertFalse(self.can_cancel())

    def test_partially_refunded_order_denied(self):

        self.order.payment_status = (
            Order.PaymentStatus.PARTIALLY_REFUNDED
        )

        self.assertFalse(self.can_cancel())

    def test_other_customer_denied(self):

        self.assertFalse(
            self.can_cancel(self.other_customer)
        )

    def test_deleted_order_denied(self):

        self.order.is_deleted = True

        self.assertFalse(self.can_cancel())

    def test_inactive_order_denied(self):

        self.order.is_active = False

        self.assertFalse(self.can_cancel())


class OrderManagementPermissionTests(PermissionTestCase):

    def can_manage(self, user):

        return self.check_object_permission(
            CanManageOrder,
            user,
            self.order,
        )

    def test_active_administrator_allowed(self):

        self.assertTrue(
            self.can_manage(self.admin)
        )

    def test_customer_denied(self):

        self.assertFalse(
            self.can_manage(self.customer)
        )

    def test_seller_denied(self):

        self.assertFalse(
            self.can_manage(self.seller)
        )

    def test_regular_staff_denied(self):

        self.assertFalse(
            self.can_manage(self.staff)
        )

    def test_anonymous_user_denied(self):

        self.assertFalse(
            self.can_manage(AnonymousUser())
        )

    def test_inactive_administrator_denied(self):

        self.admin.is_active = False

        self.assertFalse(
            self.can_manage(self.admin)
        )

    def test_deleted_order_denied(self):

        self.order.is_deleted = True

        self.assertFalse(
            self.can_manage(self.admin)
        )

    def test_inactive_order_denied(self):

        self.order.is_active = False

        self.assertFalse(
            self.can_manage(self.admin)
        )

    def test_invalid_object_type_denied(self):

        self.assertFalse(
            self.check_object_permission(
                CanManageOrder,
                self.admin,
                self.address,
            )
        )
