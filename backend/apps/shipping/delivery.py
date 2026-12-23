"""
Delivery status management for BharatOne Shipping.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.orders.models import Order
from apps.orders.services import OrderService

from .models import (
    Shipment,
    ShipmentTrackingEvent,
    DeliveryAssignment,
)

from .assignments import DeliveryAssignmentService

from .validators import (
    validate_administrator,
    validate_shipment_status_transition,
    validate_delivery_attempts,
    validate_reason,
)


class DeliveryStatusService:
    """Manage shipment and order delivery transitions."""

    STATUS_EVENTS = {
        "packed": "packed",
        "picked_up": "picked_up",
        "in_transit": "in_transit",
        "out_for_delivery": "out_for_delivery",
        "delivered": "delivered",
        "failed": "delivery_failed",
        "cancelled": "cancelled",
        "returned": "returned",
    }

    STATUS_TITLES = {
        "packed": "Package packed",
        "picked_up": "Package picked up",
        "in_transit": "Shipment in transit",
        "out_for_delivery": "Out for delivery",
        "delivered": "Package delivered",
        "failed": "Delivery attempt failed",
        "cancelled": "Shipment cancelled",
        "returned": "Shipment returned",
    }

    @staticmethod
    def _get_active_assignment(shipment):
        """Retrieve and lock the ongoing assignment."""

        return (
            DeliveryAssignment.objects
            .select_for_update()
            .filter(
                shipment=shipment,
                is_active=True,
                is_deleted=False,
                status__in=(
                    DeliveryAssignmentService.ACTIVE_STATUSES
                ),
            )
            .first()
        )

    @staticmethod
    def _synchronize_order(actor, shipment, new_status):
        """Synchronize supported order status transitions."""

        order = shipment.order

        status = Order.OrderStatus

        if new_status == "packed":

            if order.status == status.CONFIRMED:
                OrderService.update_order_status(
                    actor=actor,
                    order_id=order.id,
                    new_status=status.PROCESSING,
                    notes="Order preparation started.",
                )

                order.refresh_from_db()

            target = status.PACKED

        elif new_status == "picked_up":
            target = status.SHIPPED

        elif new_status == "out_for_delivery":
            target = status.OUT_FOR_DELIVERY

        elif new_status == "delivered":
            target = status.DELIVERED

        else:
            return

        if order.status == target:
            return

        OrderService.update_order_status(
            actor=actor,
            order_id=order.id,
            new_status=target,
            notes="Updated by shipping management.",
        )

        order.refresh_from_db()

    @staticmethod
    @transaction.atomic
    def update_shipment_status(
        actor,
        shipment_id,
        new_status,
        reason="",
    ):
        """Update a shipment using validated transitions."""

        validate_administrator(actor)

        shipment = (
            DeliveryAssignmentService._lock_shipment(
                shipment_id
            )
        )

        order = shipment.order

        if shipment.status == new_status:
            return shipment

        validate_shipment_status_transition(
            shipment.status,
            new_status,
        )

        status = Shipment.ShipmentStatus

        if new_status not in (
            DeliveryStatusService.STATUS_EVENTS
        ):
            raise ValidationError(
                "Use the dedicated assignment service "
                "for partner allocation."
            )

        if new_status == status.RETURNED:
            raise ValidationError(
                "Returns require a dedicated "
                "return and inventory reconciliation service."
            )

        if new_status == status.CANCELLED:

            if order.status != Order.OrderStatus.CANCELLED:
                raise ValidationError(
                    "Cancel the order through the "
                    "order cancellation service first."
                )

        elif order.status in (
            Order.OrderStatus.CANCELLED,
            Order.OrderStatus.RETURNED,
            Order.OrderStatus.DELIVERED,
        ):
            raise ValidationError(
                "Order is no longer eligible "
                "for delivery updates."
            )

        if new_status != status.CANCELLED:
            if (
                order.payment_method != Order.PaymentMethod.COD
                and order.payment_status
                != Order.PaymentStatus.PAID
            ):
                raise ValidationError(
                    "Online payment must be completed "
                    "before delivery."
                )

        assignment = (
            DeliveryStatusService._get_active_assignment(
                shipment
            )
        )

        if new_status != status.CANCELLED:

            if not assignment:
                raise ValidationError(
                    "An active delivery assignment is required."
                )

            if (
                assignment.delivery_partner_id
                != shipment.delivery_partner_id
            ):
                raise ValidationError(
                    "Delivery partner assignment mismatch."
                )

            if assignment.status not in (
                DeliveryAssignment.AssignmentStatus.ACCEPTED,
                DeliveryAssignment.AssignmentStatus.IN_PROGRESS,
            ):
                raise ValidationError(
                    "Delivery assignment must be accepted."
                )

        previous_status = shipment.status
        now = timezone.now()

        if new_status == status.PACKED:

            shipment.packed_at = now

        elif new_status == status.PICKED_UP:

            shipment.picked_up_at = now
            shipment.shipped_at = now

            if assignment.status == (
                DeliveryAssignment.AssignmentStatus.ACCEPTED
            ):
                assignment.status = (
                    DeliveryAssignment.AssignmentStatus.IN_PROGRESS
                )

                assignment.started_at = now

                assignment.save(
                    update_fields=[
                        "status",
                        "started_at",
                        "updated_at",
                    ]
                )

        elif new_status == status.IN_TRANSIT:

            if order.status != Order.OrderStatus.SHIPPED:
                raise ValidationError(
                    "Order must be shipped before transit."
                )

        elif new_status == status.OUT_FOR_DELIVERY:

            attempts = shipment.delivery_attempts + 1

            validate_delivery_attempts(attempts)

            shipment.delivery_attempts = attempts
            shipment.out_for_delivery_at = now
            shipment.failure_reason = ""

        elif new_status == status.DELIVERED:

            if assignment.status != (
                DeliveryAssignment.AssignmentStatus.IN_PROGRESS
            ):
                raise ValidationError(
                    "Delivery assignment must be in progress."
                )

            shipment.delivered_at = now
            shipment.failure_reason = ""

        elif new_status == status.FAILED:

            shipment.failure_reason = validate_reason(reason)

        elif new_status == status.CANCELLED:

            reason = validate_reason(reason)

            shipment.cancelled_at = now

            if assignment:

                assignment.status = (
                    DeliveryAssignment.AssignmentStatus.CANCELLED
                )

                assignment.cancelled_at = now
                assignment.cancellation_reason = reason

                assignment.save(
                    update_fields=[
                        "status",
                        "cancelled_at",
                        "cancellation_reason",
                        "updated_at",
                    ]
                )

        shipment.status = new_status

        shipment.full_clean()
        shipment.save()

        DeliveryStatusService._synchronize_order(
            actor=actor,
            shipment=shipment,
            new_status=new_status,
        )

        if new_status == status.DELIVERED:

            assignment.status = (
                DeliveryAssignment.AssignmentStatus.COMPLETED
            )

            assignment.completed_at = now

            assignment.save(
                update_fields=[
                    "status",
                    "completed_at",
                    "updated_at",
                ]
            )

        ShipmentTrackingEvent.objects.create(
            shipment=shipment,
            event_type=(
                DeliveryStatusService.STATUS_EVENTS[new_status]
            ),
            previous_status=previous_status,
            current_status=new_status,
            event_source=(
                ShipmentTrackingEvent.EventSource.ADMIN
            ),
            title=(
                DeliveryStatusService.STATUS_TITLES[new_status]
            ),
            description=(
                DeliveryStatusService.STATUS_TITLES[new_status]
            ),
            event_timestamp=now,
            recorded_by=actor,
            is_customer_visible=True,
        )

        return shipment

    @staticmethod
    def mark_packed(actor, shipment_id):
        """Mark a shipment as packed."""

        return DeliveryStatusService.update_shipment_status(
            actor,
            shipment_id,
            Shipment.ShipmentStatus.PACKED,
        )

    @staticmethod
    def mark_picked_up(actor, shipment_id):
        """Mark a shipment as collected."""

        return DeliveryStatusService.update_shipment_status(
            actor,
            shipment_id,
            Shipment.ShipmentStatus.PICKED_UP,
        )

    @staticmethod
    def mark_in_transit(actor, shipment_id):
        """Mark a shipment as in transit."""

        return DeliveryStatusService.update_shipment_status(
            actor,
            shipment_id,
            Shipment.ShipmentStatus.IN_TRANSIT,
        )

    @staticmethod
    def mark_out_for_delivery(actor, shipment_id):
        """Start a delivery attempt."""

        return DeliveryStatusService.update_shipment_status(
            actor,
            shipment_id,
            Shipment.ShipmentStatus.OUT_FOR_DELIVERY,
        )

    @staticmethod
    def mark_delivered(actor, shipment_id):
        """Complete shipment delivery."""

        return DeliveryStatusService.update_shipment_status(
            actor,
            shipment_id,
            Shipment.ShipmentStatus.DELIVERED,
        )

    @staticmethod
    def mark_failed(actor, shipment_id, reason):
        """Record a failed delivery attempt."""

        return DeliveryStatusService.update_shipment_status(
            actor,
            shipment_id,
            Shipment.ShipmentStatus.FAILED,
            reason=reason,
        )

    @staticmethod
    def cancel_shipment(actor, shipment_id, reason):
        """Cancel a shipment after order cancellation."""

        return DeliveryStatusService.update_shipment_status(
            actor,
            shipment_id,
            Shipment.ShipmentStatus.CANCELLED,
            reason=reason,
        )
