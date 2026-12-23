"""
Django application configuration for BharatOne Shipping.
"""

from django.apps import AppConfig


class ShippingConfig(AppConfig):
    """Configuration for the shipping application."""

    default_auto_field = "django.db.models.BigAutoField"

    name = "apps.shipping"

    label = "shipping"

    verbose_name = "BharatOne Shipping and Delivery Management"
