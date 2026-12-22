"""
BharatOne E-commerce Product Filters.
"""

import django_filters

from django.db.models import F, Q
from django.db.models.functions import Coalesce

from .models import Product


class ProductFilter(django_filters.FilterSet):

    category = django_filters.CharFilter(
        field_name="category__slug",
        lookup_expr="iexact",
    )

    brand = django_filters.CharFilter(
        field_name="brand__slug",
        lookup_expr="iexact",
    )

    min_price = django_filters.NumberFilter(
        method="filter_min_price",
    )

    max_price = django_filters.NumberFilter(
        method="filter_max_price",
    )

    is_featured = django_filters.BooleanFilter(
        field_name="is_featured",
    )

    in_stock = django_filters.BooleanFilter(
        method="filter_in_stock",
    )

    on_sale = django_filters.BooleanFilter(
        method="filter_on_sale",
    )

    class Meta:
        model = Product

        fields = (
            "category",
            "brand",
            "min_price",
            "max_price",
            "is_featured",
            "in_stock",
            "on_sale",
        )

    def filter_min_price(self, queryset, name, value):

        return queryset.annotate(
            effective_price=Coalesce(
                "discount_price",
                "price",
            )
        ).filter(
            effective_price__gte=value
        )

    def filter_max_price(self, queryset, name, value):

        return queryset.annotate(
            effective_price=Coalesce(
                "discount_price",
                "price",
            )
        ).filter(
            effective_price__lte=value
        )

    def filter_in_stock(self, queryset, name, value):

        stock_condition = Q(
            inventory__is_active=True,
            inventory__is_deleted=False,
            inventory__quantity__gt=F(
                "inventory__reserved_quantity"
            ),
        )

        if value:
            return queryset.filter(stock_condition)

        return queryset.exclude(stock_condition)

    def filter_on_sale(self, queryset, name, value):

        return queryset.filter(
            discount_price__isnull=not value
        )
