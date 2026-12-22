"""
BharatOne Shopping Cart Application Configuration.
"""

from django.apps import AppConfig


class CartConfig(AppConfig):
    """
    Django configuration for the shopping cart
    and wishlist application.
    """

    default_auto_field = "django.db.models.BigAutoField"

    name = "apps.cart"

    label = "cart"

    verbose_name = "BharatOne Shopping Cart and Wishlist"
