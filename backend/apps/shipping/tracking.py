"""
Order tracking services for BharatOne Shipping.
"""

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.orders.models import Order

from .models import Shipment, ShipmentTrackingEvent

from .services import ShipmentService

from .assignments import DeliveryAssignmentService

from .validators import (
    validate_administrator,
    validate_postal_code,
)


class OrderTrackingService:
    """Manage shipment tracking and customer timelines."""

    LOCATION_EVENTS = (
        ShipmentTrackingEvent.EventType.ARRIVED_AT_HUB,
        ShipmentTrackingEvent.EventType.DEPARTED_HUB,
        ShipmentTrackingEvent.EventType.DELAYED,
    )

    @staticmethod
    def _visible_events(shipment):
        """Return customer-visible tracking events."""

        return shipment.tracking_events.filter(
            is_active=True,
            is_deleted=False,
            is_customer_visible=True,
        ).order_by(
            "-event_timestamp",
            "-created_at",
            "-id",
        )

    @staticmethod
    def _serialize_event(event):
        """Convert a tracking event into safe customer data."""

        return {
            "event_id": str(event.id),
            "event_type": event.event_type,
            "title": event.title,
            "description": event.description,
            "previous_status": event.previous_status,
            "current_status": event.current_status,
            "location": event.formatted_location,
            "city": event.city,
            "state": event.state,
            "event_timestamp": event.event_timestamp,
        }

    @staticmethod
    def _latest_location(shipment):
        """Find the latest reported shipment location."""

        event = OrderTrackingService._visible_events(
            shipment
        ).exclude(
            location="",
            city="",
            state="",
            postal_code="",
        ).first()

        if not event:
            return None

        return {
            "location": event.formatted_location,
            "city": event.city,
            "state": event.state,
            "updated_at": event.event_timestamp,
        }

    @staticmethod
    def get_tracking_timeline(user, shipment_id):
        """Return the customer shipment timeline."""

        shipment = ShipmentService.get_shipment(
            user,
            shipment_id,
        )

        events = OrderTrackingService._visible_events(
            shipment
        )

        return [
            OrderTrackingService._serialize_event(event)
            for event in events
        ]

    @staticmethod
    def get_latest_location(user, shipment_id):
        """Return the latest customer-visible location."""

        shipment = ShipmentService.get_shipment(
            user,
            shipment_id,
        )

        return OrderTrackingService._latest_location(
            shipment
        )

    @staticmethod
    def get_tracking_progress(shipment):
        """Return an estimated delivery milestone percentage."""

        progress = {
            "pending": 0,
            "assigned": 15,
            "packed": 30,
            "picked_up": 45,
            "in_transit": 65,
            "out_for_delivery": 90,
            "delivered": 100,
        }

        return progress.get(shipment.status)

    @staticmethod
    def _build_tracking_response(shipment):
        """Build a complete customer tracking response."""

        events = OrderTrackingService._visible_events(
            shipment
        )

        return {
            "shipment_id": str(shipment.id),
            "tracking_number": shipment.tracking_number,
            "order_number": shipment.order.order_number,
            "status": shipment.status,
            "status_display": shipment.get_status_display(),
            "shipping_type": shipment.shipping_type,
            "delivery_partner": (
                shipment.delivery_partner.name
                if shipment.delivery_partner
                else None
            ),
            "estimated_delivery_date": (
                shipment.estimated_delivery_date
            ),
            "delivered_at": shipment.delivered_at,
            "is_delivered": shipment.is_delivered,
            "is_delayed": shipment.is_delayed,
            "progress_percentage": (
                OrderTrackingService.get_tracking_progress(
                    shipment
                )
            ),
            "latest_location": (
                OrderTrackingService._latest_location(
                    shipment
                )
            ),
            "tracking_events": [
                OrderTrackingService._serialize_event(event)
                for event in events
            ],
        }

    @staticmethod
    def track_by_shipment_id(user, shipment_id):
        """Track a shipment using its UUID."""

        shipment = ShipmentService.get_shipment(
            user,
            shipment_id,
        )

        return (
            OrderTrackingService._build_tracking_response(
                shipment
            )
        )

    @staticmethod
    def track_by_tracking_number(user, tracking_number):
        """Track a shipment using its tracking number."""

        shipment = (
            ShipmentService.get_shipment_by_tracking_number(
                user,
                tracking_number,
            )
        )

        return (
            OrderTrackingService._build_tracking_response(
                shipment
            )
        )

    @staticmethod
    def track_by_order(user, order_id):
        """Track a shipment using its order UUID."""

        shipment = ShipmentService.get_shipment_by_order(
            user,
            order_id,
        )

        return (
            OrderTrackingService._build_tracking_response(
                shipment
            )
        )

    @staticmethod
    @transaction.atomic
    def record_location_event(
        actor,
        shipment_id,
        event_type,
        title,
        description="",
        location="",
        city="",
        state="",
        postal_code="",
        external_event_id="",
        is_customer_visible=True,
    ):
        """Record a location update without changing status."""

        validate_administrator(actor)

        shipment = (
            DeliveryAssignmentService._lock_shipment(
                shipment_id
            )
        )

        if event_type not in OrderTrackingService.LOCATION_EVENTS:
            raise ValidationError(
                "Unsupported location event type."
            )

        if shipment.status not in (
            Shipment.ShipmentStatus.PICKED_UP,
            Shipment.ShipmentStatus.IN_TRANSIT,
            Shipment.ShipmentStatus.OUT_FOR_DELIVERY,
        ):
            raise ValidationError(
                "Shipment is not currently in transit."
            )

        if shipment.order.status in (
            Order.OrderStatus.CANCELLED,
            Order.OrderStatus.RETURNED,
            Order.OrderStatus.DELIVERED,
        ):
            raise ValidationError(
                "Order is no longer eligible for tracking updates."
            )

        text_fields = {
            "title": (title, 200),
            "description": (description, 1000),
            "location": (location, 255),
            "city": (city, 100),
            "state": (state, 100),
            "external_event_id": (external_event_id, 150),
        }

        cleaned = {}

        for field, (value, limit) in text_fields.items():
            if not isinstance(value, str):
                raise ValidationError(
                    f"{field} must be text."
                )

            value = value.strip()

            if len(value) > limit:
                raise ValidationError(
                    f"{field} exceeds the allowed length."
                )

            cleaned[field] = value

        if not cleaned["title"]:
            raise ValidationError(
                "Tracking event title is required."
            )

        if not isinstance(is_customer_visible, bool):
            raise ValidationError(
                "Customer visibility must be a boolean."
            )

        if postal_code:
            postal_code = validate_postal_code(
                postal_code
            )

        event_data = {
            **cleaned,
            "event_type": event_type,
            "postal_code": postal_code,
            "is_customer_visible": is_customer_visible,
        }

        if cleaned["external_event_id"]:
            existing = (
                ShipmentTrackingEvent.objects.filter(
                    shipment=shipment,
                    external_event_id=cleaned[
                        "external_event_id"
                    ],
                ).first()
            )

            if existing:
                if any(
                    getattr(existing, field) != value
                    for field, value in event_data.items()
                ):
                    raise ValidationError(
                        "Tracking event ID already exists "
                        "with different details."
                    )

                return existing

        event = ShipmentTrackingEvent(
            shipment=shipment,
            previous_status=shipment.status,
            current_status=shipment.status,
            event_source=(
                ShipmentTrackingEvent.EventSource.ADMIN
            ),
            recorded_by=actor,
            **event_data,
        )

        event.full_clean()
        event.save()

        return event
