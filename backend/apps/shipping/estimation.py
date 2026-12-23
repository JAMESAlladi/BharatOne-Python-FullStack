"""
Estimated delivery calculation for BharatOne Shipping.
"""

from datetime import date, datetime, timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Shipment

from .pricing import ShippingPricingService

from .services import ShipmentService

from .assignments import DeliveryAssignmentService

from .validators import (
    validate_administrator,
    validate_shipping_type,
    validate_shipping_zone,
)


class DeliveryEstimationService:
    """Calculate estimated delivery dates and windows."""

    TERMINAL_STATUSES = (
        Shipment.ShipmentStatus.DELIVERED,
        Shipment.ShipmentStatus.CANCELLED,
        Shipment.ShipmentStatus.RETURNED,
    )

    @staticmethod
    def calculate_delivery_window(
        postal_code,
        shipping_type="standard",
        payment_method="cod",
        start_date=None,
    ):
        """Calculate the earliest and latest delivery dates."""

        shipping_type = validate_shipping_type(
            shipping_type
        )

        zone = ShippingPricingService.get_shipping_zone(
            postal_code
        )

        validate_shipping_zone(
            zone=zone,
            postal_code=postal_code,
            shipping_type=shipping_type,
            payment_method=payment_method,
        )

        if start_date is None:
            start_date = timezone.localdate()

        if (
            not isinstance(start_date, date)
            or isinstance(start_date, datetime)
        ):
            raise ValidationError(
                "Invalid delivery start date."
            )

        if shipping_type == "same_day":

            minimum_days = 0
            maximum_days = 0

        elif shipping_type == "express":

            minimum_days = max(
                1,
                zone.minimum_delivery_days - 1,
            )

            maximum_days = max(
                minimum_days,
                zone.maximum_delivery_days - 2,
            )

        else:

            minimum_days = zone.minimum_delivery_days
            maximum_days = zone.maximum_delivery_days

        earliest_date = start_date + timedelta(
            days=minimum_days
        )

        latest_date = start_date + timedelta(
            days=maximum_days
        )

        return {
            "postal_code": postal_code,
            "zone_name": zone.name,
            "shipping_type": shipping_type,
            "start_date": start_date,
            "minimum_delivery_days": minimum_days,
            "maximum_delivery_days": maximum_days,
            "earliest_delivery_date": earliest_date,
            "latest_delivery_date": latest_date,
            "estimated_delivery_date": latest_date,
        }

    @staticmethod
    def calculate_estimated_delivery_date(
        postal_code,
        shipping_type="standard",
        payment_method="cod",
        start_date=None,
    ):
        """Return the estimated delivery date."""

        window = (
            DeliveryEstimationService.calculate_delivery_window(
                postal_code=postal_code,
                shipping_type=shipping_type,
                payment_method=payment_method,
                start_date=start_date,
            )
        )

        return window["estimated_delivery_date"]

    @staticmethod
    @transaction.atomic
    def update_shipment_estimate(actor, shipment_id):
        """Calculate and save a shipment delivery estimate."""

        validate_administrator(actor)

        shipment = (
            DeliveryAssignmentService._lock_shipment(
                shipment_id
            )
        )

        if shipment.status in (
            DeliveryEstimationService.TERMINAL_STATUSES
        ):
            raise ValidationError(
                "Cannot update a completed shipment."
            )

        if shipment.order.status in (
            "cancelled",
            "returned",
            "delivered",
        ):
            raise ValidationError(
                "Order is no longer eligible."
            )

        # Preserve an existing delivery commitment.

        if shipment.estimated_delivery_date:
            return shipment

        address = shipment.shipping_address_snapshot

        postal_code = address.get("postal_code")

        start_date = timezone.localdate(
            shipment.created_at
        )

        estimated_date = (
            DeliveryEstimationService
            .calculate_estimated_delivery_date(
                postal_code=postal_code,
                shipping_type=shipment.shipping_type,
                payment_method=shipment.order.payment_method,
                start_date=start_date,
            )
        )

        shipment.estimated_delivery_date = estimated_date

        shipment.save(
            update_fields=[
                "estimated_delivery_date",
                "updated_at",
            ]
        )

        return shipment

    @staticmethod
    def get_remaining_delivery_days(shipment):
        """Return remaining calendar days until delivery."""

        if shipment.status in (
            DeliveryEstimationService.TERMINAL_STATUSES
        ):
            return None

        if not shipment.estimated_delivery_date:
            return None

        remaining = (
            shipment.estimated_delivery_date
            - timezone.localdate()
        ).days

        return max(0, remaining)

    @staticmethod
    def get_delay_days(shipment):
        """Return the number of overdue calendar days."""

        if not shipment.estimated_delivery_date:
            return 0

        if shipment.status in (
            Shipment.ShipmentStatus.CANCELLED,
            Shipment.ShipmentStatus.RETURNED,
        ):
            return 0

        if shipment.is_delivered:

            if not shipment.delivered_at:
                return 0

            reference_date = timezone.localdate(
                shipment.delivered_at
            )

        else:
            reference_date = timezone.localdate()

        delay = (
            reference_date
            - shipment.estimated_delivery_date
        ).days

        return max(0, delay)

    @staticmethod
    def get_delivery_estimate(user, shipment_id):
        """Return customer-safe delivery estimate details."""

        shipment = ShipmentService.get_shipment(
            user,
            shipment_id,
        )

        return {
            "shipment_id": str(shipment.id),
            "tracking_number": shipment.tracking_number,
            "shipping_type": shipment.shipping_type,
            "status": shipment.status,
            "estimated_delivery_date": (
                shipment.estimated_delivery_date
            ),
            "remaining_delivery_days": (
                DeliveryEstimationService
                .get_remaining_delivery_days(shipment)
            ),
            "is_delayed": shipment.is_delayed,
            "delay_days": (
                DeliveryEstimationService.get_delay_days(
                    shipment
                )
            ),
            "is_delivered": shipment.is_delivered,
            "delivered_at": shipment.delivered_at,
        }

    @staticmethod
    def get_delayed_shipments(actor):
        """Return overdue shipments for administrators."""

        validate_administrator(actor)

        return Shipment.objects.filter(
            is_active=True,
            is_deleted=False,
            order__is_active=True,
            order__is_deleted=False,
            estimated_delivery_date__lt=(
                timezone.localdate()
            ),
        ).exclude(
            status__in=(
                DeliveryEstimationService.TERMINAL_STATUSES
            )
        ).exclude(
            order__status__in=[
                "cancelled",
                "returned",
                "delivered",
            ]
        ).select_related(
            "order",
            "delivery_partner",
            "shipping_zone",
        ).order_by(
            "estimated_delivery_date",
            "id",
        )
