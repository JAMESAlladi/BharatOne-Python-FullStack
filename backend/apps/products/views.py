"""
BharatOne E-commerce REST API Views.
"""

from django.db.models import Q

from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from .models import Category, Brand, Product

from .serializers import (
    CategorySerializer,
    BrandSerializer,
    ProductListSerializer,
    ProductDetailSerializer,
)


# ==========================================
# CATEGORY API
# ==========================================

class CategoryViewSet(viewsets.ReadOnlyModelViewSet):

    serializer_class = CategorySerializer

    permission_classes = [AllowAny]

    lookup_field = "slug"

    def get_queryset(self):

        return Category.objects.filter(
            is_active=True,
            is_deleted=False,
        ).select_related("parent").order_by(
            "display_order",
            "name",
        )


# ==========================================
# BRAND API
# ==========================================

class BrandViewSet(viewsets.ReadOnlyModelViewSet):

    serializer_class = BrandSerializer

    permission_classes = [AllowAny]

    lookup_field = "slug"

    def get_queryset(self):

        return Brand.objects.filter(
            is_active=True,
            is_deleted=False,
        ).order_by("name")


# ==========================================
# PRODUCT API
# ==========================================

class ProductViewSet(viewsets.ReadOnlyModelViewSet):

    permission_classes = [AllowAny]

    lookup_field = "slug"

    def get_queryset(self):

        return Product.objects.filter(
            is_active=True,
            is_deleted=False,
            status=Product.Status.PUBLISHED,
            category__is_active=True,
            category__is_deleted=False,
            seller__is_active=True,
            seller__role="seller",
        ).filter(
            Q(brand__isnull=True)
            | Q(
                brand__is_active=True,
                brand__is_deleted=False,
            )
        ).select_related(
            "category",
            "category__parent",
            "brand",
            "inventory",
        ).order_by("-created_at")

    def get_serializer_class(self):

        if self.action == "retrieve":
            return ProductDetailSerializer

        return ProductListSerializer
