"""
BharatOne - Permissions and Security Tests

Tests unauthorized access, privilege escalation,
profile ownership and administrative permissions.

Project: BharatOne
Developer: James Alladi
Framework: Django REST Framework
License: MIT
"""

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import RequestFactory
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.admin import CustomUserAdmin


User = get_user_model()


# ==========================================
# API PERMISSION TESTS
# ==========================================

class AccountPermissionTests(APITestCase):

    def setUp(self):

        cache.clear()

        self.user = User.objects.create_user(
            username="customerone",
            email="customerone@example.com",
            password="ExampleSecure@2027!",
        )

        self.other_user = User.objects.create_user(
            username="customertwo",
            email="customertwo@example.com",
            password="ExampleSecure@2027!",
        )

        self.profile_url = reverse(
            "accounts:profile"
        )

        self.register_url = reverse(
            "accounts:register"
        )

        self.logout_url = reverse(
            "accounts:logout"
        )

        self.password_url = reverse(
            "accounts:change_password"
        )

        self.status_url = reverse(
            "accounts:account_status"
        )

    def authenticate_user(self):

        refresh = RefreshToken.for_user(
            self.user
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f"Bearer {refresh.access_token}"
            )
        )

        return refresh

    def test_unauthorized_profile_access(self):

        response = self.client.get(
            self.profile_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_unauthorized_profile_update(self):

        response = self.client.patch(
            self.profile_url,
            {"first_name": "Unauthorized"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_unauthorized_password_change(self):

        response = self.client.post(
            self.password_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_unauthorized_logout(self):

        response = self.client.post(
            self.logout_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_unauthorized_account_status(self):

        response = self.client.get(
            self.status_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_invalid_access_token(self):

        self.client.credentials(
            HTTP_AUTHORIZATION="Bearer invalid-token"
        )

        response = self.client.get(
            self.profile_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_registration_privilege_escalation(self):

        data = {
            "username": "newcustomer",
            "email": "newcustomer@example.com",
            "password": "NewSecure@2027!",
            "password_confirm": "NewSecure@2027!",
            "role": "administrator",
            "is_staff": True,
            "is_superuser": True,
        }

        response = self.client.post(
            self.register_url,
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        user = User.objects.get(
            username="newcustomer"
        )

        self.assertEqual(
            user.role,
            User.Role.CUSTOMER,
        )

        self.assertFalse(user.is_staff)

        self.assertFalse(user.is_superuser)

    def test_profile_privilege_escalation(self):

        self.authenticate_user()

        response = self.client.patch(
            self.profile_url,
            {
                "role": "administrator",
                "is_staff": True,
                "is_superuser": True,
                "is_email_verified": True,
                "is_phone_verified": True,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.user.refresh_from_db()

        self.assertEqual(
            self.user.role,
            User.Role.CUSTOMER,
        )

        self.assertFalse(self.user.is_staff)

        self.assertFalse(self.user.is_superuser)

        self.assertFalse(
            self.user.is_email_verified
        )

        self.assertFalse(
            self.user.is_phone_verified
        )

    def test_profile_ownership(self):

        self.authenticate_user()

        response = self.client.get(
            self.profile_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.user.pk,
        )

        self.assertNotEqual(
            response.data["id"],
            self.other_user.pk,
        )

    def test_cross_user_profile_update(self):

        self.authenticate_user()

        response = self.client.patch(
            self.profile_url,
            {
                "id": self.other_user.pk,
                "first_name": "Updated",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.user.refresh_from_db()

        self.other_user.refresh_from_db()

        self.assertEqual(
            self.user.first_name,
            "Updated",
        )

        self.assertEqual(
            self.other_user.first_name,
            "",
        )

    def test_cross_user_token_revocation(self):

        self.authenticate_user()

        other_refresh = RefreshToken.for_user(
            self.other_user
        )

        response = self.client.post(
            self.logout_url,
            {"refresh": str(other_refresh)},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # The other user's token must remain valid.
        RefreshToken(str(other_refresh))

    def test_inactive_user_access(self):

        self.authenticate_user()

        self.user.is_active = False

        self.user.save()

        response = self.client.get(
            self.profile_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )


# ==========================================
# DJANGO ADMIN PERMISSION TESTS
# ==========================================

class AdminPermissionTests(APITestCase):

    def setUp(self):

        self.factory = RequestFactory()

        self.user_admin = CustomUserAdmin(
            User,
            admin.site,
        )

        self.customer = User.objects.create_user(
            username="regularcustomer",
            email="regular@example.com",
            password="ExampleSecure@2027!",
        )

        self.superuser = User.objects.create_superuser(
            username="platformadmin",
            email="admin@example.com",
            password="AdminSecure@2027!",
        )

        self.staff_user = User.objects.create_user(
            username="staffmember",
            email="staff@example.com",
            password="StaffSecure@2027!",
        )

        self.staff_user.is_staff = True

        self.staff_user.save()

    def create_request(self, user):

        request = self.factory.get(
            "/admin/accounts/user/"
        )

        request.user = user

        return request

    def test_customer_admin_access_denied(self):

        request = self.create_request(
            self.customer
        )

        self.assertFalse(
            self.user_admin.has_module_permission(
                request
            )
        )

        self.assertFalse(
            self.user_admin.has_change_permission(
                request
            )
        )

    def test_staff_admin_access_denied(self):

        request = self.create_request(
            self.staff_user
        )

        self.assertFalse(
            self.user_admin.has_view_permission(
                request
            )
        )

        self.assertFalse(
            self.user_admin.has_add_permission(
                request
            )
        )

    def test_superuser_admin_access(self):

        request = self.create_request(
            self.superuser
        )

        self.assertTrue(
            self.user_admin.has_module_permission(
                request
            )
        )

        self.assertTrue(
            self.user_admin.has_view_permission(
                request
            )
        )

        self.assertTrue(
            self.user_admin.has_change_permission(
                request
            )
        )

    def test_superuser_self_deletion_prevention(self):

        request = self.create_request(
            self.superuser
        )

        self.assertFalse(
            self.user_admin.has_delete_permission(
                request,
                self.superuser,
            )
        )

    def test_superuser_can_delete_customer(self):

        request = self.create_request(
            self.superuser
        )

        self.assertTrue(
            self.user_admin.has_delete_permission(
                request,
                self.customer,
            )
        )

    def test_bulk_delete_disabled(self):

        request = self.create_request(
            self.superuser
        )

        actions = self.user_admin.get_actions(
            request
        )

        self.assertNotIn(
            "delete_selected",
            actions,
        )
