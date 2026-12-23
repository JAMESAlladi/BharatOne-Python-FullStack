
"""
Order and shipment cancellation synchronization.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.orders.models import Order

from apps.shipping.models import (
    Shipment,
    ShipmentTrackingEvent,
    DeliveryAssignment,
)


class ShipmentCancellationService:

    CANCELLABLE_STATUSES = {
        "pending",
        "assigned",
        "packed",
    }

    @classmethod
    @transaction.atomic
    def synchronize_cancelled_order(
        cls,
        order_id,
        reason="Order cancelled",
    ):

        if not isinstance(reason, str):
            raise ValidationError(
                "Cancellation reason must be text."
            )

        reason = reason.strip()

        if not reason or len(reason) > 1000:
            raise ValidationError(
                "Invalid cancellation reason."
            )

        try:
            order = (
                Order.objects.select_for_update()
                .get(
                    id=order_id,
                    is_active=True,
                    is_deleted=False,
                )
            )

        except Order.DoesNotExist:
            raise ValidationError(
                "Order not found."
            )

        if order.status != "cancelled":
            raise ValidationError(
                "Order must be cancelled first."
            )

        shipment = (
            Shipment.objects.select_for_update()
            .filter(order=order)
            .first()
        )

        if shipment is None:
            return {
                "order_id": str(order.id),
                "shipment_id": None,
                "status": "no_shipment",
                "changed": False,
            }

        if not shipment.is_active or shipment.is_deleted:
            raise ValidationError(
                "Inactive shipment requires manual review."
            )

        if shipment.status == "cancelled":
            return {
                "order_id": str(order.id),
                "shipment_id": str(shipment.id),
                "status": "cancelled",
                "changed": False,
            }

        if shipment.status not in cls.CANCELLABLE_STATUSES:
            raise ValidationError(
                "Shipment cannot be cancelled at its "
                "current delivery stage."
            )

        assignments = list(
            DeliveryAssignment.objects
            .select_for_update()
            .filter(
                shipment=shipment,
                status__in=[
                    "assigned",
                    "accepted",
                    "in_progress",
                ],
            )
            .order_by("id")
        )

        for assignment in assignments:

            if (
                not assignment.is_active
                or assignment.is_deleted
                or assignment.status == "in_progress"
            ):
                raise ValidationError(
                    "Delivery assignment requires "
                    "manual review."
                )

        now = timezone.now()

        for assignment in assignments:

            assignment.status = "cancelled"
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

        previous_status = shipment.status

        shipment.status = "cancelled"
        shipment.cancelled_at = now

        shipment.save(
            update_fields=[
                "status",
                "cancelled_at",
                "updated_at",
            ]
        )

        ShipmentTrackingEvent.objects.create(
            shipment=shipment,
            event_type="cancelled",
            previous_status=previous_status,
            current_status="cancelled",
            event_source="system",
            title="Shipment cancelled",
            description=(
                "Shipment cancelled because the "
                "associated order was cancelled."
            ),
            event_timestamp=now,
            is_customer_visible=True,
            metadata={
                "source": "order_cancellation",
            },
        )

        return {
            "order_id": str(order.id),
            "shipment_id": str(shipment.id),
            "previous_status": previous_status,
            "status": "cancelled",
            "cancelled_assignments": len(assignments),
            "changed": True,
        }
