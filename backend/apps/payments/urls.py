"""
URL routing for BharatOne Payment Management.

Provides customer payment endpoints, administrator
refund operations and Razorpay webhook integration.
"""

from django.urls import path

from .views import (
    PaymentListCreateView,
    PaymentDetailView,
    PaymentReferenceView,
    PaymentSummaryView,
    PaymentCheckoutView,
    PaymentAttemptListCreateView,
    PaymentVerifyView,
    PaymentRefundListView,
    PaymentRefundDetailView,
    AdminRefundRequestView,
    AdminRefundProcessView,
    AdminRefundRefreshView,
    AdminRefundCancelView,
    AdminWebhookEventListView,
    RazorpayWebhookView,
)


app_name = "payments"


urlpatterns = [

    # ==========================================
    # CUSTOMER PAYMENT ENDPOINTS
    # ==========================================

    path(
        "",
        PaymentListCreateView.as_view(),
        name="payment-list-create",
    ),

    path(
        "reference/<str:payment_reference>/",
        PaymentReferenceView.as_view(),
        name="payment-reference",
    ),

    path(
        "<uuid:payment_id>/",
        PaymentDetailView.as_view(),
        name="payment-detail",
    ),

    path(
        "<uuid:payment_id>/summary/",
        PaymentSummaryView.as_view(),
        name="payment-summary",
    ),

    path(
        "<uuid:payment_id>/checkout/",
        PaymentCheckoutView.as_view(),
        name="payment-checkout",
    ),

    # ==========================================
    # PAYMENT ATTEMPTS
    # ==========================================

    path(
        "<uuid:payment_id>/attempts/",
        PaymentAttemptListCreateView.as_view(),
        name="payment-attempts",
    ),

    # ==========================================
    # PAYMENT VERIFICATION
    # ==========================================

    path(
        "<uuid:payment_id>/verify/",
        PaymentVerifyView.as_view(),
        name="payment-verify",
    ),

    # ==========================================
    # CUSTOMER REFUND ENDPOINTS
    # ==========================================

    path(
        "<uuid:payment_id>/refunds/",
        PaymentRefundListView.as_view(),
        name="payment-refunds",
    ),

    path(
        "<uuid:payment_id>/refunds/<uuid:refund_id>/",
        PaymentRefundDetailView.as_view(),
        name="payment-refund-detail",
    ),

    # ==========================================
    # ADMINISTRATOR REFUND ENDPOINTS
    # ==========================================

    path(
        "admin/<uuid:payment_id>/refunds/request/",
        AdminRefundRequestView.as_view(),
        name="admin-refund-request",
    ),

    path(
        "admin/refunds/<uuid:refund_id>/process/",
        AdminRefundProcessView.as_view(),
        name="admin-refund-process",
    ),

    path(
        "admin/refunds/<uuid:refund_id>/refresh/",
        AdminRefundRefreshView.as_view(),
        name="admin-refund-refresh",
    ),

    path(
        "admin/refunds/<uuid:refund_id>/cancel/",
        AdminRefundCancelView.as_view(),
        name="admin-refund-cancel",
    ),

    # ==========================================
    # ADMINISTRATOR WEBHOOK MONITORING
    # ==========================================

    path(
        "admin/webhooks/",
        AdminWebhookEventListView.as_view(),
        name="admin-webhook-list",
    ),

    # ==========================================
    # RAZORPAY WEBHOOK ENDPOINT
    # ==========================================

    path(
        "webhooks/razorpay/",
        RazorpayWebhookView.as_view(),
        name="razorpay-webhook",
    ),

]
