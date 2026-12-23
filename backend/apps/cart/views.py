"""
BharatOne Shopping Cart and Wishlist REST API Views.
"""

from django.core.exceptions import ValidationError

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError as APIValidationError

from drf_spectacular.utils import extend_schema

from .services import CartService, WishlistService
from .permissions import IsCustomer

from .serializers import (
    CartSerializer,
    CartItemSerializer,
    AddCartItemSerializer,
    UpdateCartItemSerializer,
    CartSummarySerializer,
    WishlistSerializer,
    WishlistItemSerializer,
    AddWishlistItemSerializer,
    MoveWishlistToCartSerializer,
    WishlistSummarySerializer,
)


# ==========================================
# Shared Service Execution
# ==========================================

def execute_service(service, **kwargs):
    """
    Converts Django validation errors into
    REST Framework validation errors.
    """

    try:
        return service(**kwargs)

    except ValidationError as exc:
        raise APIValidationError(
            {"detail": exc.messages}
        ) from exc


class AuthenticatedAPIView(APIView):
    """
    Base API view for authenticated customers.
    """

    permission_classes = [
        IsAuthenticated,
        IsCustomer,
    ]


# ==========================================
# Shopping Cart API
# ==========================================

class CartView(AuthenticatedAPIView):

    @extend_schema(
        tags=["Shopping Cart"],
        responses=CartSerializer,
    )
    def get(self, request):

        cart = CartService.get_or_create_cart(
            request.user
        )

        serializer = CartSerializer(
            cart,
            context={"request": request},
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )


# ==========================================
# Add Product to Shopping Cart
# ==========================================

class AddCartItemView(AuthenticatedAPIView):

    @extend_schema(
        tags=["Shopping Cart"],
        request=AddCartItemSerializer,
        responses={200: CartItemSerializer},
    )
    def post(self, request):

        serializer = AddCartItemSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        item = execute_service(
            CartService.add_item,
            user=request.user,
            **serializer.validated_data,
        )

        response_serializer = CartItemSerializer(
            item,
            context={"request": request},
        )

        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK,
        )


# ==========================================
# Update and Remove Shopping Cart Item
# ==========================================

class CartItemDetailView(AuthenticatedAPIView):

    @extend_schema(
        tags=["Shopping Cart"],
        request=UpdateCartItemSerializer,
        responses=CartItemSerializer,
    )
    def patch(self, request, item_id):

        serializer = UpdateCartItemSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        item = execute_service(
            CartService.update_quantity,
            user=request.user,
            item_id=item_id,
            quantity=serializer.validated_data[
                "quantity"
            ],
        )

        return Response(
            CartItemSerializer(
                item,
                context={"request": request},
            ).data,
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Shopping Cart"],
        responses={204: None},
    )
    def delete(self, request, item_id):

        execute_service(
            CartService.remove_item,
            user=request.user,
            item_id=item_id,
        )

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )


# ==========================================
# Clear Shopping Cart
# ==========================================

class ClearCartView(AuthenticatedAPIView):

    @extend_schema(
        tags=["Shopping Cart"],
        responses={204: None},
    )
    def delete(self, request):

        execute_service(
            CartService.clear_cart,
            user=request.user,
        )

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )


# ==========================================
# Shopping Cart Summary
# ==========================================

class CartSummaryView(AuthenticatedAPIView):

    @extend_schema(
        tags=["Shopping Cart"],
        responses=CartSummarySerializer,
    )
    def get(self, request):

        summary = CartService.get_cart_summary(
            request.user
        )

        serializer = CartSummarySerializer(
            summary
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )


# ==========================================
# Wishlist API
# ==========================================

class WishlistView(AuthenticatedAPIView):

    @extend_schema(
        tags=["Wishlist"],
        responses=WishlistSerializer,
    )
    def get(self, request):

        wishlist = (
            WishlistService.get_or_create_wishlist(
                request.user
            )
        )

        serializer = WishlistSerializer(
            wishlist,
            context={"request": request},
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )


# ==========================================
# Add Product to Wishlist
# ==========================================

class AddWishlistItemView(AuthenticatedAPIView):

    @extend_schema(
        tags=["Wishlist"],
        request=AddWishlistItemSerializer,
        responses={200: WishlistItemSerializer},
    )
    def post(self, request):

        serializer = AddWishlistItemSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        item = execute_service(
            WishlistService.add_item,
            user=request.user,
            **serializer.validated_data,
        )

        return Response(
            WishlistItemSerializer(
                item,
                context={"request": request},
            ).data,
            status=status.HTTP_200_OK,
        )


# ==========================================
# Remove Wishlist Item
# ==========================================

class WishlistItemDetailView(AuthenticatedAPIView):

    @extend_schema(
        tags=["Wishlist"],
        responses={204: None},
    )
    def delete(self, request, item_id):

        execute_service(
            WishlistService.remove_item,
            user=request.user,
            item_id=item_id,
        )

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )


# ==========================================
# Clear Wishlist
# ==========================================

class ClearWishlistView(AuthenticatedAPIView):

    @extend_schema(
        tags=["Wishlist"],
        responses={204: None},
    )
    def delete(self, request):

        execute_service(
            WishlistService.clear_wishlist,
            user=request.user,
        )

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )


# ==========================================
# Move Wishlist Product to Shopping Cart
# ==========================================

class MoveWishlistToCartView(AuthenticatedAPIView):

    @extend_schema(
        tags=["Wishlist"],
        request=MoveWishlistToCartSerializer,
        responses={200: CartItemSerializer},
    )
    def post(self, request, item_id):

        serializer = MoveWishlistToCartSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        cart_item = execute_service(
            WishlistService.move_to_cart,
            user=request.user,
            item_id=item_id,
            quantity=serializer.validated_data[
                "quantity"
            ],
        )

        return Response(
            CartItemSerializer(
                cart_item,
                context={"request": request},
            ).data,
            status=status.HTTP_200_OK,
        )


# ==========================================
# Wishlist Summary
# ==========================================

class WishlistSummaryView(AuthenticatedAPIView):

    @extend_schema(
        tags=["Wishlist"],
        responses=WishlistSummarySerializer,
    )
    def get(self, request):

        summary = (
            WishlistService.get_wishlist_summary(
                request.user
            )
        )

        serializer = WishlistSummarySerializer(
            summary
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )
