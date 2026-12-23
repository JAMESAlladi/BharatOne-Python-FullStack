"""
BharatOne Shopping Cart and Wishlist Models.

Provides database models for customer shopping carts,
cart items, wishlists and saved products.
"""

from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class Cart(BaseModel):
    """
    Represents an individual user's shopping cart.
    Each user can have only one shopping cart.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="shopping_cart",
    )

    currency = models.CharField(
        max_length=3,
        default="INR",
    )

    class Meta:
        db_table = "shopping_carts"

        verbose_name = "Shopping Cart"

        verbose_name_plural = "Shopping Carts"

        ordering = ["-created_at"]

    def __str__(self):
        return f"Cart - {self.user.username}"

    @property
    def total_items(self):
        """
        Returns the total quantity of active cart items.
        """

        return sum(
            item.quantity
            for item in self.items.filter(
                is_active=True,
                is_deleted=False,
            )
        )

    @property
    def unique_items(self):
        """
        Returns the number of distinct active cart items.
        """

        return self.items.filter(
            is_active=True,
            is_deleted=False,
        ).count()

    @property
    def subtotal(self):
        """
        Returns the total original product price.
        """

        return sum(
            (
                item.product.price * item.quantity
                for item in self.items.filter(
                    is_active=True,
                    is_deleted=False,
                ).select_related("product")
            ),
            Decimal("0.00"),
        )

    @property
    def total_amount(self):
        """
        Returns the total amount after product discounts.
        """

        return sum(
            (
                item.product.selling_price * item.quantity
                for item in self.items.filter(
                    is_active=True,
                    is_deleted=False,
                ).select_related("product")
            ),
            Decimal("0.00"),
        )

    @property
    def total_discount(self):
        """
        Returns the total discount amount.
        """

        return self.subtotal - self.total_amount

    @property
    def is_empty(self):
        """
        Checks whether the shopping cart is empty.
        """

        return not self.items.filter(
            is_active=True,
            is_deleted=False,
        ).exists()
