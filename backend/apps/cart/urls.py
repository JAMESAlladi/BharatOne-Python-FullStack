"""
BharatOne Shopping Cart and Wishlist URL Configuration.
"""

from django.urls import path

from .views import (
    CartView,
    AddCartItemView,
    CartItemDetailView,
    ClearCartView,
    CartSummaryView,
    WishlistView,
    AddWishlistItemView,
    WishlistItemDetailView,
    ClearWishlistView,
    MoveWishlistToCartView,
    WishlistSummaryView,
)


app_name = "cart"


urlpatterns = [

    # ======================================
    # Shopping Cart URLs
    # ======================================

    path(
        "",
        CartView.as_view(),
        name="cart-detail",
    ),

    path(
        "items/",
        AddCartItemView.as_view(),
        name="cart-item-add",
    ),

    path(
        "items/<uuid:item_id>/",
        CartItemDetailView.as_view(),
        name="cart-item-detail",
    ),

    path(
        "clear/",
        ClearCartView.as_view(),
        name="cart-clear",
    ),

    path(
        "summary/",
        CartSummaryView.as_view(),
        name="cart-summary",
    ),

    # ======================================
    # Wishlist URLs
    # ======================================

    path(
        "wishlist/",
        WishlistView.as_view(),
        name="wishlist-detail",
    ),

    path(
        "wishlist/items/",
        AddWishlistItemView.as_view(),
        name="wishlist-item-add",
    ),

    path(
        "wishlist/items/<uuid:item_id>/",
        WishlistItemDetailView.as_view(),
        name="wishlist-item-detail",
    ),

    path(
        "wishlist/clear/",
        ClearWishlistView.as_view(),
        name="wishlist-clear",
    ),

    path(
        "wishlist/items/<uuid:item_id>/move-to-cart/",
        MoveWishlistToCartView.as_view(),
        name="wishlist-move-to-cart",
    ),

    path(
        "wishlist/summary/",
        WishlistSummaryView.as_view(),
        name="wishlist-summary",
    ),
]
