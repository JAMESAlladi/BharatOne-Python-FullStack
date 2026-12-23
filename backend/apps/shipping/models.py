"""
Database models for BharatOne Shipping Management.
"""

from django.core.validators import RegexValidator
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
