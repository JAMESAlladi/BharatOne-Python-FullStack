"""
Django application configuration for BharatOne
Order Management and Checkout System.
"""

from django.apps import AppConfig


class OrdersConfig(AppConfig):
    """
    Configuration class for the Orders application.
    """

    default_auto_field = "django.db.models.BigAutoField"

    name = "apps.orders"

    label = "orders"

    verbose_name = "BharatOne Order Management and Checkout"
