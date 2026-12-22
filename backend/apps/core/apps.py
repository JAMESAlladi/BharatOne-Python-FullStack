"""
BharatOne - Core Application Configuration

Configures the shared Django core application.

Project: BharatOne
Developer: James Alladi
License: MIT
"""

from django.apps import AppConfig


class CoreConfig(AppConfig):
    """Configuration for the BharatOne core application."""

    default_auto_field = "django.db.models.BigAutoField"

    name = "apps.core"

    label = "core"

    verbose_name = "BharatOne Core Infrastructure"
