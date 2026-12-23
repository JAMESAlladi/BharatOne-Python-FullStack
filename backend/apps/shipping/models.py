"""
Database models for BharatOne Shipping Management.
"""
from decimal import Decimal

from django.core.validators import (
    RegexValidator,
    MinValueValidator,
)

from django.db import models

from apps.core.models import BaseModel


class DeliveryPartner(BaseModel):
    """Represents a shipping and logistics provider."""

    class PartnerType(models.TextChoices):
        INTERNAL = "internal", "Internal Delivery"
        EXTERNAL = "external", "External Courier"

    name = models.CharField(max_length=150)

    code = models.SlugField(
        max_length=50,
        unique=True,
    )

    partner_type = models.CharField(
        max_length=20,
        choices=PartnerType.choices,
        default=PartnerType.EXTERNAL,
    )

    description = models.TextField(blank=True)

    email = models.EmailField(blank=True)

    phone_number = models.CharField(
        max_length=16,
        blank=True,
        validators=[
            RegexValidator(
                regex=r"^\+?[1-9]\d{7,14}$",
                message="Enter a valid phone number.",
            )
        ],
    )

    website = models.URLField(blank=True)

    supports_standard = models.BooleanField(
        default=True,
    )

    supports_express = models.BooleanField(
        default=False,
    )

    supports_same_day = models.BooleanField(
        default=False,
    )

    supports_cod = models.BooleanField(
        default=False,
    )

    is_available = models.BooleanField(
        default=True,
        db_index=True,
    )

    class Meta:
        db_table = "shipping_delivery_partners"

        verbose_name = "Delivery Partner"

        verbose_name_plural = "Delivery Partners"

        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def can_accept_shipments(self):
        return (
            self.is_active
            and not self.is_deleted
            and self.is_available
        )

    @property
    def supported_shipping_types(self):
        shipping_types = []

        if self.supports_standard:
            shipping_types.append("standard")

        if self.supports_express:
            shipping_types.append("express")

        if self.supports_same_day:
            shipping_types.append("same_day")

        return shipping_types
class ShippingZone(BaseModel):
    """Represents a geographical shipping region."""

    name = models.CharField(max_length=150)

    code = models.SlugField(
        max_length=50,
        unique=True,
    )

    description = models.TextField(blank=True)

    country = models.CharField(
        max_length=2,
        default="IN",
        choices=[("IN", "India")],
    )

    state = models.CharField(max_length=100)

    city = models.CharField(
        max_length=100,
        blank=True,
    )

    postal_code_prefix = models.CharField(
        max_length=6,
        unique=True,
        validators=[
            RegexValidator(
                regex=r"^[1-9][0-9]{0,5}$",
                message="Enter a valid Indian PIN code prefix.",
            )
        ],
    )

    standard_shipping_charge = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("49.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    express_shipping_charge = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("99.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    same_day_shipping_charge = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("149.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    free_shipping_threshold = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("999.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    minimum_delivery_days = models.PositiveIntegerField(
        default=2,
    )

    maximum_delivery_days = models.PositiveIntegerField(
        default=5,
    )

    supports_standard = models.BooleanField(default=True)

    supports_express = models.BooleanField(default=False)

    supports_same_day = models.BooleanField(default=False)

    supports_cod = models.BooleanField(default=True)

    class Meta:
        db_table = "shipping_zones"

        verbose_name = "Shipping Zone"

        verbose_name_plural = "Shipping Zones"

        ordering = ["state", "city", "name"]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    maximum_delivery_days__gte=models.F(
                        "minimum_delivery_days"
                    )
                ),
                name="shipping_zone_valid_delivery_days",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    standard_shipping_charge__gte=0,
                    express_shipping_charge__gte=0,
                    same_day_shipping_charge__gte=0,
                    free_shipping_threshold__gte=0,
                ),
                name="shipping_zone_nonnegative_charges",
            ),
        ]

    def __str__(self):
        return f"{self.name} - {self.state}"

    @property
    def is_serviceable(self):
        return self.is_active and not self.is_deleted

    @property
    def estimated_delivery_range(self):
        return (
            f"{self.minimum_delivery_days}-"
            f"{self.maximum_delivery_days} days"
        )

    def matches_postal_code(self, postal_code):
        return str(postal_code).startswith(
            self.postal_code_prefix
        )
