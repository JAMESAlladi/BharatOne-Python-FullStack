"""
BharatOne - User Serializer Tests

Tests registration validation, password security,
profile updates and protected account fields.

Project: BharatOne
Developer: James Alladi
Framework: Django REST Framework
License: MIT
"""

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.accounts.serializers import (
    UserRegistrationSerializer,
    UserProfileSerializer,
)


User = get_user_model()


# ==========================================
# REGISTRATION SERIALIZER TESTS
# ==========================================

class UserRegistrationSerializerTests(TestCase):

    def setUp(self):

        self.valid_data = {
            "username": "testcustomer",
            "email": "customer@example.com",
            "first_name": "Test",
            "last_name": "Customer",
            "phone_number": "+919876543210",
            "password": "ExampleSecure@2027!",
            "password_confirm": "ExampleSecure@2027!",
        }

    def test_valid_registration(self):

        serializer = UserRegistrationSerializer(
            data=self.valid_data
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

        user = serializer.save()

        self.assertIsNotNone(user.pk)

        self.assertEqual(
            user.username,
            "testcustomer",
        )

    def test_password_is_hashed(self):

        serializer = UserRegistrationSerializer(
            data=self.valid_data
        )

        self.assertTrue(serializer.is_valid())

        user = serializer.save()

        self.assertNotEqual(
            user.password,
            self.valid_data["password"],
        )

        self.assertTrue(
            user.check_password(
                self.valid_data["password"]
            )
        )

    def test_password_confirmation_mismatch(self):

        data = self.valid_data.copy()

        data["password_confirm"] = "DifferentPassword!"

        serializer = UserRegistrationSerializer(
            data=data
        )

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            "password_confirm",
            serializer.errors,
        )

    def test_weak_password(self):

        data = self.valid_data.copy()

        data["password"] = "12345"

        data["password_confirm"] = "12345"

        serializer = UserRegistrationSerializer(
            data=data
        )

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            "password",
            serializer.errors,
        )

    def test_invalid_email(self):

        data = self.valid_data.copy()

        data["email"] = "invalid-email"

        serializer = UserRegistrationSerializer(
            data=data
        )

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            "email",
            serializer.errors,
        )

    def test_duplicate_email(self):

        User.objects.create_user(
            username="existinguser",
            email="CUSTOMER@EXAMPLE.COM",
            password="ExampleSecure@2027!",
        )

        serializer = UserRegistrationSerializer(
            data=self.valid_data
        )

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            "email",
            serializer.errors,
        )

    def test_duplicate_username(self):

        User.objects.create_user(
            username="testcustomer",
            email="existing@example.com",
            password="ExampleSecure@2027!",
        )

        serializer = UserRegistrationSerializer(
            data=self.valid_data
        )

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            "username",
            serializer.errors,
        )

    def test_missing_required_field(self):

        data = self.valid_data.copy()

        data.pop("email")

        serializer = UserRegistrationSerializer(
            data=data
        )

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            "email",
            serializer.errors,
        )

    def test_unauthorized_role_assignment(self):

        data = self.valid_data.copy()

        data["role"] = "administrator"

        serializer = UserRegistrationSerializer(
            data=data
        )

        self.assertTrue(serializer.is_valid())

        user = serializer.save()

        self.assertEqual(
            user.role,
            User.Role.CUSTOMER,
        )

        self.assertFalse(user.is_staff)

        self.assertFalse(user.is_superuser)

    def test_password_excluded_from_response(self):

        serializer = UserRegistrationSerializer(
            data=self.valid_data
        )

        self.assertTrue(serializer.is_valid())

        serializer.save()

        self.assertNotIn(
            "password",
            serializer.data,
        )

        self.assertNotIn(
            "password_confirm",
            serializer.data,
        )


# ==========================================
# PROFILE SERIALIZER TESTS
# ==========================================

class UserProfileSerializerTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="profileuser",
            email="profile@example.com",
            password="ExampleSecure@2027!",
            first_name="Test",
            last_name="User",
        )

    def test_profile_serialization(self):

        serializer = UserProfileSerializer(
            instance=self.user
        )

        self.assertEqual(
            serializer.data["username"],
            "profileuser",
        )

        self.assertEqual(
            serializer.data["email"],
            "profile@example.com",
        )

    def test_full_name_field(self):

        serializer = UserProfileSerializer(
            instance=self.user
        )

        self.assertEqual(
            serializer.data["full_name"],
            "Test User",
        )

    def test_valid_profile_update(self):

        data = {
            "first_name": "James",
            "last_name": "Alladi",
            "bio": "Python Full-Stack Developer",
            "preferred_language": "te",
            "country": "IN",
        }

        serializer = UserProfileSerializer(
            instance=self.user,
            data=data,
            partial=True,
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

        serializer.save()

        self.user.refresh_from_db()

        self.assertEqual(
            self.user.first_name,
            "James",
        )

        self.assertEqual(
            self.user.preferred_language,
            "te",
        )

    def test_invalid_language(self):

        serializer = UserProfileSerializer(
            instance=self.user,
            data={"preferred_language": "xyz"},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            "preferred_language",
            serializer.errors,
        )

    def test_invalid_country(self):

        serializer = UserProfileSerializer(
            instance=self.user,
            data={"country": "XX"},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            "country",
            serializer.errors,
        )

    def test_bio_length_validation(self):

        serializer = UserProfileSerializer(
            instance=self.user,
            data={"bio": "A" * 501},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            "bio",
            serializer.errors,
        )

    def test_protected_fields(self):

        data = {
            "role": "administrator",
            "email": "changed@example.com",
            "username": "changeduser",
            "is_active": False,
            "is_email_verified": True,
            "is_phone_verified": True,
        }

        serializer = UserProfileSerializer(
            instance=self.user,
            data=data,
            partial=True,
        )

        self.assertTrue(serializer.is_valid())

        serializer.save()

        self.user.refresh_from_db()

        self.assertEqual(
            self.user.role,
            User.Role.CUSTOMER,
        )

        self.assertEqual(
            self.user.email,
            "profile@example.com",
        )

        self.assertEqual(
            self.user.username,
            "profileuser",
        )

        self.assertTrue(self.user.is_active)

        self.assertFalse(
            self.user.is_email_verified
        )

        self.assertFalse(
            self.user.is_phone_verified
        )

    def test_phone_verification_reset(self):

        self.user.phone_number = "+919876543210"

        self.user.is_phone_verified = True

        self.user.save()

        serializer = UserProfileSerializer(
            instance=self.user,
            data={
                "phone_number": "+919876543211"
            },
            partial=True,
        )

        self.assertTrue(serializer.is_valid())

        serializer.save()

        self.user.refresh_from_db()

        self.assertEqual(
            self.user.phone_number,
            "+919876543211",
        )

        self.assertFalse(
            self.user.is_phone_verified
        )
