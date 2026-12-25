"""
REST API serializers for BharatOne
Order Management and Checkout System.
"""

from django.core.exceptions import ValidationError
from rest_framework import serializers
from .validators import validate_payment_method
from drf_spectacular.utils import extend_schema_field

from .models import (
    ShippingAddress,
    Order,
    OrderItem,
    OrderStatusHistory,
)


class ShippingAddressSerializer(
    serializers.ModelSerializer
):
    """
    Serialize customer shipping addresses.
    """

    formatted_address = serializers.CharField(
        read_only=True
    )

    class Meta:
        model = ShippingAddress

        fields = (
            "id",
            "full_name",
            "phone_number",
            "address_type",
            "address_line_1",
            "address_line_2",
            "landmark",
            "city",
            "state",
            "postal_code",
            "country",
            "is_default",
            "formatted_address",
            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "id",
            "formatted_address",
            "created_at",
            "updated_at",
        )

        # Default address uniqueness is handled
        # by the transactional address service.
        validators = []

    def validate_country(self, value):

        if value != "IN":
            raise serializers.ValidationError(
                "Delivery is available only in India."
            )

        return value


class CheckoutSerializer(serializers.Serializer):
    """
    Validate customer checkout requests.
    """

    shipping_address_id = serializers.UUIDField()

    idempotency_key = serializers.UUIDField()

    payment_method = serializers.ChoiceField(
        choices=[
            Order.PaymentMethod.COD,
            Order.PaymentMethod.CARD,
        ],
        help_text="Card requires explicitly enabled development sandbox.",
        default=Order.PaymentMethod.COD,
    )

    customer_notes = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        default="",
    )

    def validate_payment_method(self, value):

        try:
            validate_payment_method(value)
        except ValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc

        return value

    def validate_idempotency_key(self, value):

        if value.int == 0:
            raise serializers.ValidationError(
                "A nonzero checkout key is required."
            )

        return value


class OrderItemSerializer(
    serializers.ModelSerializer
):
    """
    Serialize purchased product snapshots.
    """

    product_id = serializers.UUIDField(
        read_only=True,
        allow_null=True,
    )

    discount_percentage = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        read_only=True,
    )

    class Meta:
        model = OrderItem

        fields = (
            "id",
            "product_id",
            "product_name",
            "product_slug",
            "product_sku",
            "product_snapshot",
            "quantity",
            "original_unit_price",
            "unit_price",
            "subtotal",
            "discount_amount",
            "discount_percentage",
            "total_amount",
            "created_at",
        )

        read_only_fields = fields


class OrderStatusHistorySerializer(
    serializers.ModelSerializer
):
    """
    Serialize customer-visible order history.
    """

    status_description = serializers.CharField(
        read_only=True
    )

    class Meta:
        model = OrderStatusHistory

        fields = (
            "id",
            "previous_status",
            "new_status",
            "status_description",
            "notes",
            "created_at",
        )

        read_only_fields = fields


class OrderListSerializer(
    serializers.ModelSerializer
):
    """
    Serialize customer order list records.
    """

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    payment_status_display = serializers.CharField(
        source="get_payment_status_display",
        read_only=True,
    )

    total_items = serializers.SerializerMethodField()

    can_cancel = serializers.BooleanField(
        read_only=True
    )

    class Meta:
        model = Order

        fields = (
            "id",
            "order_number",
            "status",
            "status_display",
            "payment_status",
            "payment_status_display",
            "payment_method",
            "currency",
            "total_items",
            "subtotal",
            "discount_amount",
            "tax_amount",
            "shipping_charge",
            "total_amount",
            "can_cancel",
            "created_at",
        )

        read_only_fields = fields

    @extend_schema_field(serializers.IntegerField(min_value=0))
    def get_total_items(self, obj):

        return sum(
            item.quantity
            for item in obj.items.filter(
                is_active=True,
                is_deleted=False,
            )
        )


class OrderDetailSerializer(OrderListSerializer):
    """
    Serialize complete customer order details.
    """

    items = serializers.SerializerMethodField()

    status_history = (
        serializers.SerializerMethodField()
    )

    is_paid = serializers.BooleanField(
        read_only=True
    )

    is_cancelled = serializers.BooleanField(
        read_only=True
    )

    is_delivered = serializers.BooleanField(
        read_only=True
    )

    class Meta(OrderListSerializer.Meta):

        fields = OrderListSerializer.Meta.fields + (
            "shipping_address_snapshot",
            "items",
            "status_history",
            "customer_notes",
            "cancellation_reason",
            "is_paid",
            "is_cancelled",
            "is_delivered",
            "confirmed_at",
            "shipped_at",
            "delivered_at",
            "cancelled_at",
            "updated_at",
        )

        read_only_fields = fields

    @extend_schema_field(OrderItemSerializer(many=True))
    def get_items(self, obj):

        items = obj.items.filter(
            is_active=True,
            is_deleted=False,
        ).order_by(
            "created_at",
            "id",
        )

        return OrderItemSerializer(
            items,
            many=True,
            context=self.context,
        ).data

    @extend_schema_field(OrderStatusHistorySerializer(many=True))
    def get_status_history(self, obj):

        history = obj.status_history.filter(
            is_active=True,
            is_deleted=False,
            is_customer_visible=True,
        ).order_by(
            "-created_at",
            "-id",
        )

        return OrderStatusHistorySerializer(
            history,
            many=True,
            context=self.context,
        ).data


class OrderCancellationSerializer(
    serializers.Serializer
):
    """
    Validate customer cancellation requests.
    """

    reason = serializers.CharField(
        max_length=1000,
        allow_blank=False,
        trim_whitespace=True,
    )

    def validate_reason(self, value):

        if not value.strip():
            raise serializers.ValidationError(
                "Cancellation reason is required."
            )

        return value


class OrderSummarySerializer(
    serializers.Serializer
):
    """
    Serialize order pricing summaries.
    """

    order_id = serializers.UUIDField()

    order_number = serializers.CharField()

    status = serializers.CharField()

    payment_status = serializers.CharField()

    payment_method = serializers.CharField()

    currency = serializers.CharField()

    subtotal = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
    )

    discount_amount = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
    )

    tax_amount = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
    )

    shipping_charge = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
    )

    total_amount = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
    )

    total_items = serializers.IntegerField()

    can_cancel = serializers.BooleanField()

    created_at = serializers.DateTimeField()


class OrderStatusUpdateSerializer(
    serializers.Serializer
):
    """
    Validate administrative status update requests.
    """

    new_status = serializers.ChoiceField(
        choices=Order.OrderStatus.choices,
    )

    notes = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        default="",
    )
