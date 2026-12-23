"""
Database models for BharatOne Order Management
and Checkout System.
"""

from decimal import Decimal

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models

from apps.core.models import BaseModel


class ShippingAddress(BaseModel):
    """
    Stores customer delivery addresses.
    """

    class AddressType(models.TextChoices):
        HOME = "home", "Home"
        WORK = "work", "Work"
        OTHER = "other", "Other"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="shipping_addresses",
    )

    full_name = models.CharField(max_length=150)

    phone_number = models.CharField(
        max_length=16,
        validators=[
            RegexValidator(
                regex=r"^\+?[1-9]\d{7,14}$",
                message="Enter a valid phone number.",
            )
        ],
    )

    address_type = models.CharField(
        max_length=10,
        choices=AddressType.choices,
        default=AddressType.HOME,
    )

    address_line_1 = models.CharField(max_length=255)

    address_line_2 = models.CharField(
        max_length=255,
        blank=True,
    )

    landmark = models.CharField(
        max_length=150,
        blank=True,
    )

    city = models.CharField(max_length=100)

    state = models.CharField(max_length=100)

    postal_code = models.CharField(
        max_length=6,
        validators=[
            RegexValidator(
                regex=r"^[1-9][0-9]{5}$",
                message="Enter a valid Indian PIN code.",
            )
        ],
    )

    country = models.CharField(
        max_length=2,
        default="IN",
        choices=[("IN", "India")],
    )

    is_default = models.BooleanField(default=False)

    class Meta:
        db_table = "shipping_addresses"

        verbose_name = "Shipping Address"

        verbose_name_plural = "Shipping Addresses"

        ordering = ["-is_default", "-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=models.Q(
                    is_default=True,
                    is_active=True,
                    is_deleted=False,
                ),
                name="unique_active_default_shipping_address",
            )
        ]

    def __str__(self):
        return f"{self.full_name} - {self.city}"

    @property
    def formatted_address(self):
        """
        Returns the complete formatted delivery address.
        """

        address_parts = [
            self.address_line_1,
            self.address_line_2,
            self.landmark,
            self.city,
            self.state,
            self.postal_code,
            self.get_country_display(),
        ]

        return ", ".join(
            part for part in address_parts if part
        )
