"""
Database models for BharatOne Order Management
and Checkout System.
"""

from datetime import timedelta

import uuid

from django.core.validators import MinValueValidator
from django.utils import timezone

from decimal import Decimal

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models

from apps.core.models import BaseModel


class ShippingAddress(BaseModel):
    """
    Stores customer delivery addresses.
    """

    class AddressType(models.TextChoices):
        HOME = "home", "Home"
        WORK = "work", "Work"
        OTHER = "other", "Other"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="shipping_addresses",
    )

    full_name = models.CharField(max_length=150)

    phone_number = models.CharField(
        max_length=16,
        validators=[
            RegexValidator(
                regex=r"^\+?[1-9]\d{7,14}$",
                message="Enter a valid phone number.",
            )
        ],
    )

    address_type = models.CharField(
        max_length=10,
        choices=AddressType.choices,
        default=AddressType.HOME,
    )

    address_line_1 = models.CharField(max_length=255)

    address_line_2 = models.CharField(
        max_length=255,
        blank=True,
    )

    landmark = models.CharField(
        max_length=150,
        blank=True,
    )

    city = models.CharField(max_length=100)

    state = models.CharField(max_length=100)

    postal_code = models.CharField(
        max_length=6,
        validators=[
            RegexValidator(
                regex=r"^[1-9][0-9]{5}$",
                message="Enter a valid Indian PIN code.",
            )
        ],
    )

    country = models.CharField(
        max_length=2,
        default="IN",
        choices=[("IN", "India")],
    )

    is_default = models.BooleanField(default=False)

    class Meta:
        db_table = "shipping_addresses"

        verbose_name = "Shipping Address"

        verbose_name_plural = "Shipping Addresses"

        ordering = ["-is_default", "-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=models.Q(
                    is_default=True,
                    is_active=True,
                    is_deleted=False,
                ),
                name="unique_active_default_shipping_address",
            )
        ]

    def __str__(self):
        return f"{self.full_name} - {self.city}"

    @property
    def formatted_address(self):
        """
        Returns the complete formatted delivery address.
        """

        address_parts = [
            self.address_line_1,
            self.address_line_2,
            self.landmark,
            self.city,
            self.state,
            self.postal_code,
            self.get_country_display(),
        ]

        return ", ".join(
            part for part in address_parts if part
        )


def generate_order_number():
    """
    Generate a unique customer-facing order number.
    """

    date = timezone.now().strftime("%Y%m%d")
    unique_code = uuid.uuid4().hex[:16].upper()

    return f"BO-{date}-{unique_code}"


class Order(BaseModel):
    """
    Represents a customer purchase in BharatOne.
    """

    class OrderStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        PROCESSING = "processing", "Processing"
        PACKED = "packed", "Packed"
        SHIPPED = "shipped", "Shipped"
        OUT_FOR_DELIVERY = (
            "out_for_delivery",
            "Out for Delivery",
        )
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"
        RETURNED = "returned", "Returned"

    class PaymentStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"
        REFUNDED = "refunded", "Refunded"
        PARTIALLY_REFUNDED = (
            "partially_refunded",
            "Partially Refunded",
        )

    class PaymentMethod(models.TextChoices):
        COD = "cod", "Cash on Delivery"
        UPI = "upi", "UPI"
        CARD = "card", "Credit or Debit Card"
        NET_BANKING = "net_banking", "Net Banking"
        WALLET = "wallet", "BharatOne Wallet"

    order_number = models.CharField(
        max_length=40,
        unique=True,
        default=generate_order_number,
        editable=False,
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="orders",
    )

    shipping_address = models.ForeignKey(
        ShippingAddress,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )

    shipping_address_snapshot = models.JSONField(
        default=dict,
    )

    idempotency_key = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
    )

    status = models.CharField(
        max_length=20,
        choices=OrderStatus.choices,
        default=OrderStatus.PENDING,
        db_index=True,
    )

    payment_status = models.CharField(
        max_length=25,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
        db_index=True,
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.COD,
    )

    currency = models.CharField(
        max_length=3,
        default="INR",
        choices=[("INR", "Indian Rupee")],
    )

    subtotal = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    discount_amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    tax_amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    shipping_charge = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    total_amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    customer_notes = models.TextField(
        max_length=1000,
        blank=True,
    )

    cancellation_reason = models.TextField(
        max_length=1000,
        blank=True,
    )

    confirmed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    shipped_at = models.DateTimeField(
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

    class Meta:
        db_table = "orders"

        verbose_name = "Order"

        verbose_name_plural = "Orders"

        ordering = ["-created_at"]

        indexes = [
            models.Index(
                fields=["user", "status"],
                name="order_user_status_idx",
            ),
            models.Index(
                fields=["status", "created_at"],
                name="order_status_date_idx",
            ),
        ]

        constraints = [
            models.UniqueConstraint(
                fields=["user", "idempotency_key"],
                name="unique_user_checkout_key",
            ),
            models.CheckConstraint(
                condition=models.Q(subtotal__gte=0),
                name="order_subtotal_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(discount_amount__gte=0),
                name="order_discount_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(tax_amount__gte=0),
                name="order_tax_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(shipping_charge__gte=0),
                name="order_shipping_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(total_amount__gte=0),
                name="order_total_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    discount_amount__lte=models.F("subtotal")
                ),
                name="order_discount_within_subtotal",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    total_amount=(
                        models.F("subtotal")
                        - models.F("discount_amount")
                        + models.F("tax_amount")
                        + models.F("shipping_charge")
                    )
                ),
                name="order_total_matches_calculation",
            ),
        ]

    def __str__(self):
        return self.order_number

    @property
    def is_paid(self):
        return self.payment_status == self.PaymentStatus.PAID

    @property
    def is_cancelled(self):
        return self.status == self.OrderStatus.CANCELLED

    @property
    def is_delivered(self):
        return self.status == self.OrderStatus.DELIVERED

    @property
    def can_cancel(self):
        return self.status in (
            self.OrderStatus.PENDING,
            self.OrderStatus.CONFIRMED,
            self.OrderStatus.PROCESSING,
        )

    def calculate_total(self):
        """
        Calculate the final order amount.
        """

        return (
            self.subtotal
            - self.discount_amount
            + self.tax_amount
            + self.shipping_charge
        )


class OrderItem(BaseModel):
    """
    Represents an individual product purchased
    as part of a customer order.
    """

    order = models.ForeignKey(
        Order,
        on_delete=models.PROTECT,
        related_name="items",
    )

    product = models.ForeignKey(
        "products.Product",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )

    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="sold_order_items",
    )

    product_name = models.CharField(max_length=255)

    product_slug = models.CharField(max_length=255)

    product_sku = models.CharField(max_length=100)

    product_snapshot = models.JSONField(
        default=dict,
        blank=True,
    )

    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )

    original_unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.01"))
        ],
    )

    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.01"))
        ],
    )

    subtotal = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    discount_amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    total_amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    class Meta:
        db_table = "order_items"

        verbose_name = "Order Item"

        verbose_name_plural = "Order Items"

        ordering = ["created_at"]

        indexes = [
            models.Index(
                fields=["order", "seller"],
                name="order_item_seller_idx",
            ),
        ]

        constraints = [
            models.UniqueConstraint(
                fields=["order", "product_sku"],
                name="unique_order_product_sku",
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1),
                name="order_item_quantity_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    quantity__lte=100
                ),
                name="order_item_quantity_limit",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    original_unit_price__gt=0
                ),
                name="order_item_original_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(unit_price__gt=0),
                name="order_item_price_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    unit_price__lte=models.F(
                        "original_unit_price"
                    )
                ),
                name="order_item_valid_sale_price",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    subtotal=(
                        models.F("original_unit_price")
                        * models.F("quantity")
                    )
                ),
                name="order_item_valid_subtotal",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    total_amount=(
                        models.F("unit_price")
                        * models.F("quantity")
                    )
                ),
                name="order_item_valid_total",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    discount_amount=(
                        models.F("subtotal")
                        - models.F("total_amount")
                    )
                ),
                name="order_item_valid_discount",
            ),
        ]

    def __str__(self):
        return (
            f"{self.product_name} "
            f"x {self.quantity}"
        )

    @property
    def discount_percentage(self):
        """
        Calculate the purchase discount percentage.
        """

        if self.original_unit_price <= 0:
            return Decimal("0.00")

        percentage = (
            (
                self.original_unit_price
                - self.unit_price
            )
            / self.original_unit_price
        ) * Decimal("100")

        return percentage.quantize(
            Decimal("0.01")
        )

    def calculate_amounts(self):
        """
        Calculate purchase amounts using stored prices.
        """

        self.subtotal = (
            self.original_unit_price * self.quantity
        )

        self.total_amount = (
            self.unit_price * self.quantity
        )

        self.discount_amount = (
            self.subtotal - self.total_amount
        )

        return self.total_amount

    def save(self, *args, **kwargs):
        """
        Calculate pricing before saving the order item.
        """

        self.calculate_amounts()

        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(
                kwargs["update_fields"]
            ) | {
                "subtotal",
                "total_amount",
                "discount_amount",
            }

        super().save(*args, **kwargs)


class OrderStatusHistory(BaseModel):
    """
    Records order status changes for tracking
    and auditing purposes.
    """

    order = models.ForeignKey(
        Order,
        on_delete=models.PROTECT,
        related_name="status_history",
    )

    previous_status = models.CharField(
        max_length=20,
        choices=Order.OrderStatus.choices,
        blank=True,
        default="",
    )

    new_status = models.CharField(
        max_length=20,
        choices=Order.OrderStatus.choices,
    )

    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_status_changes",
    )

    notes = models.TextField(
        max_length=1000,
        blank=True,
    )

    is_customer_visible = models.BooleanField(
        default=True,
    )

    metadata = models.JSONField(
        default=dict,
        blank=True,
    )

    class Meta:
        db_table = "order_status_history"

        verbose_name = "Order Status History"

        verbose_name_plural = "Order Status Histories"

        ordering = ["-created_at", "-id"]

        indexes = [
            models.Index(
                fields=["order", "created_at"],
                name="order_history_date_idx",
            ),
            models.Index(
                fields=["order", "new_status"],
                name="order_history_status_idx",
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=~models.Q(
                    previous_status=models.F("new_status")
                ),
                name="order_history_status_changed",
            ),
        ]

    def __str__(self):
        previous = self.previous_status or "created"

        return (
            f"{self.order.order_number}: "
            f"{previous} -> {self.new_status}"
        )

    @property
    def is_initial_status(self):
        """
        Identify the initial order history record.
        """

        return not self.previous_status

    @property
    def status_description(self):
        """
        Return a readable status transition.
        """

        previous = (
            self.get_previous_status_display()
            if self.previous_status
            else "Order Created"
        )

        return (
            f"{previous} -> "
            f"{self.get_new_status_display()}"
        )



def default_reservation_expiry():
    """
    Return the default inventory reservation expiry.
    """

    return timezone.now() + timedelta(minutes=30)


class InventoryReservation(BaseModel):
    """
    Tracks inventory reserved for customer orders.
    """

    class ReservationStatus(models.TextChoices):
        RESERVED = "reserved", "Reserved"
        CONFIRMED = "confirmed", "Confirmed"
        RELEASED = "released", "Released"
        EXPIRED = "expired", "Expired"

    order = models.ForeignKey(
        Order,
        on_delete=models.PROTECT,
        related_name="inventory_reservations",
    )

    order_item = models.OneToOneField(
        OrderItem,
        on_delete=models.PROTECT,
        related_name="inventory_reservation",
    )

    inventory = models.ForeignKey(
        "products.Inventory",
        on_delete=models.PROTECT,
        related_name="order_reservations",
    )

    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
    )

    status = models.CharField(
        max_length=20,
        choices=ReservationStatus.choices,
        default=ReservationStatus.RESERVED,
        db_index=True,
    )

    reserved_at = models.DateTimeField(
        default=timezone.now,
    )

    expires_at = models.DateTimeField(
        default=default_reservation_expiry,
        db_index=True,
    )

    confirmed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    released_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    release_reason = models.CharField(
        max_length=500,
        blank=True,
    )

    metadata = models.JSONField(
        default=dict,
        blank=True,
    )

    class Meta:
        db_table = "inventory_reservations"

        verbose_name = "Inventory Reservation"

        verbose_name_plural = "Inventory Reservations"

        ordering = ["-created_at"]

        indexes = [
            models.Index(
                fields=["status", "expires_at"],
                name="reservation_expiry_idx",
            ),
            models.Index(
                fields=["inventory", "status"],
                name="reservation_stock_idx",
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1),
                name="reservation_quantity_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__lte=100),
                name="reservation_quantity_limit",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    expires_at__gt=models.F("reserved_at")
                ),
                name="reservation_valid_expiry",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status__in=[
                        "reserved",
                        "confirmed",
                        "released",
                        "expired",
                    ]
                ),
                name="reservation_valid_status",
            ),
        ]

    def __str__(self):
        return (
            f"{self.order.order_number} - "
            f"{self.quantity} units - "
            f"{self.status}"
        )

    @property
    def is_expired(self):
        """
        Check whether a pending reservation has expired.
        """

        return (
            self.status == self.ReservationStatus.RESERVED
            and timezone.now() >= self.expires_at
        )

    @property
    def is_reserved(self):
        return self.status == self.ReservationStatus.RESERVED

    @property
    def is_confirmed(self):
        return self.status == self.ReservationStatus.CONFIRMED

    @property
    def is_released(self):
        return self.status in (
            self.ReservationStatus.RELEASED,
            self.ReservationStatus.EXPIRED,
        )

    @property
    def remaining_seconds(self):
        """
        Return remaining reservation time in seconds.
        """

        if not self.is_reserved:
            return 0

        remaining = (
            self.expires_at - timezone.now()
        ).total_seconds()

        return max(0, int(remaining))
