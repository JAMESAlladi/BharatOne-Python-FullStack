"""
Django application configuration for
BharatOne Payment Management System.
"""

from django.apps import AppConfig


class PaymentsConfig(AppConfig):
    """Configuration for the payments application."""

    default_auto_field = "django.db.models.BigAutoField"

    name = "apps.payments"

    label = "payments"

    verbose_name = "BharatOne Payment Management"
