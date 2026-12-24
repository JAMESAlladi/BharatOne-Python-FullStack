"""
REST API serializers for BharatOne Shipping.
"""

from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field

from .models import (
    DeliveryPartner,
    ShippingZone,
    Shipment,
    ShipmentTrackingEvent,
    DeliveryAssignment,
)

from .validators import (
    validate_postal_code,
    validate_shipping_amount,
)

from .estimation import DeliveryEstimationService


class DeliveryPartnerSerializer(serializers.ModelSerializer):
    """Public delivery partner information."""

    supported_shipping_types = serializers.ListField(
        child=serializers.CharField(),
        read_only=True,
    )

    class Meta:
        model = DeliveryPartner

        fields = (
            "id",
            "name",
            "code",
            "partner_type",
            "description",
            "website",
            "supports_standard",
            "supports_express",
            "supports_same_day",
            "supports_cod",
            "supported_shipping_types",
            "is_available",
        )

        read_only_fields = fields


class ShippingZoneSerializer(serializers.ModelSerializer):
    """Shipping zone information."""

    estimated_delivery_range = serializers.CharField(
        read_only=True
    )

    class Meta:
        model = ShippingZone

        fields = (
            "id",
            "name",
            "code",
            "country",
            "state",
            "city",
            "postal_code_prefix",
            "standard_shipping_charge",
            "express_shipping_charge",
            "same_day_shipping_charge",
            "free_shipping_threshold",
            "minimum_delivery_days",
            "maximum_delivery_days",
            "estimated_delivery_range",
            "supports_standard",
            "supports_express",
            "supports_same_day",
            "supports_cod",
        )

        read_only_fields = fields


class ShipmentTrackingEventSerializer(
    serializers.ModelSerializer
):
    """Customer-visible shipment tracking information."""

    formatted_location = serializers.CharField(
        read_only=True
    )

    class Meta:
        model = ShipmentTrackingEvent

        fields = (
            "id",
            "event_type",
            "previous_status",
            "current_status",
            "title",
            "description",
            "location",
            "city",
            "state",
            "formatted_location",
            "event_timestamp",
        )

        read_only_fields = fields


class ShipmentListSerializer(serializers.ModelSerializer):
    """Lightweight customer shipment list."""

    order_number = serializers.CharField(
        source="order.order_number",
        read_only=True,
    )

    delivery_partner_name = serializers.CharField(
        source="delivery_partner.name",
        read_only=True,
        allow_null=True,
    )

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    is_delivered = serializers.BooleanField(
        read_only=True
    )

    is_delayed = serializers.BooleanField(
        read_only=True
    )

    class Meta:
        model = Shipment

        fields = (
            "id",
            "tracking_number",
            "order_number",
            "delivery_partner_name",
            "shipping_type",
            "status",
            "status_display",
            "shipping_charge",
            "currency",
            "estimated_delivery_date",
            "delivery_attempts",
            "is_delivered",
            "is_delayed",
            "created_at",
        )

        read_only_fields = fields


class ShipmentDetailSerializer(ShipmentListSerializer):
    """Detailed customer shipment information."""

    tracking_events = serializers.SerializerMethodField()

    remaining_delivery_days = (
        serializers.SerializerMethodField()
    )

    delay_days = serializers.SerializerMethodField()

    class Meta(ShipmentListSerializer.Meta):

        fields = ShipmentListSerializer.Meta.fields + (
            "external_tracking_number",
            "assigned_at",
            "packed_at",
            "picked_up_at",
            "shipped_at",
            "out_for_delivery_at",
            "delivered_at",
            "cancelled_at",
            "returned_at",
            "remaining_delivery_days",
            "delay_days",
            "tracking_events",
            "updated_at",
        )

        read_only_fields = fields

    @extend_schema_field(ShipmentTrackingEventSerializer(many=True))
    def get_tracking_events(self, obj):

        events = obj.tracking_events.filter(
            is_active=True,
            is_deleted=False,
            is_customer_visible=True,
        ).order_by(
            "-event_timestamp",
            "-created_at",
            "-id",
        )

        return ShipmentTrackingEventSerializer(
            events,
            many=True,
        ).data

    @extend_schema_field(serializers.IntegerField(allow_null=True))
    def get_remaining_delivery_days(self, obj):

        return (
            DeliveryEstimationService
            .get_remaining_delivery_days(obj)
        )

    @extend_schema_field(serializers.IntegerField(min_value=0))
    def get_delay_days(self, obj):

        return DeliveryEstimationService.get_delay_days(
            obj
        )


class DeliveryAssignmentSerializer(
    serializers.ModelSerializer
):
    """Administrator-only assignment information."""

    shipment_tracking_number = serializers.CharField(
        source="shipment.tracking_number",
        read_only=True,
    )

    delivery_partner_name = serializers.CharField(
        source="delivery_partner.name",
        read_only=True,
    )

    is_ongoing = serializers.BooleanField(
        read_only=True
    )

    class Meta:
        model = DeliveryAssignment

        fields = (
            "id",
            "assignment_reference",
            "shipment_tracking_number",
            "delivery_partner_name",
            "agent_name",
            "agent_phone",
            "vehicle_number",
            "external_assignment_id",
            "status",
            "assigned_at",
            "accepted_at",
            "started_at",
            "completed_at",
            "cancelled_at",
            "rejection_reason",
            "cancellation_reason",
            "notes",
            "is_ongoing",
        )

        read_only_fields = fields


class ShippingQuoteRequestSerializer(serializers.Serializer):
    """Validate shipping quote requests."""

    postal_code = serializers.CharField(
        max_length=6
    )

    subtotal = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=0,
    )

    shipping_type = serializers.ChoiceField(
        choices=Shipment.ShippingType.choices,
        default=Shipment.ShippingType.STANDARD,
    )

    payment_method = serializers.ChoiceField(
        choices=(
            "cod",
            "upi",
            "card",
            "net_banking",
            "wallet",
        ),
        default="cod",
    )

    def validate_postal_code(self, value):

        return validate_postal_code(value)

    def validate_subtotal(self, value):

        return validate_shipping_amount(value)


class ShipmentCreateSerializer(serializers.Serializer):
    """Validate administrator shipment creation."""

    order_id = serializers.UUIDField()

    shipping_type = serializers.ChoiceField(
        choices=(
            Shipment.ShippingType.STANDARD,
        ),
        default=Shipment.ShippingType.STANDARD,
    )

    delivery_instructions = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        default="",
    )


class DeliveryAssignmentCreateSerializer(
    serializers.Serializer
):
    """Validate delivery partner assignment requests."""

    partner_id = serializers.UUIDField()

    agent_name = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
        default="",
    )

    agent_phone = serializers.RegexField(
        regex=r"^\+?[1-9]\d{7,14}$",
        required=False,
        allow_blank=True,
        default="",
    )

    vehicle_number = serializers.CharField(
        max_length=30,
        required=False,
        allow_blank=True,
        default="",
    )

    notes = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        default="",
    )


class AssignmentStatusUpdateSerializer(
    serializers.Serializer
):
    """Validate assignment status update requests."""

    new_status = serializers.ChoiceField(
        choices=(
            "accepted",
            "rejected",
            "in_progress",
            "completed",
            "cancelled",
        )
    )

    reason = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        default="",
    )

    def validate(self, attrs):

        if attrs["new_status"] in (
            "rejected",
            "cancelled",
        ):
            if not attrs["reason"].strip():
                raise serializers.ValidationError(
                    {
                        "reason": (
                            "A reason is required."
                        )
                    }
                )

        return attrs


class ShipmentStatusUpdateSerializer(
    serializers.Serializer
):
    """Validate shipment lifecycle updates."""

    new_status = serializers.ChoiceField(
        choices=(
            "packed",
            "picked_up",
            "in_transit",
            "out_for_delivery",
            "delivered",
            "failed",
            "cancelled",
        )
    )

    reason = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        default="",
    )

    def validate(self, attrs):

        if attrs["new_status"] in (
            "failed",
            "cancelled",
        ):
            if not attrs["reason"].strip():
                raise serializers.ValidationError(
                    {
                        "reason": (
                            "A reason is required."
                        )
                    }
                )

        return attrs


class TrackingEventCreateSerializer(
    serializers.Serializer
):
    """Validate administrator tracking updates."""

    event_type = serializers.ChoiceField(
        choices=(
            "arrived_at_hub",
            "departed_hub",
            "delayed",
        )
    )

    title = serializers.CharField(
        max_length=200
    )

    description = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        default="",
    )

    location = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
        default="",
    )

    city = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
        default="",
    )

    state = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
        default="",
    )

    postal_code = serializers.CharField(
        max_length=6,
        required=False,
        allow_blank=True,
        default="",
    )

    external_event_id = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
        default="",
    )

    is_customer_visible = serializers.BooleanField(
        default=False
    )

    def validate_postal_code(self, value):

        if value:
            return validate_postal_code(value)

        return value


class DeliveryEstimateSerializer(serializers.Serializer):
    """Customer delivery estimate response."""

    shipment_id = serializers.UUIDField()

    tracking_number = serializers.CharField()

    shipping_type = serializers.CharField()

    status = serializers.CharField()

    estimated_delivery_date = serializers.DateField(
        allow_null=True
    )

    remaining_delivery_days = serializers.IntegerField(
        allow_null=True
    )

    is_delayed = serializers.BooleanField()

    delay_days = serializers.IntegerField()

    is_delivered = serializers.BooleanField()

    delivered_at = serializers.DateTimeField(
        allow_null=True
    )


class ShippingServiceabilitySerializer(
    serializers.Serializer
):
    """Validate postal code serviceability requests."""

    postal_code = serializers.CharField(
        max_length=6
    )

    def validate_postal_code(self, value):

        return validate_postal_code(value)


class ShippingQuoteResponseSerializer(serializers.Serializer):
    zone_id = serializers.UUIDField()
    zone_name = serializers.CharField()
    postal_code = serializers.CharField()
    city = serializers.CharField()
    state = serializers.CharField()
    country = serializers.CharField()
    currency = serializers.CharField()
    shipping_type = serializers.CharField()
    subtotal = serializers.FloatField()
    shipping_charge = serializers.FloatField()
    total_before_tax = serializers.FloatField()
    is_free_shipping = serializers.BooleanField()
    free_standard_shipping_threshold = serializers.FloatField()
    remaining_for_free_standard_shipping = serializers.FloatField()
    supports_cod = serializers.BooleanField()


class ShippingServiceabilityResponseSerializer(serializers.Serializer):
    postal_code = serializers.CharField()
    is_serviceable = serializers.BooleanField()
    message = serializers.CharField(required=False)
    zone_name = serializers.CharField(required=False)
    city = serializers.CharField(required=False)
    state = serializers.CharField(required=False)
    supports_standard = serializers.BooleanField(required=False)
    supports_express = serializers.BooleanField(required=False)
    supports_same_day = serializers.BooleanField(required=False)
    supports_cod = serializers.BooleanField(required=False)


class CustomerTrackingEventSerializer(serializers.Serializer):
    event_id = serializers.UUIDField()
    event_type = serializers.CharField()
    title = serializers.CharField()
    description = serializers.CharField(allow_blank=True)
    previous_status = serializers.CharField(allow_blank=True)
    current_status = serializers.CharField()
    location = serializers.CharField(allow_blank=True)
    city = serializers.CharField(allow_blank=True)
    state = serializers.CharField(allow_blank=True)
    event_timestamp = serializers.DateTimeField()


class ShipmentLocationSerializer(serializers.Serializer):
    location = serializers.CharField(allow_blank=True)
    city = serializers.CharField(allow_blank=True)
    state = serializers.CharField(allow_blank=True)
    updated_at = serializers.DateTimeField()


class CustomerTrackingResponseSerializer(serializers.Serializer):
    shipment_id = serializers.UUIDField()
    tracking_number = serializers.CharField()
    order_number = serializers.CharField()
    status = serializers.CharField()
    status_display = serializers.CharField()
    shipping_type = serializers.CharField()
    delivery_partner = serializers.CharField(allow_null=True)
    estimated_delivery_date = serializers.DateField(allow_null=True)
    delivered_at = serializers.DateTimeField(allow_null=True)
    is_delivered = serializers.BooleanField()
    is_delayed = serializers.BooleanField()
    progress_percentage = serializers.IntegerField(allow_null=True)
    latest_location = ShipmentLocationSerializer(allow_null=True)
    tracking_events = CustomerTrackingEventSerializer(many=True)


class ShipmentSummaryResponseSerializer(serializers.Serializer):
    shipment_id = serializers.UUIDField()
    tracking_number = serializers.CharField()
    order_id = serializers.UUIDField()
    order_number = serializers.CharField()
    shipping_type = serializers.CharField()
    status = serializers.CharField()
    shipping_charge = serializers.FloatField()
    currency = serializers.CharField()
    delivery_partner = serializers.CharField(allow_null=True)
    estimated_delivery_date = serializers.DateField(allow_null=True)
    delivered_at = serializers.DateTimeField(allow_null=True)
    delivery_attempts = serializers.IntegerField()
    is_delivered = serializers.BooleanField()
    is_delayed = serializers.BooleanField()
    is_in_transit = serializers.BooleanField()


class LatestLocationResponseSerializer(serializers.Serializer):
    latest_location = ShipmentLocationSerializer(allow_null=True)
