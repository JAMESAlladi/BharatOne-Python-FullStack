"""
Database models for BharatOne Shipping Management.
"""
import uuid

from django.utils import timezone

from decimal import Decimal

from django.core.validators import (
    RegexValidator,
    MinValueValidator,
)

from django.db import models

from apps.core.models import BaseModel


class DeliveryPartner(BaseModel):
    """Represents a shipping and logistics provider."""

    class PartnerType(models.TextChoices):
        INTERNAL = "internal", "Internal Delivery"
        EXTERNAL = "external", "External Courier"

    name = models.CharField(max_length=150)

    code = models.SlugField(
        max_length=50,
        unique=True,
    )

    partner_type = models.CharField(
        max_length=20,
        choices=PartnerType.choices,
        default=PartnerType.EXTERNAL,
    )

    description = models.TextField(blank=True)

    email = models.EmailField(blank=True)

    phone_number = models.CharField(
        max_length=16,
        blank=True,
        validators=[
            RegexValidator(
                regex=r"^\+?[1-9]\d{7,14}$",
                message="Enter a valid phone number.",
            )
        ],
    )

    website = models.URLField(blank=True)

    supports_standard = models.BooleanField(
        default=True,
    )

    supports_express = models.BooleanField(
        default=False,
    )

    supports_same_day = models.BooleanField(
        default=False,
    )

    supports_cod = models.BooleanField(
        default=False,
    )

    is_available = models.BooleanField(
        default=True,
        db_index=True,
    )

    class Meta:
        db_table = "shipping_delivery_partners"

        verbose_name = "Delivery Partner"

        verbose_name_plural = "Delivery Partners"

        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def can_accept_shipments(self):
        return (
            self.is_active
            and not self.is_deleted
            and self.is_available
        )

    @property
    def supported_shipping_types(self):
        shipping_types = []

        if self.supports_standard:
            shipping_types.append("standard")

        if self.supports_express:
            shipping_types.append("express")

        if self.supports_same_day:
            shipping_types.append("same_day")

        return shipping_types
class ShippingZone(BaseModel):
    """Represents a geographical shipping region."""

    name = models.CharField(max_length=150)

    code = models.SlugField(
        max_length=50,
        unique=True,
    )

    description = models.TextField(blank=True)

    country = models.CharField(
        max_length=2,
        default="IN",
        choices=[("IN", "India")],
    )

    state = models.CharField(max_length=100)

    city = models.CharField(
        max_length=100,
        blank=True,
    )

    postal_code_prefix = models.CharField(
        max_length=6,
        unique=True,
        validators=[
            RegexValidator(
                regex=r"^[1-9][0-9]{0,5}$",
                message="Enter a valid Indian PIN code prefix.",
            )
        ],
    )

    standard_shipping_charge = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("49.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    express_shipping_charge = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("99.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    same_day_shipping_charge = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("149.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    free_shipping_threshold = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("999.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    minimum_delivery_days = models.PositiveIntegerField(
        default=2,
    )

    maximum_delivery_days = models.PositiveIntegerField(
        default=5,
    )

    supports_standard = models.BooleanField(default=True)

    supports_express = models.BooleanField(default=False)

    supports_same_day = models.BooleanField(default=False)

    supports_cod = models.BooleanField(default=True)

    class Meta:
        db_table = "shipping_zones"

        verbose_name = "Shipping Zone"

        verbose_name_plural = "Shipping Zones"

        ordering = ["state", "city", "name"]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    maximum_delivery_days__gte=models.F(
                        "minimum_delivery_days"
                    )
                ),
                name="shipping_zone_valid_delivery_days",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    standard_shipping_charge__gte=0,
                    express_shipping_charge__gte=0,
                    same_day_shipping_charge__gte=0,
                    free_shipping_threshold__gte=0,
                ),
                name="shipping_zone_nonnegative_charges",
            ),
        ]

    def __str__(self):
        return f"{self.name} - {self.state}"

    @property
    def is_serviceable(self):
        return self.is_active and not self.is_deleted

    @property
    def estimated_delivery_range(self):
        return (
            f"{self.minimum_delivery_days}-"
            f"{self.maximum_delivery_days} days"
        )

    def matches_postal_code(self, postal_code):
        return str(postal_code).startswith(
            self.postal_code_prefix
        )

def generate_tracking_number():
    """Generate a unique BharatOne tracking number."""

    return f"BOSHIP-{uuid.uuid4().hex.upper()}"


class Shipment(BaseModel):
    """Represents an order shipment."""

    class ShippingType(models.TextChoices):
        STANDARD = "standard", "Standard Delivery"
        EXPRESS = "express", "Express Delivery"
        SAME_DAY = "same_day", "Same-Day Delivery"

    class ShipmentStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        ASSIGNED = "assigned", "Assigned"
        PACKED = "packed", "Packed"
        PICKED_UP = "picked_up", "Picked Up"
        IN_TRANSIT = "in_transit", "In Transit"
        OUT_FOR_DELIVERY = (
            "out_for_delivery",
            "Out for Delivery",
        )
        DELIVERED = "delivered", "Delivered"
        FAILED = "failed", "Delivery Failed"
        CANCELLED = "cancelled", "Cancelled"
        RETURNED = "returned", "Returned"

    tracking_number = models.CharField(
        max_length=50,
        unique=True,
        default=generate_tracking_number,
        editable=False,
    )

    order = models.OneToOneField(
        "orders.Order",
        on_delete=models.PROTECT,
        related_name="shipment",
    )

    delivery_partner = models.ForeignKey(
        DeliveryPartner,
        on_delete=models.PROTECT,
        related_name="shipments",
        null=True,
        blank=True,
    )

    shipping_zone = models.ForeignKey(
        ShippingZone,
        on_delete=models.PROTECT,
        related_name="shipments",
    )

    shipping_type = models.CharField(
        max_length=20,
        choices=ShippingType.choices,
        default=ShippingType.STANDARD,
    )

    status = models.CharField(
        max_length=25,
        choices=ShipmentStatus.choices,
        default=ShipmentStatus.PENDING,
        db_index=True,
    )

    shipping_charge = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[
            MinValueValidator(Decimal("0.00"))
        ],
    )

    currency = models.CharField(
        max_length=3,
        default="INR",
        choices=[("INR", "Indian Rupee")],
    )

    shipping_address_snapshot = models.JSONField(
        default=dict,
    )

    external_tracking_number = models.CharField(
        max_length=150,
        blank=True,
    )

    estimated_delivery_date = models.DateField(
        null=True,
        blank=True,
    )

    assigned_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    packed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    picked_up_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    shipped_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    out_for_delivery_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    delivered_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    cancelled_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    returned_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    delivery_attempts = models.PositiveIntegerField(
        default=0,
    )

    failure_reason = models.TextField(
        max_length=1000,
        blank=True,
    )

    delivery_instructions = models.TextField(
        max_length=1000,
        blank=True,
    )

    metadata = models.JSONField(
        default=dict,
        blank=True,
    )

    class Meta:
        db_table = "shipping_shipments"

        verbose_name = "Shipment"

        verbose_name_plural = "Shipments"

        ordering = ["-created_at"]

        indexes = [
            models.Index(
                fields=["status", "created_at"]
            ),
            models.Index(
                fields=["delivery_partner", "status"]
            ),
            models.Index(
                fields=["estimated_delivery_date"]
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    shipping_charge__gte=0
                ),
                name="shipment_nonnegative_charge",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(status="delivered")
                    | models.Q(
                        delivered_at__isnull=False
                    )
                ),
                name="shipment_delivered_timestamp",
            ),
        ]

    def __str__(self):
        return self.tracking_number

    @property
    def is_delivered(self):
        return (
            self.status
            == self.ShipmentStatus.DELIVERED
        )

    @property
    def is_cancelled(self):
        return (
            self.status
            == self.ShipmentStatus.CANCELLED
        )

    @property
    def is_in_transit(self):
        return self.status in (
            self.ShipmentStatus.PICKED_UP,
            self.ShipmentStatus.IN_TRANSIT,
            self.ShipmentStatus.OUT_FOR_DELIVERY,
        )

    @property
    def can_cancel(self):
        return self.status in (
            self.ShipmentStatus.PENDING,
            self.ShipmentStatus.ASSIGNED,
            self.ShipmentStatus.PACKED,
        )

    @property
    def is_delayed(self):
        if not self.estimated_delivery_date:
            return False

        if self.status in (
            self.ShipmentStatus.DELIVERED,
            self.ShipmentStatus.CANCELLED,
            self.ShipmentStatus.RETURNED,
        ):
            return False

        return (
            timezone.localdate()
            > self.estimated_delivery_date
        )

    @property
    def delivery_duration_hours(self):
        if not self.picked_up_at or not self.delivered_at:
            return None

        duration = (
            self.delivered_at - self.picked_up_at
        )

        return round(
            duration.total_seconds() / 3600,
            2,
        )

class ShipmentTrackingEvent(BaseModel):
    """Maintains the tracking history of a shipment."""

    class EventType(models.TextChoices):
        CREATED = "created", "Shipment Created"
        ASSIGNED = "assigned", "Partner Assigned"
        PACKED = "packed", "Package Packed"
        PICKED_UP = "picked_up", "Package Picked Up"
        IN_TRANSIT = "in_transit", "In Transit"
        ARRIVED_AT_HUB = "arrived_at_hub", "Arrived at Hub"
        DEPARTED_HUB = "departed_hub", "Departed Hub"
        OUT_FOR_DELIVERY = (
            "out_for_delivery",
            "Out for Delivery",
        )
        DELIVERED = "delivered", "Delivered"
        DELIVERY_FAILED = (
            "delivery_failed",
            "Delivery Failed",
        )
        DELAYED = "delayed", "Shipment Delayed"
        CANCELLED = "cancelled", "Cancelled"
        RETURNED = "returned", "Returned"

    class EventSource(models.TextChoices):
        SYSTEM = "system", "BharatOne System"
        ADMIN = "admin", "Administrator"
        PARTNER = "partner", "Delivery Partner"

    shipment = models.ForeignKey(
        Shipment,
        on_delete=models.PROTECT,
        related_name="tracking_events",
    )

    event_type = models.CharField(
        max_length=30,
        choices=EventType.choices,
        db_index=True,
    )

    previous_status = models.CharField(
        max_length=25,
        choices=Shipment.ShipmentStatus.choices,
        blank=True,
        default="",
    )

    current_status = models.CharField(
        max_length=25,
        choices=Shipment.ShipmentStatus.choices,
    )

    event_source = models.CharField(
        max_length=20,
        choices=EventSource.choices,
        default=EventSource.SYSTEM,
    )

    title = models.CharField(
        max_length=200,
    )

    description = models.TextField(
        max_length=1000,
        blank=True,
    )

    location = models.CharField(
        max_length=255,
        blank=True,
    )

    city = models.CharField(
        max_length=100,
        blank=True,
    )

    state = models.CharField(
        max_length=100,
        blank=True,
    )

    postal_code = models.CharField(
        max_length=6,
        blank=True,
        validators=[
            RegexValidator(
                regex=r"^[1-9][0-9]{5}$",
                message="Enter a valid Indian PIN code.",
            )
        ],
    )

    event_timestamp = models.DateTimeField(
        default=timezone.now,
        db_index=True,
    )

    recorded_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shipment_tracking_events",
    )

    is_customer_visible = models.BooleanField(
        default=True,
        db_index=True,
    )

    external_event_id = models.CharField(
        max_length=150,
        blank=True,
        default="",
    )

    metadata = models.JSONField(
        default=dict,
        blank=True,
    )

    class Meta:
        db_table = "shipping_tracking_events"

        verbose_name = "Shipment Tracking Event"

        verbose_name_plural = "Shipment Tracking Events"

        ordering = [
            "-event_timestamp",
            "-created_at",
            "-id",
        ]

        indexes = [
            models.Index(
                fields=["shipment", "event_timestamp"]
            ),
            models.Index(
                fields=["shipment", "event_type"]
            ),
        ]

        constraints = [
            models.UniqueConstraint(
                fields=["shipment", "external_event_id"],
                condition=~models.Q(external_event_id=""),
                name="unique_shipment_external_event",
            ),
        ]

    def __str__(self):
        return (
            f"{self.shipment.tracking_number} - "
            f"{self.get_event_type_display()}"
        )

    @property
    def is_status_changed(self):
        return (
            self.previous_status != self.current_status
        )

    @property
    def formatted_location(self):
        parts = [
            self.location,
            self.city,
            self.state,
            self.postal_code,
        ]

        return ", ".join(
            part for part in parts if part
        )

    @property
    def is_delivery_event(self):
        return self.event_type in (
            self.EventType.OUT_FOR_DELIVERY,
            self.EventType.DELIVERED,
            self.EventType.DELIVERY_FAILED,
        )

class DeliveryAssignment(BaseModel):
    """Manages delivery partner and agent assignments."""

    class AssignmentStatus(models.TextChoices):
        ASSIGNED = "assigned", "Assigned"
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    assignment_reference = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    shipment = models.ForeignKey(
        Shipment,
        on_delete=models.PROTECT,
        related_name="delivery_assignments",
    )

    delivery_partner = models.ForeignKey(
        DeliveryPartner,
        on_delete=models.PROTECT,
        related_name="delivery_assignments",
    )

    assigned_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_delivery_assignments",
    )

    agent_name = models.CharField(
        max_length=150,
        blank=True,
    )

    agent_phone = models.CharField(
        max_length=16,
        blank=True,
        validators=[
            RegexValidator(
                regex=r"^\+?[1-9]\d{7,14}$",
                message="Enter a valid phone number.",
            )
        ],
    )

    vehicle_number = models.CharField(
        max_length=30,
        blank=True,
    )

    external_assignment_id = models.CharField(
        max_length=150,
        blank=True,
    )

    status = models.CharField(
        max_length=20,
        choices=AssignmentStatus.choices,
        default=AssignmentStatus.ASSIGNED,
        db_index=True,
    )

    assigned_at = models.DateTimeField(
        default=timezone.now,
    )

    accepted_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    started_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    cancelled_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    rejection_reason = models.TextField(
        max_length=1000,
        blank=True,
    )

    cancellation_reason = models.TextField(
        max_length=1000,
        blank=True,
    )

    notes = models.TextField(
        max_length=1000,
        blank=True,
    )

    metadata = models.JSONField(
        default=dict,
        blank=True,
    )

    class Meta:
        db_table = "shipping_delivery_assignments"

        verbose_name = "Delivery Assignment"

        verbose_name_plural = "Delivery Assignments"

        ordering = ["-assigned_at"]

        indexes = [
            models.Index(
                fields=["shipment", "status"]
            ),
            models.Index(
                fields=["delivery_partner", "status"]
            ),
        ]

        constraints = [
            models.UniqueConstraint(
                fields=["shipment"],
                condition=models.Q(
                    status__in=[
                        "assigned",
                        "accepted",
                        "in_progress",
                    ]
                ),
                name="unique_active_shipment_assignment",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(status="completed")
                    | models.Q(
                        completed_at__isnull=False
                    )
                ),
                name="assignment_completed_timestamp",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(status="cancelled")
                    | models.Q(
                        cancelled_at__isnull=False
                    )
                ),
                name="assignment_cancelled_timestamp",
            ),
        ]

    def __str__(self):
        return (
            f"{self.shipment.tracking_number} - "
            f"{self.delivery_partner.name}"
        )

    @property
    def is_ongoing(self):
        return (
            self.is_active
            and not self.is_deleted
            and self.status in (
                self.AssignmentStatus.ASSIGNED,
                self.AssignmentStatus.ACCEPTED,
                self.AssignmentStatus.IN_PROGRESS,
            )
        )

    @property
    def is_completed(self):
        return (
            self.status
            == self.AssignmentStatus.COMPLETED
        )

    @property
    def can_cancel(self):
        return self.status in (
            self.AssignmentStatus.ASSIGNED,
            self.AssignmentStatus.ACCEPTED,
        )

    @property
    def assignment_duration_hours(self):
        if not self.completed_at:
            return None

        duration = (
            self.completed_at - self.assigned_at
        )

        return round(
            duration.total_seconds() / 3600,
            2,
        )
