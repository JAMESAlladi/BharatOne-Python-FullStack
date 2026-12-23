"""
BharatOne Shopping Cart and Wishlist Permissions.

Provides customer-role restrictions and
object-level ownership protection.
"""

from rest_framework.permissions import BasePermission

from .models import (
    Cart,
    CartItem,
    Wishlist,
    WishlistItem,
)


# ==========================================
# Customer Role Permission
# ==========================================

class IsCustomer(BasePermission):
    """
    Allows access only to authenticated,
    active customer accounts.
    """

    message = (
        "Only active customer accounts can "
        "access shopping carts and wishlists."
    )

    def has_permission(self, request, view):

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role == "customer"
        )


# ==========================================
# Shopping Cart Ownership Permission
# ==========================================

class IsCartOwner(BasePermission):
    """
    Ensures customers can access only
    their own shopping carts and cart items.
    """

    message = (
        "You do not have permission to "
        "access this shopping cart."
    )

    def has_object_permission(
        self,
        request,
        view,
        obj,
    ):

        user = request.user

        if not user.is_authenticated:
            return False

        if isinstance(obj, Cart):
            return obj.user_id == user.id

        if isinstance(obj, CartItem):
            return obj.cart.user_id == user.id

        return False


# ==========================================
# Wishlist Ownership Permission
# ==========================================

class IsWishlistOwner(BasePermission):
    """
    Ensures customers can access only
    their own wishlists and saved products.
    """

    message = (
        "You do not have permission to "
        "access this wishlist."
    )

    def has_object_permission(
        self,
        request,
        view,
        obj,
    ):

        user = request.user

        if not user.is_authenticated:
            return False

        if isinstance(obj, Wishlist):
            return obj.user_id == user.id

        if isinstance(obj, WishlistItem):
            return obj.wishlist.user_id == user.id

        return False
