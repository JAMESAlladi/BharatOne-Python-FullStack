"""
URL routing for BharatOne Order Management
and Checkout System.
"""

from django.urls import path

from .views import (
    ShippingAddressListCreateView,
    ShippingAddressDetailView,
    SetDefaultAddressView,
    CheckoutView,
    OrderListView,
    OrderDetailView,
    OrderNumberLookupView,
    OrderItemsView,
    OrderHistoryView,
    OrderSummaryView,
    OrderCancellationView,
    AdminOrderConfirmationView,
    AdminOrderStatusUpdateView,
)


app_name = "orders"


urlpatterns = [

    # Shipping Address Management

    path(
        "addresses/",
        ShippingAddressListCreateView.as_view(),
        name="address-list-create",
    ),

    path(
        "addresses/<uuid:address_id>/",
        ShippingAddressDetailView.as_view(),
        name="address-detail",
    ),

    path(
        "addresses/<uuid:address_id>/default/",
        SetDefaultAddressView.as_view(),
        name="address-set-default",
    ),

    # Checkout Management

    path(
        "checkout/",
        CheckoutView.as_view(),
        name="checkout",
    ),

    # Customer Order Management

    path(
        "orders/",
        OrderListView.as_view(),
        name="order-list",
    ),

    path(
        "orders/number/<str:order_number>/",
        OrderNumberLookupView.as_view(),
        name="order-number-lookup",
    ),

    path(
        "orders/<uuid:order_id>/",
        OrderDetailView.as_view(),
        name="order-detail",
    ),

    path(
        "orders/<uuid:order_id>/items/",
        OrderItemsView.as_view(),
        name="order-items",
    ),

    path(
        "orders/<uuid:order_id>/history/",
        OrderHistoryView.as_view(),
        name="order-history",
    ),

    path(
        "orders/<uuid:order_id>/summary/",
        OrderSummaryView.as_view(),
        name="order-summary",
    ),

    path(
        "orders/<uuid:order_id>/cancel/",
        OrderCancellationView.as_view(),
        name="order-cancel",
    ),

    # Administrative Order Management

    path(
        "admin/<uuid:order_id>/confirm/",
        AdminOrderConfirmationView.as_view(),
        name="admin-order-confirm",
    ),

    path(
        "admin/<uuid:order_id>/status/",
        AdminOrderStatusUpdateView.as_view(),
        name="admin-order-status",
    ),
]
