"""
Django administration for BharatOne Payment Management.

Provides secure, read-only access to payment transactions,
payment attempts, refunds and webhook events.
"""

from django.contrib import admin

from .models import (
    PaymentTransaction,
    PaymentAttempt,
    PaymentRefund,
    PaymentWebhookEvent,
)


class SecurePaymentAdmin(admin.ModelAdmin):
    """Restrict financial records to active superusers."""

    list_per_page = 25

    actions = None

    def has_module_permission(self, request):
        return (
            request.user.is_active
            and request.user.is_superuser
        )

    def has_view_permission(self, request, obj=None):
        return (
            request.user.is_active
            and request.user.is_superuser
        )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return tuple(
            field.name
            for field in self.model._meta.fields
        )


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(SecurePaymentAdmin):
    """Administration dashboard for payment transactions."""

    list_display = (
        "payment_reference",
        "order",
        "user",
        "gateway",
        "payment_method",
        "amount",
        "currency",
        "status",
        "signature_verified",
        "is_test_mode",
        "created_at",
    )

    list_filter = (
        "status",
        "gateway",
        "payment_method",
        "currency",
        "signature_verified",
        "is_test_mode",
        "is_active",
        "created_at",
    )

    search_fields = (
        "payment_reference",
        "order__order_number",
        "user__username",
        "user__email",
        "gateway_order_id",
        "gateway_payment_id",
    )

    list_select_related = (
        "order",
        "user",
    )

    ordering = (
        "-created_at",
    )

    date_hierarchy = "created_at"

    fieldsets = (
        (
            "Transaction Information",
            {
                "fields": (
                    "id",
                    "payment_reference",
                    "order",
                    "user",
                    "idempotency_key",
                )
            },
        ),
        (
            "Payment Information",
            {
                "fields": (
                    "gateway",
                    "payment_method",
                    "status",
                    "currency",
                    "amount",
                    "refunded_amount",
                )
            },
        ),
        (
            "Gateway Information",
            {
                "fields": (
                    "gateway_order_id",
                    "gateway_payment_id",
                    "signature_verified",
                    "is_test_mode",
                )
            },
        ),
        (
            "Failure Information",
            {
                "fields": (
                    "failure_code",
                    "failure_reason",
                )
            },
        ),
        (
            "Payment Timeline",
            {
                "fields": (
                    "authorized_at",
                    "captured_at",
                    "failed_at",
                    "refunded_at",
                )
            },
        ),
        (
            "System Information",
            {
                "fields": (
                    "metadata",
                    "is_active",
                    "is_deleted",
                    "deleted_at",
                    "created_at",
                    "updated_at",
                ),
                "classes": ("collapse",),
            },
        ),
    )


@admin.register(PaymentAttempt)
class PaymentAttemptAdmin(SecurePaymentAdmin):
    """Administration dashboard for payment attempts."""

    list_display = (
        "attempt_reference",
        "payment",
        "attempt_number",
        "payment_method",
        "amount",
        "currency",
        "status",
        "created_at",
        "completed_at",
    )

    list_filter = (
        "status",
        "payment_method",
        "currency",
        "created_at",
    )

    search_fields = (
        "attempt_reference",
        "payment__payment_reference",
        "payment__order__order_number",
        "gateway_payment_id",
        "error_code",
    )

    list_select_related = (
        "payment",
    )

    ordering = (
        "-created_at",
    )

    date_hierarchy = "created_at"

    fieldsets = (
        (
            "Attempt Information",
            {
                "fields": (
                    "id",
                    "payment",
                    "attempt_reference",
                    "attempt_number",
                    "status",
                )
            },
        ),
        (
            "Payment Details",
            {
                "fields": (
                    "payment_method",
                    "amount",
                    "currency",
                    "gateway_payment_id",
                )
            },
        ),
        (
            "Error Information",
            {
                "fields": (
                    "error_code",
                    "error_message",
                )
            },
        ),
        (
            "System Information",
            {
                "fields": (
                    "gateway_response",
                    "completed_at",
                    "is_active",
                    "is_deleted",
                    "deleted_at",
                    "created_at",
                    "updated_at",
                ),
                "classes": ("collapse",),
            },
        ),
    )


@admin.register(PaymentRefund)
class PaymentRefundAdmin(SecurePaymentAdmin):
    """Administration dashboard for payment refunds."""

    list_display = (
        "refund_reference",
        "payment",
        "refund_type",
        "amount",
        "currency",
        "status",
        "requested_by",
        "processed_by",
        "created_at",
    )

    list_filter = (
        "refund_type",
        "status",
        "currency",
        "created_at",
    )

    search_fields = (
        "refund_reference",
        "payment__payment_reference",
        "payment__order__order_number",
        "gateway_refund_id",
        "requested_by__username",
        "processed_by__username",
    )

    list_select_related = (
        "payment",
        "requested_by",
        "processed_by",
    )

    ordering = (
        "-created_at",
    )

    date_hierarchy = "created_at"

    fieldsets = (
        (
            "Refund Information",
            {
                "fields": (
                    "id",
                    "refund_reference",
                    "payment",
                    "refund_type",
                    "status",
                    "idempotency_key",
                )
            },
        ),
        (
            "Financial Information",
            {
                "fields": (
                    "amount",
                    "currency",
                    "reason",
                    "gateway_refund_id",
                )
            },
        ),
        (
            "Administrator Information",
            {
                "fields": (
                    "requested_by",
                    "processed_by",
                )
            },
        ),
        (
            "Failure Information",
            {
                "fields": (
                    "failure_code",
                    "failure_reason",
                )
            },
        ),
        (
            "Refund Timeline",
            {
                "fields": (
                    "processed_at",
                    "failed_at",
                    "cancelled_at",
                )
            },
        ),
        (
            "System Information",
            {
                "fields": (
                    "metadata",
                    "is_active",
                    "is_deleted",
                    "deleted_at",
                    "created_at",
                    "updated_at",
                ),
                "classes": ("collapse",),
            },
        ),
    )


@admin.register(PaymentWebhookEvent)
class PaymentWebhookEventAdmin(SecurePaymentAdmin):
    """Administration dashboard for webhook events."""

    list_display = (
        "event_id",
        "event_type",
        "gateway",
        "payment",
        "status",
        "signature_verified",
        "processing_attempts",
        "created_at",
        "processed_at",
    )

    list_filter = (
        "gateway",
        "event_type",
        "status",
        "signature_verified",
        "created_at",
    )

    search_fields = (
        "event_id",
        "event_type",
        "payment__payment_reference",
        "gateway_order_id",
        "gateway_payment_id",
        "gateway_refund_id",
        "payload_hash",
    )

    list_select_related = (
        "payment",
    )

    ordering = (
        "-created_at",
    )

    date_hierarchy = "created_at"

    fieldsets = (
        (
            "Webhook Information",
            {
                "fields": (
                    "id",
                    "gateway",
                    "event_id",
                    "event_type",
                    "payment",
                    "status",
                )
            },
        ),
        (
            "Gateway Identifiers",
            {
                "fields": (
                    "gateway_order_id",
                    "gateway_payment_id",
                    "gateway_refund_id",
                )
            },
        ),
        (
            "Security Information",
            {
                "fields": (
                    "signature_verified",
                    "payload_hash",
                )
            },
        ),
        (
            "Processing Information",
            {
                "fields": (
                    "processing_attempts",
                    "error_message",
                    "last_attempt_at",
                    "processed_at",
                )
            },
        ),
        (
            "System Information",
            {
                "fields": (
                    "payload",
                    "is_active",
                    "is_deleted",
                    "deleted_at",
                    "created_at",
                    "updated_at",
                ),
                "classes": ("collapse",),
            },
        ),
    )
