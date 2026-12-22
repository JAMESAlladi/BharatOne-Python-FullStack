"""
BharatOne E-commerce REST API Views.
"""

from django.db.models import Q
from django.db.models.functions import Coalesce

from django_filters.rest_framework import DjangoFilterBackend

from rest_framework import viewsets, filters
from rest_framework.permissions import AllowAny

from .models import Category, Brand, Product

from .filters import ProductFilter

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

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    filterset_class = ProductFilter

    search_fields = [
        "name",
        "sku",
        "short_description",
        "description",
        "category__name",
        "brand__name",
    ]

    ordering_fields = [
        "name",
        "price",
        "effective_price",
        "created_at",
        "updated_at",
    ]

    ordering = ["-created_at", "id"]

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
        ).annotate(
            effective_price=Coalesce(
                "discount_price",
                "price",
            )
        ).order_by("-created_at", "id")

    def get_serializer_class(self):

        if self.action == "retrieve":
            return ProductDetailSerializer

        return ProductListSerializer

    
      
