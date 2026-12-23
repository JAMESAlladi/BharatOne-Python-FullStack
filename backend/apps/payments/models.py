"""
Database models for the BharatOne Payment Management System.
"""

import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from apps.core.models import BaseModel


def generate_payment_reference():
    """Generate a unique internal payment reference."""
    return f"BOPAY-{uuid.uuid4().hex.upper()}"


class PaymentTransaction(BaseModel):
    """Stores payment transactions associated with customer orders."""
 
    class Gateway(models.TextChoices):
        RAZORPAY = "razorpay", "Razorpay"

    class PaymentMethod(models.TextChoices):
        UPI = "upi", "UPI"
        CARD = "card", "Card"
        NET_BANKING = "net_banking", "Net Banking"
        WALLET = "wallet", "Wallet"

    class PaymentStatus(models.TextChoices):
        CREATED = "created", "Created"
        PENDING = "pending", "Pending"
        AUTHORIZED = "authorized", "Authorized"
        CAPTURED = "captured", "Captured"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"
        REFUNDED = "refunded", "Refunded"
        PARTIALLY_REFUNDED = (
            "partially_refunded",
            "Partially Refunded",
        )

    payment_reference = models.CharField(
        max_length=50,
        unique=True,
        default=generate_payment_reference,
        editable=False,
    )

    order = models.ForeignKey(
        "orders.Order",
        on_delete=models.PROTECT,
        related_name="payment_transactions",
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="payment_transactions",
    )

    gateway = models.CharField(
        max_length=30,
        choices=Gateway.choices,
        default=Gateway.RAZORPAY,
    )

    payment_method = models.CharField(
        max_length=30,
        choices=PaymentMethod.choices,
        blank=True,
        default="",
    )

    status = models.CharField(
        max_length=30,
        choices=PaymentStatus.choices,
        default=PaymentStatus.CREATED,
        db_index=True,
    )

    currency = models.CharField(
        max_length=3,
        default="INR",
        choices=[("INR", "Indian Rupee")],
    )

    amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.01"))
        ],
    )

    refunded_amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[
            MinValueValidator(Decimal("0.00"))
        ],
    )

    gateway_order_id = models.CharField(
        max_length=150,
        unique=True,
        null=True,
        blank=True,
    )

    gateway_payment_id = models.CharField(
        max_length=150,
        unique=True,
        null=True,
        blank=True,
    )

    idempotency_key = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
    )

    signature_verified = models.BooleanField(
        default=False,
    )

    is_test_mode = models.BooleanField(
        default=True,
    )

    failure_code = models.CharField(
        max_length=100,
        blank=True,
    )

    failure_reason = models.CharField(
        max_length=500,
        blank=True,
    )

    authorized_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    captured_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    failed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    refunded_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    metadata = models.JSONField(
        default=dict,
        blank=True,
    )

    class Meta:
        db_table = "payment_transactions"

        ordering = ["-created_at"]

        verbose_name = "Payment Transaction"

        verbose_name_plural = "Payment Transactions"

        indexes = [
            models.Index(
                fields=["user", "status"]
            ),
            models.Index(
                fields=["order", "status"]
            ),
            models.Index(
                fields=["status", "created_at"]
            ),
        ]

        constraints = [
            
            models.UniqueConstraint(
                 fields=["order"],
                 name="unique_payment_transaction_per_order",
         ),
            models.UniqueConstraint(
                fields=["user", "idempotency_key"],
                name="unique_user_payment_idempotency",
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="payment_amount_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    refunded_amount__gte=0
                ),
                name="payment_refund_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    refunded_amount__lte=models.F("amount")
                ),
                name="payment_refund_within_amount",
            ),
            models.UniqueConstraint(
                fields=["order"],
                condition=models.Q(
                    status__in=[
                        "captured",
                        "partially_refunded",
                        "refunded",
                    ]
                ),
                name="unique_successful_payment_per_order",
            ),
        ]

    def __str__(self):
        return (
            f"{self.payment_reference} - "
            f"{self.status}"
        )

    @property
    def amount_in_paise(self):
        """Convert INR amount into integer paise."""
        return int(self.amount * Decimal("100"))

    @property
    def is_successful(self):
        """Check whether payment has been captured."""
        return self.status in (
            self.PaymentStatus.CAPTURED,
            self.PaymentStatus.PARTIALLY_REFUNDED,
            self.PaymentStatus.REFUNDED,
        )

    @property
    def is_failed(self):
        return self.status == self.PaymentStatus.FAILED

    @property
    def refundable_amount(self):
        """Return the remaining refundable amount."""
        if self.status not in (
            self.PaymentStatus.CAPTURED,
            self.PaymentStatus.PARTIALLY_REFUNDED,
        ):
            return Decimal("0.00")

        return max(
            Decimal("0.00"),
            self.amount - self.refunded_amount,
        )

    @property
    def is_fully_refunded(self):
        return self.refunded_amount == self.amount

    @property
    def can_refund(self):
        return self.refundable_amount > Decimal("0.00")


class PaymentAttempt(BaseModel):
    """Tracks individual payment attempts and retries."""

    class AttemptStatus(models.TextChoices):
        INITIATED = "initiated", "Initiated"
        PENDING = "pending", "Pending"
        AUTHORIZED = "authorized", "Authorized"
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    payment = models.ForeignKey(
        PaymentTransaction,
        on_delete=models.PROTECT,
        related_name="attempts",
    )

    attempt_number = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )

    attempt_reference = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    status = models.CharField(
        max_length=20,
        choices=AttemptStatus.choices,
        default=AttemptStatus.INITIATED,
        db_index=True,
    )

    payment_method = models.CharField(
        max_length=30,
        choices=PaymentTransaction.PaymentMethod.choices,
        blank=True,
        default="",
    )

    amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.01"))
        ],
    )

    currency = models.CharField(
        max_length=3,
        default="INR",
        choices=[("INR", "Indian Rupee")],
    )

    gateway_payment_id = models.CharField(
        max_length=150,
        unique=True,
        null=True,
        blank=True,
    )

    error_code = models.CharField(
        max_length=100,
        blank=True,
    )

    error_message = models.CharField(
        max_length=500,
        blank=True,
    )

    gateway_response = models.JSONField(
        default=dict,
        blank=True,
        help_text="Sanitized gateway response only.",
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "payment_attempts"

        ordering = ["-attempt_number"]

        verbose_name = "Payment Attempt"

        verbose_name_plural = "Payment Attempts"

        indexes = [
            models.Index(
                fields=["payment", "status"]
            ),
            models.Index(
                fields=["status", "created_at"]
            ),
        ]

        constraints = [
            models.UniqueConstraint(
                fields=["payment", "attempt_number"],
                name="unique_payment_attempt_number",
            ),
            models.CheckConstraint(
                condition=models.Q(attempt_number__gte=1),
                name="payment_attempt_number_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="payment_attempt_amount_positive",
            ),
            models.UniqueConstraint(
                fields=["payment"],
                condition=models.Q(status="success"),
                name="unique_successful_payment_attempt",
            ),
        ]

    def __str__(self):
        return (
            f"{self.payment.payment_reference} - "
            f"Attempt {self.attempt_number}"
        )

    @property
    def is_successful(self):
        """Check whether the attempt succeeded."""
        return self.status == self.AttemptStatus.SUCCESS

    @property
    def is_failed(self):
        """Check whether the attempt failed."""
        return self.status == self.AttemptStatus.FAILED

    @property
    def is_pending(self):
        """Check whether the attempt is incomplete."""
        return self.status in (
            self.AttemptStatus.INITIATED,
            self.AttemptStatus.PENDING,
            self.AttemptStatus.AUTHORIZED,
        )

    @property
    def is_completed(self):
        """Check whether the attempt reached a final state."""
        return self.status in (
            self.AttemptStatus.SUCCESS,
            self.AttemptStatus.FAILED,
            self.AttemptStatus.CANCELLED,
        )

    @property
    def duration_seconds(self):
        """Calculate the completed attempt duration."""
        if not self.completed_at:
            return None

        return max(
            0,
            (
                self.completed_at - self.created_at
            ).total_seconds(),
        )


def generate_refund_reference():
    """Generate a unique internal refund reference."""
    return f"BOREF-{uuid.uuid4().hex.upper()}"


class PaymentRefund(BaseModel):
    """Manages full and partial payment refunds."""

    class RefundType(models.TextChoices):
        FULL = "full", "Full Refund"
        PARTIAL = "partial", "Partial Refund"

    class RefundStatus(models.TextChoices):
        REQUESTED = "requested", "Requested"
        PROCESSING = "processing", "Processing"
        PROCESSED = "processed", "Processed"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    refund_reference = models.CharField(
        max_length=50,
        unique=True,
        default=generate_refund_reference,
        editable=False,
    )

    payment = models.ForeignKey(
        PaymentTransaction,
        on_delete=models.PROTECT,
        related_name="refunds",
    )

    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="requested_payment_refunds",
    )

    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="processed_payment_refunds",
    )

    refund_type = models.CharField(
        max_length=20,
        choices=RefundType.choices,
    )

    status = models.CharField(
        max_length=20,
        choices=RefundStatus.choices,
        default=RefundStatus.REQUESTED,
        db_index=True,
    )

    amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.01"))
        ],
    )

    currency = models.CharField(
        max_length=3,
        default="INR",
        choices=[("INR", "Indian Rupee")],
    )

    reason = models.TextField(
        max_length=1000,
    )

    gateway_refund_id = models.CharField(
        max_length=150,
        unique=True,
        null=True,
        blank=True,
    )

    idempotency_key = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
    )

    failure_code = models.CharField(
        max_length=100,
        blank=True,
    )

    failure_reason = models.CharField(
        max_length=500,
        blank=True,
    )

    processed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    failed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    cancelled_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Sanitized refund metadata only.",
    )

    class Meta:
        db_table = "payment_refunds"

        ordering = ["-created_at"]

        verbose_name = "Payment Refund"

        verbose_name_plural = "Payment Refunds"

        indexes = [
            models.Index(
                fields=["payment", "status"]
            ),
            models.Index(
                fields=["status", "created_at"]
            ),
        ]

        constraints = [
            models.UniqueConstraint(
                fields=["payment", "idempotency_key"],
                name="unique_payment_refund_idempotency",
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="payment_refund_amount_positive",
            ),
        ]

    def __str__(self):
        return (
            f"{self.refund_reference} - "
            f"{self.status}"
        )

    @property
    def amount_in_paise(self):
        """Convert the refund amount into paise."""
        return int(self.amount * Decimal("100"))

    @property
    def is_processed(self):
        """Check whether the refund was processed."""
        return self.status == self.RefundStatus.PROCESSED

    @property
    def is_pending(self):
        """Check whether the refund is incomplete."""
        return self.status in (
            self.RefundStatus.REQUESTED,
            self.RefundStatus.PROCESSING,
        )

    @property
    def is_failed(self):
        return self.status == self.RefundStatus.FAILED

    @property
    def is_full_refund(self):
        return self.refund_type == self.RefundType.FULL

    @property
    def is_partial_refund(self):
        return self.refund_type == self.RefundType.PARTIAL

    @property
    def can_cancel(self):
        return self.status == self.RefundStatus.REQUESTED

    @property
    def processing_duration_seconds(self):
        """Calculate refund processing duration."""
        if not self.processed_at:
            return None

        return max(
            0,
            (
                self.processed_at - self.created_at
            ).total_seconds(),
        )


class PaymentWebhookEvent(BaseModel):
    """Tracks incoming payment gateway webhook events."""

    class EventStatus(models.TextChoices):
        RECEIVED = "received", "Received"
        PROCESSING = "processing", "Processing"
        PROCESSED = "processed", "Processed"
        FAILED = "failed", "Failed"
        IGNORED = "ignored", "Ignored"

    gateway = models.CharField(
        max_length=30,
        choices=PaymentTransaction.Gateway.choices,
        default=PaymentTransaction.Gateway.RAZORPAY,
    )

    event_id = models.CharField(
        max_length=150,
    )

    event_type = models.CharField(
        max_length=100,
        db_index=True,
    )

    payment = models.ForeignKey(
        PaymentTransaction,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="webhook_events",
    )

    status = models.CharField(
        max_length=20,
        choices=EventStatus.choices,
        default=EventStatus.RECEIVED,
        db_index=True,
    )

    gateway_order_id = models.CharField(
        max_length=150,
        blank=True,
        db_index=True,
    )

    gateway_payment_id = models.CharField(
        max_length=150,
        blank=True,
        db_index=True,
    )

    gateway_refund_id = models.CharField(
        max_length=150,
        blank=True,
    )

    signature_verified = models.BooleanField(
        default=False,
    )

    payload_hash = models.CharField(
        max_length=64,
        blank=True,
        help_text="SHA-256 hash of the original request body.",
    )

    payload = models.JSONField(
        default=dict,
        blank=True,
        help_text="Sanitized webhook payload only.",
    )

    processing_attempts = models.PositiveIntegerField(
        default=0,
    )

    error_message = models.CharField(
        max_length=500,
        blank=True,
    )

    processed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    last_attempt_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "payment_webhook_events"

        ordering = ["-created_at"]

        verbose_name = "Payment Webhook Event"

        verbose_name_plural = "Payment Webhook Events"

        indexes = [
            models.Index(
                fields=["gateway", "event_type"]
            ),
            models.Index(
                fields=["status", "created_at"]
            ),
        ]

        constraints = [
            models.UniqueConstraint(
                fields=["gateway", "event_id"],
                name="unique_gateway_webhook_event",
            ),
            models.CheckConstraint(
                condition=~models.Q(event_id=""),
                name="webhook_event_id_not_empty",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(status="processed")
                    | models.Q(signature_verified=True)
                ),
                name="processed_webhook_verified",
            ),
        ]

    def __str__(self):
        return (
            f"{self.gateway} - "
            f"{self.event_type} - "
            f"{self.status}"
        )

    @property
    def is_processed(self):
        """Check whether the event was processed."""
        return self.status == self.EventStatus.PROCESSED

    @property
    def is_failed(self):
        """Check whether event processing failed."""
        return self.status == self.EventStatus.FAILED

    @property
    def is_verified(self):
        """Check whether the signature was verified."""
        return self.signature_verified

    @property
    def can_retry(self):
        """Check whether the event is eligible for retry."""
        return (
            self.signature_verified
            and self.status == self.EventStatus.FAILED
            and self.processing_attempts < 5
        )

    @property
    def processing_duration_seconds(self):
        """Calculate elapsed time until processing completed."""
        if not self.processed_at:
            return None

        return max(
            0,
            (
                self.processed_at - self.created_at
            ).total_seconds(),
        )
