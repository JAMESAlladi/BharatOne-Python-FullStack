"""
Database models for BharatOne Order Management
and Checkout System.
"""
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
