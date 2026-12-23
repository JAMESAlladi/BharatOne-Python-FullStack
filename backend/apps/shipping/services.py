"""
Shipment management services for BharatOne.
"""

from copy import deepcopy

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.orders.models import Order

from .models import (
    Shipment,
    ShipmentTrackingEvent,
)

from .pricing import ShippingPricingService

from .validators import (
    validate_customer,
    validate_administrator,
    validate_order_for_shipping,
    validate_shipping_type,
    validate_shipping_zone,
    validate_shipping_amount,
    validate_shipment_ownership,
    validate_delivery_instructions,
)


class ShipmentService:
    """Manage shipment creation and retrieval."""

    @staticmethod
    def get_shipments(user):
        """Return shipments belonging to a customer."""

        validate_customer(user)

        return Shipment.objects.filter(
            order__user=user,
            order__is_active=True,
            order__is_deleted=False,
            is_active=True,
            is_deleted=False,
        ).select_related(
            "order",
            "delivery_partner",
            "shipping_zone",
        ).order_by("-created_at", "-id")

    @staticmethod
    def get_shipment(user, shipment_id):
        """Retrieve an individual customer shipment."""

        shipment = ShipmentService.get_shipments(
            user
        ).filter(
            id=shipment_id
        ).first()

        return validate_shipment_ownership(
            user,
            shipment,
        )

    @staticmethod
    def get_shipment_by_tracking_number(
        user,
        tracking_number,
    ):
        """Find a customer shipment by tracking number."""

        if not isinstance(tracking_number, str):
            raise ValidationError(
                "Invalid tracking number."
            )

        shipment = ShipmentService.get_shipments(
            user
        ).filter(
            tracking_number=tracking_number.strip().upper()
        ).first()

        return validate_shipment_ownership(
            user,
            shipment,
        )

    @staticmethod
    def get_shipment_by_order(user, order_id):
        """Retrieve a shipment using its order ID."""

        shipment = ShipmentService.get_shipments(
            user
        ).filter(
            order_id=order_id
        ).first()

        return validate_shipment_ownership(
            user,
            shipment,
        )

    @staticmethod
    @transaction.atomic
    def create_shipment(
        actor,
        order_id,
        shipping_type="standard",
        delivery_instructions="",
    ):
        """Create a shipment for an eligible order."""

        validate_administrator(actor)

        shipping_type = validate_shipping_type(
            shipping_type
        )

        delivery_instructions = (
            validate_delivery_instructions(
                delivery_instructions
            )
        )

        order = Order.objects.select_for_update().filter(
            id=order_id,
            is_active=True,
            is_deleted=False,
        ).first()

        if not order:
            raise ValidationError(
                "Order not found."
            )

        existing_shipment = (
            Shipment.objects.select_for_update()
            .filter(order=order)
            .first()
        )

        if existing_shipment:
            if (
                not existing_shipment.is_active
                or existing_shipment.is_deleted
            ):
                raise ValidationError(
                    "An unavailable shipment already "
                    "exists for this order."
                )

            if (
                existing_shipment.shipping_type
                != shipping_type
                or existing_shipment.delivery_instructions
                != delivery_instructions
            ):
                raise ValidationError(
                    "Shipment already exists with "
                    "different details."
                )

            if (
                existing_shipment.status
                == Shipment.ShipmentStatus.CANCELLED
                or order.status
                == Order.OrderStatus.CANCELLED
            ):
                raise ValidationError(
                    "Shipment or order is cancelled."
                )

            return existing_shipment

        validate_order_for_shipping(order)

        # The current checkout supports standard
        # shipping only. Premium shipping integration
        # will be implemented separately.

        if shipping_type != Shipment.ShippingType.STANDARD:
            raise ValidationError(
                "Only standard shipping is currently "
                "supported for existing orders."
            )

        address = deepcopy(
            order.shipping_address_snapshot
        )

        postal_code = address["postal_code"]

        zone = ShippingPricingService.get_shipping_zone(
            postal_code
        )

        validate_shipping_zone(
            zone=zone,
            postal_code=postal_code,
            shipping_type=shipping_type,
            payment_method=order.payment_method,
        )

        # Preserve the original checkout charge.
        # Never change the customer's order total
        # after checkout.

        shipping_charge = validate_shipping_amount(
            order.shipping_charge
        )

        shipment = Shipment.objects.create(
            order=order,
            shipping_zone=zone,
            shipping_type=shipping_type,
            status=Shipment.ShipmentStatus.PENDING,
            shipping_charge=shipping_charge,
            currency=order.currency,
            shipping_address_snapshot=address,
            delivery_instructions=delivery_instructions,
        )

        ShipmentTrackingEvent.objects.create(
            shipment=shipment,
            event_type=(
                ShipmentTrackingEvent.EventType.CREATED
            ),
            previous_status="",
            current_status=shipment.status,
            event_source=(
                ShipmentTrackingEvent.EventSource.ADMIN
            ),
            title="Shipment created",
            description=(
                "Your order shipment has been created."
            ),
            event_timestamp=timezone.now(),
            recorded_by=actor,
            is_customer_visible=True,
        )

        return shipment

    @staticmethod
    def get_tracking_history(user, shipment_id):
        """Return customer-visible tracking events."""

        shipment = ShipmentService.get_shipment(
            user,
            shipment_id,
        )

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
    def get_shipment_summary(user, shipment_id):
        """Return a customer-safe shipment summary."""

        shipment = ShipmentService.get_shipment(
            user,
            shipment_id,
        )

        return {
            "shipment_id": str(shipment.id),
            "tracking_number": shipment.tracking_number,
            "order_id": str(shipment.order_id),
            "order_number": shipment.order.order_number,
            "shipping_type": shipment.shipping_type,
            "status": shipment.status,
            "shipping_charge": shipment.shipping_charge,
            "currency": shipment.currency,
            "delivery_partner": (
                shipment.delivery_partner.name
                if shipment.delivery_partner
                else None
            ),
            "estimated_delivery_date": (
                shipment.estimated_delivery_date
            ),
            "delivered_at": shipment.delivered_at,
            "delivery_attempts": shipment.delivery_attempts,
            "is_delivered": shipment.is_delivered,
            "is_delayed": shipment.is_delayed,
            "is_in_transit": shipment.is_in_transit,
        }

    @staticmethod
    def get_admin_shipments(actor):
        """Return shipments for administrative monitoring."""

        validate_administrator(actor)

        return Shipment.objects.filter(
            is_active=True,
            is_deleted=False,
        ).select_related(
            "order",
            "delivery_partner",
            "shipping_zone",
        ).order_by("-created_at", "-id")

    @staticmethod
    def get_admin_shipment(actor, shipment_id):
        """Retrieve a shipment for administrative operations."""

        shipment = ShipmentService.get_admin_shipments(
            actor
        ).filter(
            id=shipment_id
        ).first()

        if not shipment:
            raise ValidationError(
                "Shipment not found."
            )

        return shipment
