"""
BharatOne Shopping Cart and Wishlist Services.

Handles cart operations, wishlist operations,
business validation and database transactions.
"""

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.products.models import Product

from .models import (
    Cart,
    CartItem,
    Wishlist,
    WishlistItem,
)

from .validators import (
    validate_quantity,
    validate_cart_item,
    validate_product_availability,
)


# ==========================================
# Shared Product Service
# ==========================================

def get_product(product_id):
    """
    Retrieves a product using its unique identifier.
    """

    try:
        return Product.objects.select_related(
            "category",
            "brand",
            "seller",
            "inventory",
        ).get(id=product_id)

    except (
        Product.DoesNotExist,
        ValidationError,
        ValueError,
    ):
        raise ValidationError("Product not found.")


# ==========================================
# Shopping Cart Services
# ==========================================

class CartService:
    """
    Handles customer shopping cart operations.
    """

    @staticmethod
    @transaction.atomic
    def get_or_create_cart(user):
        """
        Retrieves or creates the user's shopping cart.
        """

        cart, created = (
            Cart.objects.select_for_update()
            .get_or_create(
                user=user,
                defaults={"currency": "INR"},
            )
        )

        if cart.is_deleted or not cart.is_active:
            cart.is_deleted = False
            cart.deleted_at = None
            cart.is_active = True
            cart.save()

        return cart

    @staticmethod
    @transaction.atomic
    def add_item(user, product_id, quantity=1):
        """
        Adds a product to the shopping cart.

        If the product already exists, its quantity
        is increased.
        """

        validate_quantity(quantity)

        cart = CartService.get_or_create_cart(user)

        product = get_product(product_id)

        item = CartItem.objects.select_for_update().filter(
            cart=cart,
            product=product,
        ).first()

        if (
            item is not None
            and item.is_active
            and not item.is_deleted
        ):
            new_quantity = item.quantity + quantity
        else:
            new_quantity = quantity

        validate_cart_item(
            product,
            new_quantity,
            cart.currency,
        )

        if item is None:
            item = CartItem.objects.create(
                cart=cart,
                product=product,
                quantity=new_quantity,
            )
        else:
            item.quantity = new_quantity
            item.is_active = True
            item.is_deleted = False
            item.deleted_at = None
            item.save()

        return item

    @staticmethod
    @transaction.atomic
    def update_quantity(user, item_id, quantity):
        """
        Updates an existing cart item's quantity.
        """

        validate_quantity(quantity)

        cart = CartService.get_or_create_cart(user)

        try:
            item = CartItem.objects.select_for_update().get(
                id=item_id,
                cart=cart,
                is_active=True,
                is_deleted=False,
            )

        except (
            CartItem.DoesNotExist,
            ValidationError,
            ValueError,
        ):
            raise ValidationError("Cart item not found.")

        product = get_product(item.product_id)

        validate_cart_item(
            product,
            quantity,
            cart.currency,
        )

        item.quantity = quantity
        item.save()

        return item

    @staticmethod
    @transaction.atomic
    def remove_item(user, item_id):
        """
        Soft deletes an item from the shopping cart.
        """

        cart = CartService.get_or_create_cart(user)

        try:
            item = CartItem.objects.select_for_update().get(
                id=item_id,
                cart=cart,
                is_active=True,
                is_deleted=False,
            )

        except (
            CartItem.DoesNotExist,
            ValidationError,
            ValueError,
        ):
            raise ValidationError("Cart item not found.")

        item.soft_delete()

        return True

    @staticmethod
    @transaction.atomic
    def clear_cart(user):
        """
        Removes all active items from the shopping cart.
        """

        cart = CartService.get_or_create_cart(user)

        items = CartItem.objects.select_for_update().filter(
            cart=cart,
            is_active=True,
            is_deleted=False,
        )

        removed_count = 0

        for item in items:
            item.soft_delete()
            removed_count += 1

        return removed_count

    @staticmethod
    @transaction.atomic
    def get_cart_summary(user):
        """
        Returns the customer's current cart summary.
        """

        cart = CartService.get_or_create_cart(user)

        return {
            "cart_id": str(cart.id),
            "currency": cart.currency,
            "total_items": cart.total_items,
            "unique_items": cart.unique_items,
            "subtotal": cart.subtotal,
            "total_discount": cart.total_discount,
            "total_amount": cart.total_amount,
            "is_empty": cart.is_empty,
        }


# ==========================================
# Wishlist Services
# ==========================================

class WishlistService:
    """
    Handles customer wishlist operations.
    """

    @staticmethod
    @transaction.atomic
    def get_or_create_wishlist(user):
        """
        Retrieves or creates the user's wishlist.
        """

        wishlist, created = (
            Wishlist.objects.select_for_update()
            .get_or_create(
                user=user,
                defaults={"name": "My Wishlist"},
            )
        )

        if wishlist.is_deleted or not wishlist.is_active:
            wishlist.is_deleted = False
            wishlist.deleted_at = None
            wishlist.is_active = True
            wishlist.save()

        return wishlist

    @staticmethod
    @transaction.atomic
    def add_item(user, product_id, notes=""):
        """
        Saves a product to the customer's wishlist.
        """

        if not isinstance(notes, str) or len(notes) > 500:
            raise ValidationError(
                "Notes must contain at most 500 characters."
            )

        wishlist = (
            WishlistService.get_or_create_wishlist(user)
        )

        product = get_product(product_id)

        validate_product_availability(product)

        item, created = (
            WishlistItem.objects.select_for_update()
            .get_or_create(
                wishlist=wishlist,
                product=product,
                defaults={"notes": notes},
            )
        )

        if not created:
            item.notes = notes
            item.is_active = True
            item.is_deleted = False
            item.deleted_at = None
            item.save()

        return item

    @staticmethod
    @transaction.atomic
    def remove_item(user, item_id):
        """
        Removes a saved product from the wishlist.
        """

        wishlist = (
            WishlistService.get_or_create_wishlist(user)
        )

        try:
            item = (
                WishlistItem.objects.select_for_update()
                .get(
                    id=item_id,
                    wishlist=wishlist,
                    is_active=True,
                    is_deleted=False,
                )
            )

        except (
            WishlistItem.DoesNotExist,
            ValidationError,
            ValueError,
        ):
            raise ValidationError(
                "Wishlist item not found."
            )

        item.soft_delete()

        return True

    @staticmethod
    @transaction.atomic
    def clear_wishlist(user):
        """
        Removes all active saved products.
        """

        wishlist = (
            WishlistService.get_or_create_wishlist(user)
        )

        items = (
            WishlistItem.objects.select_for_update()
            .filter(
                wishlist=wishlist,
                is_active=True,
                is_deleted=False,
            )
        )

        removed_count = 0

        for item in items:
            item.soft_delete()
            removed_count += 1

        return removed_count

    @staticmethod
    @transaction.atomic
    def move_to_cart(user, item_id, quantity=1):
        """
        Moves a saved wishlist product into the cart.

        The wishlist item is removed only after
        the shopping cart operation succeeds.
        """

        validate_quantity(quantity)

        wishlist = (
            WishlistService.get_or_create_wishlist(user)
        )

        try:
            item = (
                WishlistItem.objects.select_for_update()
                .get(
                    id=item_id,
                    wishlist=wishlist,
                    is_active=True,
                    is_deleted=False,
                )
            )

        except (
            WishlistItem.DoesNotExist,
            ValidationError,
            ValueError,
        ):
            raise ValidationError(
                "Wishlist item not found."
            )

        cart_item = CartService.add_item(
            user=user,
            product_id=item.product_id,
            quantity=quantity,
        )

        item.soft_delete()

        return cart_item

    @staticmethod
    @transaction.atomic
    def get_wishlist_summary(user):
        """
        Returns the customer's wishlist summary.
        """

        wishlist = (
            WishlistService.get_or_create_wishlist(user)
        )

        return {
            "wishlist_id": str(wishlist.id),
            "name": wishlist.name,
            "description": wishlist.description,
            "total_items": wishlist.total_items,
            "is_empty": wishlist.is_empty,
        }
