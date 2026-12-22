"""
BharatOne - Custom User Model

Handles user identity, account information,
application roles and account status.

Project: BharatOne
Developer: James Alladi
Framework: Django
Database: PostgreSQL
License: MIT
"""

from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Lower

from .managers import UserManager

class User(AbstractUser):
    """
    Custom user model for the BharatOne platform.
    """

    class Role(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        SELLER = "seller", "Seller"
        EMPLOYER = "employer", "Employer"

        RESTAURANT_MANAGER = (
            "restaurant_manager",
            "Restaurant Manager",
        )

        HOTEL_MANAGER = (
            "hotel_manager",
            "Hotel Manager",
        )

        HEALTHCARE_PROVIDER = (
            "healthcare_provider",
            "Healthcare Provider",
        )

        SUPPORT_AGENT = (
            "support_agent",
            "Support Agent",
        )

        ADMINISTRATOR = (
            "administrator",
            "Administrator",
        )

    # Email information
    email = models.EmailField(
        unique=True,
        verbose_name="Email Address",
    )

    # Phone number validation
    phone_validator = RegexValidator(
        regex=r"^\+?[1-9]\d{7,14}$",
        message=(
            "Enter a valid international phone number."
        ),
    )

    phone_number = models.CharField(
        max_length=16,
        validators=[phone_validator],
        blank=True,
    )

    # Application role
    role = models.CharField(
        max_length=30,
        choices=Role.choices,
        default=Role.CUSTOMER,
        db_index=True,
    )

    # Profile information
    profile_picture = models.ImageField(
        upload_to="profiles/",
        blank=True,
        null=True,
    )

    bio = models.TextField(
        max_length=500,
        blank=True,
    )

    # User preferences
    preferred_language = models.CharField(
        max_length=10,
        default="en",
    )

    country = models.CharField(
        max_length=2,
        default="IN",
    )

    # Verification status
    is_email_verified = models.BooleanField(
        default=False,
    )

    is_phone_verified = models.BooleanField(
        default=False,
    )

    # User timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    objects = UserManager()
  
    USERNAME_FIELD = "username"

    REQUIRED_FIELDS = ["email"]

        objects = UserManager()

    USERNAME_FIELD = "username"

    REQUIRED_FIELDS = ["email"]

    class Meta:
        db_table = "users"

        verbose_name = "User"

        verbose_name_plural = "Users"

        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                Lower("email"),
                name="users_email_case_insensitive_unique",
            ),
        ]


   


    def __str__(self):
        return self.username

    @property
    def full_name(self):
        """
        Return the user's full name.
        """
        return self.get_full_name() or self.username

    @property
    def is_customer(self):
        return self.role == self.Role.CUSTOMER

    @property
    def is_seller(self):
        return self.role == self.Role.SELLER

    @property
    def is_employer(self):
        return self.role == self.Role.EMPLOYER

    @property
    def is_administrator(self):
        return (
            self.role == self.Role.ADMINISTRATOR
            and self.is_staff
        )

    @property
    def is_verified(self):
        return (
            self.is_email_verified
            and self.is_phone_verified
        )

    def get_role_display_name(self):
        """
        Return the human-readable role name.
        """
        return self.get_role_display()
