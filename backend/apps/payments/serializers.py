"""
REST API serializers for BharatOne Payment Management.

Provides payment initialization, transaction details,
signature verification and refund request validation.
"""

import uuid
from decimal import Decimal

from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field

from .models import (
    PaymentTransaction,
    PaymentAttempt,
    PaymentRefund,
    PaymentWebhookEvent,
)


class PaymentAttemptSerializer(serializers.ModelSerializer):
    """Read-only payment attempt information."""

    is_successful = serializers.BooleanField(read_only=True)
    is_failed = serializers.BooleanField(read_only=True)
    is_pending = serializers.BooleanField(read_only=True)

    class Meta:
        model = PaymentAttempt

        fields = (
            "id",
            "attempt_reference",
            "attempt_number",
            "payment_method",
            "amount",
            "currency",
            "status",
            "is_successful",
            "is_failed",
            "is_pending",
            "created_at",
            "completed_at",
        )

        read_only_fields = fields


class PaymentRefundSerializer(serializers.ModelSerializer):
    """Read-only customer refund information."""

    is_processed = serializers.BooleanField(read_only=True)
    is_pending = serializers.BooleanField(read_only=True)

    class Meta:
        model = PaymentRefund

        fields = (
            "id",
            "refund_reference",
            "refund_type",
            "status",
            "amount",
            "currency",
            "reason",
            "is_processed",
            "is_pending",
            "created_at",
            "processed_at",
            "failed_at",
            "cancelled_at",
        )

        read_only_fields = fields


class PaymentListSerializer(serializers.ModelSerializer):
    """Payment transaction list representation."""

    order_id = serializers.UUIDField(read_only=True)

    order_number = serializers.CharField(
        source="order.order_number",
        read_only=True,
    )

    is_successful = serializers.BooleanField(
        read_only=True,
    )

    class Meta:
        model = PaymentTransaction

        fields = (
            "id",
            "payment_reference",
            "order_id",
            "order_number",
            "gateway",
            "payment_method",
            "status",
            "amount",
            "currency",
            "refunded_amount",
            "is_successful",
            "is_test_mode",
            "created_at",
        )

        read_only_fields = fields


class PaymentDetailSerializer(PaymentListSerializer):
    """Detailed payment transaction representation."""

    refundable_amount = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True,
    )

    can_refund = serializers.BooleanField(
        read_only=True,
    )

    attempts = serializers.SerializerMethodField()

    refunds = serializers.SerializerMethodField()

    class Meta(PaymentListSerializer.Meta):

        fields = PaymentListSerializer.Meta.fields + (
            "gateway_order_id",
            "gateway_payment_id",
            "signature_verified",
            "refundable_amount",
            "can_refund",
            "authorized_at",
            "captured_at",
            "failed_at",
            "refunded_at",
            "attempts",
            "refunds",
            "updated_at",
        )

        read_only_fields = fields

    @extend_schema_field(PaymentAttemptSerializer(many=True))
    def get_attempts(self, obj):

        attempts = obj.attempts.filter(
            is_active=True,
            is_deleted=False,
        ).order_by("-attempt_number")

        return PaymentAttemptSerializer(
            attempts,
            many=True,
        ).data

    @extend_schema_field(PaymentRefundSerializer(many=True))
    def get_refunds(self, obj):

        refunds = obj.refunds.filter(
            is_active=True,
            is_deleted=False,
        ).order_by("-created_at")

        return PaymentRefundSerializer(
            refunds,
            many=True,
        ).data


class PaymentCreateSerializer(serializers.Serializer):
    """Validate a new payment initialization request."""

    order_id = serializers.UUIDField()

    idempotency_key = serializers.UUIDField()

    def validate_idempotency_key(self, value):

        if value == uuid.UUID(int=0):
            raise serializers.ValidationError(
                "A valid idempotency key is required."
            )

        return value


class PaymentVerificationSerializer(serializers.Serializer):
    """Validate Razorpay checkout verification data."""

    gateway_payment_id = serializers.RegexField(
        regex=r"\Apay_[A-Za-z0-9]+\Z",
        max_length=150,
    )

    signature = serializers.RegexField(
        regex=r"\A[a-fA-F0-9]{64}\Z",
        min_length=64,
        max_length=64,
        write_only=True,
        trim_whitespace=False,
    )


class PaymentVerificationResultSerializer(
    serializers.Serializer
):
    """Represent the payment verification result."""

    payment_id = serializers.UUIDField(read_only=True)

    payment_reference = serializers.CharField(
        read_only=True,
    )

    gateway_payment_id = serializers.CharField(
        read_only=True,
    )

    gateway_order_id = serializers.CharField(
        read_only=True,
    )

    signature_verified = serializers.BooleanField(
        read_only=True,
    )

    gateway_capture_verified = serializers.BooleanField(
        read_only=True,
    )

    amount = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True,
    )

    currency = serializers.CharField(read_only=True)

    status = serializers.CharField(read_only=True)

    requires_reconciliation = serializers.BooleanField(
        read_only=True,
    )

    is_test_mode = serializers.BooleanField(
        read_only=True,
    )


class PaymentCheckoutSerializer(serializers.Serializer):
    """Public Razorpay checkout configuration."""

    key = serializers.CharField(read_only=True)

    order_id = serializers.CharField(read_only=True)

    amount = serializers.IntegerField(read_only=True)

    currency = serializers.CharField(read_only=True)

    name = serializers.CharField(read_only=True)

    description = serializers.CharField(read_only=True)

    payment_reference = serializers.CharField(
        read_only=True,
    )

    test_mode = serializers.BooleanField(read_only=True)


class PaymentSummarySerializer(serializers.Serializer):
    """Customer payment summary."""

    payment_id = serializers.UUIDField(read_only=True)

    payment_reference = serializers.CharField(
        read_only=True,
    )

    order_id = serializers.UUIDField(read_only=True)

    order_number = serializers.CharField(read_only=True)

    gateway = serializers.CharField(read_only=True)

    payment_method = serializers.CharField(read_only=True)

    status = serializers.CharField(read_only=True)

    currency = serializers.CharField(read_only=True)

    amount = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True,
    )

    refunded_amount = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True,
    )

    refundable_amount = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True,
    )

    signature_verified = serializers.BooleanField(
        read_only=True,
    )

    is_test_mode = serializers.BooleanField(
        read_only=True,
    )

    total_attempts = serializers.IntegerField(
        read_only=True,
    )

    is_successful = serializers.BooleanField(
        read_only=True,
    )

    can_refund = serializers.BooleanField(read_only=True)

    created_at = serializers.DateTimeField(read_only=True)

    updated_at = serializers.DateTimeField(read_only=True)


class RefundRequestSerializer(serializers.Serializer):
    """Validate an administrator refund request."""

    amount = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )

    reason = serializers.CharField(
        min_length=1,
        max_length=1000,
        trim_whitespace=True,
    )

    idempotency_key = serializers.UUIDField()

    def validate_idempotency_key(self, value):

        if value == uuid.UUID(int=0):
            raise serializers.ValidationError(
                "A valid idempotency key is required."
            )

        return value


class AdminRefundSerializer(PaymentRefundSerializer):
    """Administrator refund representation."""

    payment_id = serializers.UUIDField(read_only=True)

    requested_by = serializers.PrimaryKeyRelatedField(
        read_only=True,
    )

    processed_by = serializers.PrimaryKeyRelatedField(
        read_only=True,
    )

    class Meta(PaymentRefundSerializer.Meta):

        fields = PaymentRefundSerializer.Meta.fields + (
            "payment_id",
            "gateway_refund_id",
            "requested_by",
            "processed_by",
            "failure_code",
            "failure_reason",
            "updated_at",
        )

        read_only_fields = fields


class PaymentWebhookEventSerializer(
    serializers.ModelSerializer
):
    """Administrator webhook monitoring representation."""

    payment_id = serializers.UUIDField(
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = PaymentWebhookEvent

        fields = (
            "id",
            "gateway",
            "event_id",
            "event_type",
            "payment_id",
            "status",
            "gateway_order_id",
            "gateway_payment_id",
            "gateway_refund_id",
            "signature_verified",
            "processing_attempts",
            "error_message",
            "created_at",
            "processed_at",
            "last_attempt_at",
        )

        read_only_fields = fields


class WebhookResponseSerializer(serializers.Serializer):
    """Minimal webhook acknowledgement."""

    received = serializers.BooleanField(read_only=True)

    event_id = serializers.CharField(read_only=True)

    status = serializers.CharField(read_only=True)
