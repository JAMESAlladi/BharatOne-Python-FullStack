"""
BharatOne - Authentication API Tests

Tests registration, JWT login, token refresh,
profile management, password changes and logout.

Project: BharatOne
Developer: James Alladi
Framework: Django REST Framework
License: MIT
"""

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from rest_framework_simplejwt.tokens import RefreshToken


User = get_user_model()


class AuthenticationAPITests(APITestCase):

    def setUp(self):

        cache.clear()

        self.password = "ExampleSecure@2027!"

        self.user = User.objects.create_user(
            username="testuser",
            email="testuser@example.com",
            password=self.password,
            first_name="Test",
            last_name="User",
        )

        self.register_url = reverse(
            "accounts:register"
        )

        self.login_url = reverse(
            "accounts:login"
        )

        self.refresh_url = reverse(
            "accounts:token_refresh"
        )

        self.verify_url = reverse(
            "accounts:token_verify"
        )

        self.profile_url = reverse(
            "accounts:profile"
        )

        self.password_url = reverse(
            "accounts:change_password"
        )

        self.logout_url = reverse(
            "accounts:logout"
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

    # ==========================================
    # REGISTRATION API TESTS
    # ==========================================

    def test_successful_registration(self):

        data = {
            "username": "newcustomer",
            "email": "newcustomer@example.com",
            "password": "NewSecure@2027!",
            "password_confirm": "NewSecure@2027!",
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

        self.assertTrue(
            User.objects.filter(
                username="newcustomer"
            ).exists()
        )

        self.assertNotIn(
            "password",
            response.data,
        )

    def test_duplicate_registration(self):

        data = {
            "username": "testuser",
            "email": "testuser@example.com",
            "password": "NewSecure@2027!",
            "password_confirm": "NewSecure@2027!",
        }

        response = self.client.post(
            self.register_url,
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    # ==========================================
    # LOGIN API TESTS
    # ==========================================

    def test_successful_login(self):

        response = self.client.post(
            self.login_url,
            {
                "username": self.user.username,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn(
            "access",
            response.data,
        )

        self.assertIn(
            "refresh",
            response.data,
        )

    def test_invalid_login(self):

        response = self.client.post(
            self.login_url,
            {
                "username": self.user.username,
                "password": "IncorrectPassword!",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_inactive_user_login(self):

        self.user.is_active = False

        self.user.save()

        response = self.client.post(
            self.login_url,
            {
                "username": self.user.username,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    # ==========================================
    # JWT TOKEN TESTS
    # ==========================================

    def test_token_refresh(self):

        refresh = RefreshToken.for_user(
            self.user
        )

        response = self.client.post(
            self.refresh_url,
            {"refresh": str(refresh)},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn(
            "access",
            response.data,
        )

        self.assertIn(
            "refresh",
            response.data,
        )

        self.assertNotEqual(
            response.data["refresh"],
            str(refresh),
        )

    def test_invalid_refresh_token(self):

        response = self.client.post(
            self.refresh_url,
            {"refresh": "invalid-token"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_token_verification(self):

        refresh = RefreshToken.for_user(
            self.user
        )

        response = self.client.post(
            self.verify_url,
            {
                "token": str(
                    refresh.access_token
                )
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_rotated_refresh_token_rejected(self):

        refresh = RefreshToken.for_user(
            self.user
        )

        old_token = str(refresh)

        first_response = self.client.post(
            self.refresh_url,
            {"refresh": old_token},
            format="json",
        )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_200_OK,
        )

        second_response = self.client.post(
            self.refresh_url,
            {"refresh": old_token},
            format="json",
        )

        self.assertEqual(
            second_response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    # ==========================================
    # PROFILE API TESTS
    # ==========================================

    def test_authenticated_profile(self):

        self.authenticate_user()

        response = self.client.get(
            self.profile_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["username"],
            self.user.username,
        )

    def test_unauthenticated_profile(self):

        response = self.client.get(
            self.profile_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_profile_update(self):

        self.authenticate_user()

        response = self.client.patch(
            self.profile_url,
            {
                "first_name": "James",
                "last_name": "Alladi",
                "bio": "Python Full-Stack Developer",
                "preferred_language": "te",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.user.refresh_from_db()

        self.assertEqual(
            self.user.first_name,
            "James",
        )

        self.assertEqual(
            self.user.preferred_language,
            "te",
        )

    # ==========================================
    # PASSWORD CHANGE TESTS
    # ==========================================

    def test_successful_password_change(self):

        self.authenticate_user()

        new_password = "UpdatedSecure@2027!"

        response = self.client.post(
            self.password_url,
            {
                "old_password": self.password,
                "new_password": new_password,
                "confirm_password": new_password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password(
                new_password
            )
        )

        self.assertFalse(
            self.user.check_password(
                self.password
            )
        )

    def test_incorrect_old_password(self):

        self.authenticate_user()

        response = self.client.post(
            self.password_url,
            {
                "old_password": "WrongPassword!",
                "new_password": "UpdatedSecure@2027!",
                "confirm_password": "UpdatedSecure@2027!",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_password_change_revokes_refresh_token(self):

        refresh = self.authenticate_user()

        response = self.client.post(
            self.password_url,
            {
                "old_password": self.password,
                "new_password": "UpdatedSecure@2027!",
                "confirm_password": "UpdatedSecure@2027!",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.client.credentials()

        refresh_response = self.client.post(
            self.refresh_url,
            {"refresh": str(refresh)},
            format="json",
        )

        self.assertEqual(
            refresh_response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    # ==========================================
    # LOGOUT API TESTS
    # ==========================================

    def test_successful_logout(self):

        refresh = self.authenticate_user()

        response = self.client.post(
            self.logout_url,
            {"refresh": str(refresh)},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

    def test_blacklisted_token_rejected(self):

        refresh = self.authenticate_user()

        logout_response = self.client.post(
            self.logout_url,
            {"refresh": str(refresh)},
            format="json",
        )

        self.assertEqual(
            logout_response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.client.credentials()

        response = self.client.post(
            self.refresh_url,
            {"refresh": str(refresh)},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    # ==========================================
    # ACCOUNT STATUS TEST
    # ==========================================

    def test_account_status(self):

        self.authenticate_user()

        response = self.client.get(
            self.status_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["role"],
            User.Role.CUSTOMER,
        )

        self.assertTrue(
            response.data["is_active"]
        )

        self.assertFalse(
            response.data["is_verified"]
        )
