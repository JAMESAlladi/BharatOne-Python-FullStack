"""
BharatOne - Accounts Application Configuration

Configures the Django Accounts application
for authentication, authorization and
user account management.

Project: BharatOne
Developer: James Alladi
Framework: Django
License: MIT
"""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """
    Configuration for the BharatOne
    Accounts application.
    """

    # Default primary key field
    default_auto_field = "django.db.models.BigAutoField"

    # Full Python application path
    name = "apps.accounts"

    # Unique Django application label
    label = "accounts"

    # Human-readable application name
    verbose_name = "Accounts and User Management"
