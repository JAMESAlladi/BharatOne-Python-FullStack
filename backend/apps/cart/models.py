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

class CartItem(BaseModel):
    """
    Represents an individual product inside
    a customer's shopping cart.
    """

    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name="items",
    )

    product = models.ForeignKey(
        "products.Product",
        on_delete=models.CASCADE,
        related_name="cart_items",
    )

    quantity = models.PositiveIntegerField(
        default=1,
    )

    class Meta:
        db_table = "shopping_cart_items"

        verbose_name = "Shopping Cart Item"

        verbose_name_plural = "Shopping Cart Items"

        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["cart", "product"],
                name="unique_cart_product",
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1),
                name="cart_item_quantity_positive",
            ),
        ]

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"

    @property
    def unit_price(self):
        """
        Returns the current product selling price.
        """

        return self.product.selling_price

    @property
    def original_unit_price(self):
        """
        Returns the original product price.
        """

        return self.product.price

    @property
    def subtotal(self):
        """
        Returns the original price multiplied
        by the selected quantity.
        """

        return self.original_unit_price * self.quantity

    @property
    def total_price(self):
        """
        Returns the final price after discounts.
        """

        return self.unit_price * self.quantity

    @property
    def discount_amount(self):
        """
        Returns the total discount for this cart item.
        """

        return self.subtotal - self.total_price

    @property
    def available_quantity(self):
        """
        Returns the available product inventory.
        """

        inventory = getattr(
            self.product,
            "inventory",
            None,
        )

        if inventory is None:
            return 0

        if not inventory.is_active or inventory.is_deleted:
            return 0

        return max(
            inventory.quantity
            - inventory.reserved_quantity,
            0,
        )

    @property
    def is_available(self):
        """
        Checks product visibility, currency
        and available inventory.
        """

        product = self.product

        return (
            product.is_active
            and not product.is_deleted
            and product.status == "published"
            and product.category.is_active
            and not product.category.is_deleted
            and product.seller.is_active
            and product.seller.role == "seller"
            and (
                product.brand is None
                or (
                    product.brand.is_active
                    and not product.brand.is_deleted
                )
            )
            and product.currency == self.cart.currency
            and self.available_quantity >= self.quantity
        )



class Wishlist(BaseModel):
    """
    Represents a customer's personal wishlist.

    Each user can have one wishlist containing
    multiple saved products.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wishlist",
    )

    name = models.CharField(
        max_length=100,
        default="My Wishlist",
    )

    description = models.TextField(
        blank=True,
        default="",
    )

    class Meta:
        db_table = "wishlists"

        verbose_name = "Wishlist"

        verbose_name_plural = "Wishlists"

        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username} - {self.name}"

    @property
    def total_items(self):
        """
        Returns the number of active saved products.
        """

        return self.items.filter(
            is_active=True,
            is_deleted=False,
        ).count()

    @property
    def is_empty(self):
        """
        Checks whether the wishlist is empty.
        """

        return not self.items.filter(
            is_active=True,
            is_deleted=False,
        ).exists()


class WishlistItem(BaseModel):
    """
    Represents an individual product saved
    inside a customer's wishlist.
    """

    wishlist = models.ForeignKey(
        Wishlist,
        on_delete=models.CASCADE,
        related_name="items",
    )

    product = models.ForeignKey(
        "products.Product",
        on_delete=models.CASCADE,
        related_name="wishlist_items",
    )

    notes = models.CharField(
        max_length=500,
        blank=True,
        default="",
    )

    class Meta:
        db_table = "wishlist_items"

        verbose_name = "Wishlist Item"

        verbose_name_plural = "Wishlist Items"

        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["wishlist", "product"],
                name="unique_wishlist_product",
            ),
        ]

    def __str__(self):
        return (
            f"{self.wishlist.user.username} - "
            f"{self.product.name}"
        )

    @property
    def current_price(self):
        """
        Returns the current product selling price.
        """

        return self.product.selling_price

    @property
    def original_price(self):
        """
        Returns the original product price.
        """

        return self.product.price

    @property
    def discount_percentage(self):
        """
        Returns the current product discount percentage.
        """

        return self.product.discount_percentage

    @property
    def is_on_sale(self):
        """
        Checks whether the product has a discount.
        """

        return (
            self.product.discount_price is not None
            and self.product.discount_price
            < self.product.price
        )

    @property
    def is_available(self):
        """
        Checks whether the saved product is currently
        visible and available for purchase.
        """

        product = self.product

        inventory = getattr(
            product,
            "inventory",
            None,
        )

        return (
            product.is_active
            and not product.is_deleted
            and product.status == "published"
            and product.category.is_active
            and not product.category.is_deleted
            and product.seller.is_active
            and product.seller.role == "seller"
            and (
                product.brand is None
                or (
                    product.brand.is_active
                    and not product.brand.is_deleted
                )
            )
            and inventory is not None
            and inventory.is_active
            and not inventory.is_deleted
            and inventory.quantity
            > inventory.reserved_quantity
        )
