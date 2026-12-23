
import uuid

from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class IntegrationEvent(BaseModel):
    """
    Records business events across BharatOne modules.
    """

    class EventType(models.TextChoices):
        ORDER_CREATED = "order_created", "Order Created"
        ORDER_CONFIRMED = "order_confirmed", "Order Confirmed"
        ORDER_CANCELLED = "order_cancelled", "Order Cancelled"

        PAYMENT_CAPTURED = "payment_captured", "Payment Captured"
        PAYMENT_FAILED = "payment_failed", "Payment Failed"

        REFUND_PROCESSED = "refund_processed", "Refund Processed"

        INVENTORY_RESERVED = (
            "inventory_reserved", "Inventory Reserved"
        )
        INVENTORY_CONFIRMED = (
            "inventory_confirmed", "Inventory Confirmed"
        )
        INVENTORY_RELEASED = (
            "inventory_released", "Inventory Released"
        )

        SHIPMENT_CREATED = (
            "shipment_created", "Shipment Created"
        )
        SHIPMENT_DELIVERED = (
            "shipment_delivered", "Shipment Delivered"
        )
        SHIPMENT_CANCELLED = (
            "shipment_cancelled", "Shipment Cancelled"
        )

        COD_PAYMENT_COLLECTED = (
            "cod_payment_collected", "COD Payment Collected"
        )

    class EventStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    event_reference = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    event_type = models.CharField(
        max_length=50,
        choices=EventType.choices,
        db_index=True,
    )

    source_module = models.CharField(max_length=50)

    target_module = models.CharField(max_length=50)

    order = models.ForeignKey(
        "orders.Order",
        on_delete=models.PROTECT,
        related_name="integration_events",
    )

    idempotency_key = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    status = models.CharField(
        max_length=20,
        choices=EventStatus.choices,
        default=EventStatus.PENDING,
        db_index=True,
    )

    payload = models.JSONField(
        default=dict,
        blank=True,
    )

    result = models.JSONField(
        default=dict,
        blank=True,
    )

    retry_count = models.PositiveIntegerField(default=0)

    max_retries = models.PositiveIntegerField(default=3)

    error_message = models.TextField(blank=True)

    started_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    failed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    next_retry_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    requires_manual_review = models.BooleanField(
        default=False,
        db_index=True,
    )

    class Meta:
        db_table = "integration_events"
        ordering = ["-created_at"]

        indexes = [
            models.Index(
                fields=["event_type", "status"]
            ),
            models.Index(
                fields=["order", "created_at"]
            ),
            models.Index(
                fields=["status", "next_retry_at"]
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    retry_count__lte=models.F("max_retries")
                ),
                name="integration_retry_limit",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(status="completed")
                    | models.Q(completed_at__isnull=False)
                ),
                name="integration_completed_timestamp",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(status="failed")
                    | models.Q(failed_at__isnull=False)
                ),
                name="integration_failed_timestamp",
            ),
        ]

    def __str__(self):
        return f"{self.event_type} - {self.status}"

    @property
    def is_completed(self):
        return self.status == self.EventStatus.COMPLETED

    @property
    def can_retry(self):
        """
        Indicates retry eligibility only.

        Does not authorize retrying an external
        payment or refund request.
        """
        return (
            self.is_active
            and not self.is_deleted
            and self.status == self.EventStatus.FAILED
            and self.retry_count < self.max_retries
            and not self.requires_manual_review
            and (
                self.next_retry_at is None
                or self.next_retry_at <= timezone.now()
            )
        )

    @property
    def processing_duration_seconds(self):
        if not self.started_at:
            return None

        finished_at = self.completed_at or self.failed_at

        if not finished_at:
            return None

        return (
            finished_at - self.started_at
        ).total_seconds()


class TransactionAuditLog(BaseModel):
    """
    Records business operation outcomes for auditing.
    """

    class Action(models.TextChoices):
        CREATE = "create", "Create"
        UPDATE = "update", "Update"
        CONFIRM = "confirm", "Confirm"
        CANCEL = "cancel", "Cancel"
        CAPTURE = "capture", "Capture"
        REFUND = "refund", "Refund"
        RESERVE = "reserve", "Reserve"
        RELEASE = "release", "Release"
        ASSIGN = "assign", "Assign"
        DELIVER = "deliver", "Deliver"
        RECONCILE = "reconcile", "Reconcile"
        RETRY = "retry", "Retry"

    class Outcome(models.TextChoices):
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"
        PENDING = "pending", "Pending"
        SKIPPED = "skipped", "Skipped"

    audit_reference = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    integration_event = models.ForeignKey(
        IntegrationEvent,
        on_delete=models.PROTECT,
        related_name="audit_logs",
        null=True,
        blank=True,
    )

    order = models.ForeignKey(
        "orders.Order",
        on_delete=models.PROTECT,
        related_name="transaction_audit_logs",
    )

    actor = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        related_name="integration_audit_logs",
        null=True,
        blank=True,
    )

    module = models.CharField(
        max_length=50,
        db_index=True,
    )

    action = models.CharField(
        max_length=30,
        choices=Action.choices,
        db_index=True,
    )

    outcome = models.CharField(
        max_length=20,
        choices=Outcome.choices,
        default=Outcome.PENDING,
        db_index=True,
    )

    entity_type = models.CharField(max_length=100)

    entity_id = models.CharField(max_length=100)

    previous_state = models.JSONField(
        default=dict,
        blank=True,
    )

    new_state = models.JSONField(
        default=dict,
        blank=True,
    )

    description = models.TextField(blank=True)

    error_message = models.TextField(blank=True)

    metadata = models.JSONField(
        default=dict,
        blank=True,
    )

    event_timestamp = models.DateTimeField(
        default=timezone.now,
        db_index=True,
    )

    class Meta:
        db_table = "integration_transaction_audit_logs"

        ordering = ["-event_timestamp", "-created_at"]

        indexes = [
            models.Index(
                fields=["module", "action"]
            ),
            models.Index(
                fields=["order", "event_timestamp"]
            ),
            models.Index(
                fields=["outcome", "event_timestamp"]
            ),
        ]

    def __str__(self):
        return (
            f"{self.module} - "
            f"{self.action} - "
            f"{self.outcome}"
        )

    @property
    def is_successful(self):
        return self.outcome == self.Outcome.SUCCESS

    @property
    def is_failed(self):
        return self.outcome == self.Outcome.FAILED
