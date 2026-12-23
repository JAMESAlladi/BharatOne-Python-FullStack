"""
URL configuration for BharatOne Shipping.
"""

from django.urls import path

from . import views


app_name = "shipping"


urlpatterns = [

    # ==============================================
    # Delivery partners and shipping zones
    # ==============================================

    path(
        "partners/",
        views.DeliveryPartnerListAPIView.as_view(),
        name="delivery-partners",
    ),

    path(
        "zones/",
        views.ShippingZoneListAPIView.as_view(),
        name="shipping-zones",
    ),

    # ==============================================
    # Shipping quotes and serviceability
    # ==============================================

    path(
        "quote/",
        views.ShippingQuoteAPIView.as_view(),
        name="shipping-quote",
    ),

    path(
        "serviceability/",
        views.ShippingServiceabilityAPIView.as_view(),
        name="shipping-serviceability",
    ),

    # ==============================================
    # Customer shipments
    # ==============================================

    path(
        "shipments/",
        views.CustomerShipmentListAPIView.as_view(),
        name="shipment-list",
    ),

    path(
        "shipments/tracking/<str:tracking_number>/",
        views.ShipmentByTrackingNumberAPIView.as_view(),
        name="shipment-by-tracking-number",
    ),

    path(
        "shipments/order/<uuid:order_id>/",
        views.ShipmentByOrderAPIView.as_view(),
        name="shipment-by-order",
    ),

    path(
        "shipments/<uuid:shipment_id>/",
        views.CustomerShipmentDetailAPIView.as_view(),
        name="shipment-detail",
    ),

    path(
        "shipments/<uuid:shipment_id>/timeline/",
        views.ShipmentTimelineAPIView.as_view(),
        name="shipment-timeline",
    ),

    path(
        "shipments/<uuid:shipment_id>/summary/",
        views.ShipmentSummaryAPIView.as_view(),
        name="shipment-summary",
    ),

    path(
        "shipments/<uuid:shipment_id>/estimate/",
        views.ShipmentEstimateAPIView.as_view(),
        name="shipment-estimate",
    ),

    path(
        "shipments/<uuid:shipment_id>/location/",
        views.ShipmentLatestLocationAPIView.as_view(),
        name="shipment-location",
    ),

    # ==============================================
    # Administrator shipment management
    # ==============================================

    path(
        "admin/shipments/",
        views.AdminShipmentListAPIView.as_view(),
        name="admin-shipment-list",
    ),

    path(
        "admin/shipments/create/",
        views.AdminShipmentCreateAPIView.as_view(),
        name="admin-shipment-create",
    ),

    path(
        "admin/shipments/delayed/",
        views.AdminDelayedShipmentListAPIView.as_view(),
        name="admin-delayed-shipments",
    ),

    path(
        "admin/shipments/<uuid:shipment_id>/",
        views.AdminShipmentDetailAPIView.as_view(),
        name="admin-shipment-detail",
    ),

    path(
        "admin/shipments/<uuid:shipment_id>/status/",
        views.AdminShipmentStatusAPIView.as_view(),
        name="admin-shipment-status",
    ),

    # ==============================================
    # Administrator delivery assignments
    # ==============================================

    path(
        "admin/shipments/<uuid:shipment_id>/assignments/",
        views.AdminAssignmentListAPIView.as_view(),
        name="admin-assignment-list",
    ),

    path(
        "admin/shipments/<uuid:shipment_id>/assign/",
        views.AdminAssignPartnerAPIView.as_view(),
        name="admin-assign-partner",
    ),

    path(
        "admin/assignments/<uuid:assignment_id>/status/",
        views.AdminAssignmentStatusAPIView.as_view(),
        name="admin-assignment-status",
    ),

    # ==============================================
    # Administrator tracking events
    # ==============================================

    path(
        "admin/shipments/<uuid:shipment_id>/tracking/",
        views.AdminTrackingEventCreateAPIView.as_view(),
        name="admin-tracking-event-create",
    ),

    # ==============================================
    # Administrator delivery estimates
    # ==============================================

    path(
        "admin/shipments/<uuid:shipment_id>/estimate/",
        views.AdminShipmentEstimateAPIView.as_view(),
        name="admin-shipment-estimate",
    ),
]
