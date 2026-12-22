"""
BharatOne - User Model and Manager Tests

Tests user creation, password security,
database constraints, roles and verification.

Project: BharatOne
Developer: James Alladi
Framework: Django
License: MIT
"""

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase


User = get_user_model()


class UserModelTests(TestCase):
    """
    Test the BharatOne custom user model.
    """

    def setUp(self):

        self.user = User.objects.create_user(
            username="testcustomer",
            email="customer@example.com",
            password="ExampleSecure@2027!",
            first_name="Test",
            last_name="Customer",
        )

    def test_user_creation(self):

        self.assertIsNotNone(self.user.pk)

        self.assertEqual(
            self.user.username,
            "testcustomer",
        )

    def test_user_string_representation(self):

        self.assertEqual(
            str(self.user),
            "testcustomer",
        )

    def test_user_full_name(self):

        self.assertEqual(
            self.user.full_name,
            "Test Customer",
        )

    def test_default_customer_role(self):

        self.assertEqual(
            self.user.role,
            User.Role.CUSTOMER,
        )

    def test_customer_property(self):

        self.assertTrue(
            self.user.is_customer
        )

    def test_default_country(self):

        self.assertEqual(
            self.user.country,
            "IN",
        )

    def test_default_language(self):

        self.assertEqual(
            self.user.preferred_language,
            "en",
        )

    def test_default_account_status(self):

        self.assertTrue(self.user.is_active)

        self.assertFalse(self.user.is_staff)

        self.assertFalse(
            self.user.is_superuser
        )

    def test_default_verification_status(self):

        self.assertFalse(
            self.user.is_email_verified
        )

        self.assertFalse(
            self.user.is_phone_verified
        )

        self.assertFalse(
            self.user.is_verified
        )

    def test_verified_user_property(self):

        self.user.is_email_verified = True

        self.user.is_phone_verified = True

        self.user.save()

        self.assertTrue(
            self.user.is_verified
        )


class UserManagerTests(TestCase):
    """
    Test custom user manager functionality.
    """

    def test_create_regular_user(self):

        user = User.objects.create_user(
            username="regularuser",
            email="regular@example.com",
            password="ExampleSecure@2027!",
        )

        self.assertEqual(
            user.role,
            User.Role.CUSTOMER,
        )

        self.assertFalse(user.is_staff)

        self.assertFalse(user.is_superuser)

    def test_password_hashing(self):

        password = "ExampleSecure@2027!"

        user = User.objects.create_user(
            username="passworduser",
            email="password@example.com",
            password=password,
        )

        self.assertNotEqual(
            user.password,
            password,
        )

        self.assertTrue(
            user.check_password(password)
        )

        self.assertFalse(
            user.check_password("WrongPassword")
        )

    def test_email_normalization(self):

        user = User.objects.create_user(
            username="emailuser",
            email="TEST@EXAMPLE.COM",
            password="ExampleSecure@2027!",
        )

        self.assertEqual(
            user.email,
            "test@example.com",
        )

    def test_missing_username(self):

        with self.assertRaises(ValueError):

            User.objects.create_user(
                username="",
                email="test@example.com",
                password="ExampleSecure@2027!",
            )

    def test_missing_email(self):

        with self.assertRaises(ValueError):

            User.objects.create_user(
                username="testuser",
                email="",
                password="ExampleSecure@2027!",
            )

    def test_missing_password(self):

        with self.assertRaises(ValueError):

            User.objects.create_user(
                username="testuser",
                email="test@example.com",
                password=None,
            )

    def test_create_superuser(self):

        admin = User.objects.create_superuser(
            username="adminuser",
            email="admin@example.com",
            password="AdminSecure@2027!",
        )

        self.assertTrue(admin.is_staff)

        self.assertTrue(admin.is_superuser)

        self.assertTrue(admin.is_active)

        self.assertEqual(
            admin.role,
            User.Role.ADMINISTRATOR,
        )

        self.assertTrue(
            admin.is_administrator
        )

    def test_invalid_superuser_permissions(self):

        with self.assertRaises(ValueError):

            User.objects.create_superuser(
                username="invalidadmin",
                email="invalid@example.com",
                password="AdminSecure@2027!",
                is_staff=False,
            )

    def test_unauthorized_role_assignment(self):

        with self.assertRaises(ValueError):

            User.objects.create_user(
                username="unauthorized",
                email="unauthorized@example.com",
                password="ExampleSecure@2027!",
                role=User.Role.ADMINISTRATOR,
            )

    def test_duplicate_email_prevention(self):

        User.objects.create_user(
            username="firstuser",
            email="duplicate@example.com",
            password="ExampleSecure@2027!",
        )

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                User.objects.create_user(
                    username="seconduser",
                    email="DUPLICATE@EXAMPLE.COM",
                    password="ExampleSecure@2027!",
                )


class UserDatabaseConstraintTests(TestCase):
    """
    Test database-level uniqueness constraints.
    """

    def test_duplicate_username(self):

        User.objects.create_user(
            username="duplicateuser",
            email="first@example.com",
            password="ExampleSecure@2027!",
        )

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                User.objects.create_user(
                    username="duplicateuser",
                    email="second@example.com",
                    password="ExampleSecure@2027!",
                )

    def test_case_insensitive_email_constraint(self):

        User.objects.create_user(
            username="firstuser",
            email="unique@example.com",
            password="ExampleSecure@2027!",
        )

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                User.objects.filter(
                    username="firstuser"
                ).update(
                    email="UNIQUE@EXAMPLE.COM"
                )

                User.objects.create_user(
                    username="seconduser",
                    email="unique@example.com",
                    password="ExampleSecure@2027!",
                )
