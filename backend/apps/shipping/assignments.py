"""
Delivery assignment services for BharatOne Shipping.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.orders.models import Order

from .models import (
    Shipment,
    DeliveryPartner,
    DeliveryAssignment,
    ShipmentTrackingEvent,
)

from .validators import (
    validate_administrator,
    validate_delivery_partner,
    validate_order_for_shipping,
    validate_assignment_status_transition,
    validate_shipment_status_transition,
    validate_reason,
)


class DeliveryAssignmentService:
    """Manage delivery partner assignments."""

    ACTIVE_STATUSES = (
        DeliveryAssignment.AssignmentStatus.ASSIGNED,
        DeliveryAssignment.AssignmentStatus.ACCEPTED,
        DeliveryAssignment.AssignmentStatus.IN_PROGRESS,
    )

    @staticmethod
    def _lock_shipment(shipment_id):
        """Lock the order before locking its shipment."""

        order_id = Shipment.objects.filter(
            id=shipment_id
        ).values_list(
            "order_id", flat=True
        ).first()

        if not order_id:
            raise ValidationError("Shipment not found.")

        order = Order.objects.select_for_update().filter(
            id=order_id,
            is_active=True,
            is_deleted=False,
        ).first()

        if not order:
            raise ValidationError("Order not found.")

        shipment = Shipment.objects.select_for_update().filter(
            id=shipment_id,
            order=order,
            is_active=True,
            is_deleted=False,
        ).first()

        if not shipment:
            raise ValidationError("Shipment not found.")

        shipment.order = order

        return shipment

    @staticmethod
    def _record_tracking_event(
        shipment,
        actor,
        event_type,
        previous_status,
        title,
        description="",
    ):
        """Record an assignment-related tracking event."""

        return ShipmentTrackingEvent.objects.create(
            shipment=shipment,
            event_type=event_type,
            previous_status=previous_status,
            current_status=shipment.status,
            event_source=(
                ShipmentTrackingEvent.EventSource.ADMIN
            ),
            title=title,
            description=description,
            recorded_by=actor,
            is_customer_visible=True,
        )

    @staticmethod
    def get_assignments(actor, shipment_id):
        """Return delivery assignment history."""

        validate_administrator(actor)

        return DeliveryAssignment.objects.filter(
            shipment_id=shipment_id,
            shipment__is_active=True,
            shipment__is_deleted=False,
            is_active=True,
            is_deleted=False,
        ).select_related(
            "shipment",
            "delivery_partner",
            "assigned_by",
        ).order_by("-assigned_at", "-id")

    @staticmethod
    @transaction.atomic
    def assign_delivery_partner(
        actor,
        shipment_id,
        partner_id,
        agent_name="",
        agent_phone="",
        vehicle_number="",
        notes="",
    ):
        """Assign a delivery partner to a shipment."""

        validate_administrator(actor)

        shipment = (
            DeliveryAssignmentService._lock_shipment(
                shipment_id
            )
        )

        validate_order_for_shipping(shipment.order)

        existing_assignment = (
            DeliveryAssignment.objects.select_for_update()
            .filter(
                shipment=shipment,
                status__in=(
                    DeliveryAssignmentService.ACTIVE_STATUSES
                ),
            )
            .first()
        )

        if existing_assignment:
            raise ValidationError(
                "Shipment already has an ongoing assignment."
            )

        validate_shipment_status_transition(
            shipment.status,
            Shipment.ShipmentStatus.ASSIGNED,
        )

        partner = (
            DeliveryPartner.objects.select_for_update()
            .filter(id=partner_id)
            .first()
        )

        validate_delivery_partner(
            partner=partner,
            shipping_type=shipment.shipping_type,
            payment_method=shipment.order.payment_method,
        )

        assignment = DeliveryAssignment(
            shipment=shipment,
            delivery_partner=partner,
            assigned_by=actor,
            agent_name=agent_name,
            agent_phone=agent_phone,
            vehicle_number=vehicle_number,
            notes=notes,
            status=(
                DeliveryAssignment.AssignmentStatus.ASSIGNED
            ),
        )

        assignment.full_clean()
        assignment.save()

        previous_status = shipment.status

        shipment.delivery_partner = partner
        shipment.status = Shipment.ShipmentStatus.ASSIGNED
        shipment.assigned_at = timezone.now()

        shipment.save(
            update_fields=[
                "delivery_partner",
                "status",
                "assigned_at",
                "updated_at",
            ]
        )

        DeliveryAssignmentService._record_tracking_event(
            shipment=shipment,
            actor=actor,
            event_type=(
                ShipmentTrackingEvent.EventType.ASSIGNED
            ),
            previous_status=previous_status,
            title="Delivery partner assigned",
            description=(
                "A delivery partner has been allocated "
                "to your shipment."
            ),
        )

        return assignment

    @staticmethod
    @transaction.atomic
    def update_assignment_status(
        actor,
        assignment_id,
        new_status,
        reason="",
    ):
        """Update an assignment using valid transitions."""

        validate_administrator(actor)

        shipment_id = DeliveryAssignment.objects.filter(
            id=assignment_id
        ).values_list(
            "shipment_id", flat=True
        ).first()

        if not shipment_id:
            raise ValidationError(
                "Delivery assignment not found."
            )

        shipment = (
            DeliveryAssignmentService._lock_shipment(
                shipment_id
            )
        )

        assignment = (
            DeliveryAssignment.objects.select_for_update()
            .filter(
                id=assignment_id,
                shipment=shipment,
                is_active=True,
                is_deleted=False,
            )
            .first()
        )

        if not assignment:
            raise ValidationError(
                "Delivery assignment not found."
            )

        if assignment.status == new_status:
            return assignment

        validate_assignment_status_transition(
            assignment.status,
            new_status,
        )

        status = DeliveryAssignment.AssignmentStatus
        now = timezone.now()

        if new_status == status.ACCEPTED:
            validate_order_for_shipping(shipment.order)

            if shipment.status != Shipment.ShipmentStatus.ASSIGNED:
                raise ValidationError(
                    "Shipment is not awaiting acceptance."
                )

            validate_delivery_partner(
                partner=assignment.delivery_partner,
                shipping_type=shipment.shipping_type,
                payment_method=shipment.order.payment_method,
            )

            assignment.accepted_at = now

        elif new_status == status.IN_PROGRESS:
            if shipment.order.status == Order.OrderStatus.CANCELLED:
                raise ValidationError(
                    "Order has been cancelled."
                )

            if shipment.status not in (
                Shipment.ShipmentStatus.PACKED,
                Shipment.ShipmentStatus.PICKED_UP,
                Shipment.ShipmentStatus.IN_TRANSIT,
                Shipment.ShipmentStatus.OUT_FOR_DELIVERY,
            ):
                raise ValidationError(
                    "Shipment is not ready for delivery."
                )

            assignment.started_at = now

        elif new_status == status.COMPLETED:
            if not shipment.is_delivered:
                raise ValidationError(
                    "Shipment must be delivered before "
                    "completing the assignment."
                )

            assignment.completed_at = now

        elif new_status in (
            status.REJECTED,
            status.CANCELLED,
        ):
            reason = validate_reason(reason)

            validate_shipment_status_transition(
                shipment.status,
                Shipment.ShipmentStatus.PENDING,
            )

            if new_status == status.REJECTED:
                assignment.rejection_reason = reason

            else:
                assignment.cancellation_reason = reason
                assignment.cancelled_at = now

            previous_status = shipment.status

            shipment.status = Shipment.ShipmentStatus.PENDING
            shipment.delivery_partner = None
            shipment.assigned_at = None

            shipment.save(
                update_fields=[
                    "status",
                    "delivery_partner",
                    "assigned_at",
                    "updated_at",
                ]
            )

            DeliveryAssignmentService._record_tracking_event(
                shipment=shipment,
                actor=actor,
                event_type=(
                    ShipmentTrackingEvent.EventType.DELAYED
                ),
                previous_status=previous_status,
                title="Delivery assignment updated",
                description=(
                    "A new delivery partner will be assigned."
                ),
            )

        assignment.status = new_status

        assignment.full_clean()
        assignment.save()

        return assignment

    @staticmethod
    def accept_assignment(actor, assignment_id):
        """Accept a delivery assignment."""

        return (
            DeliveryAssignmentService.update_assignment_status(
                actor,
                assignment_id,
                DeliveryAssignment.AssignmentStatus.ACCEPTED,
            )
        )

    @staticmethod
    def reject_assignment(actor, assignment_id, reason):
        """Reject a delivery assignment."""

        return (
            DeliveryAssignmentService.update_assignment_status(
                actor,
                assignment_id,
                DeliveryAssignment.AssignmentStatus.REJECTED,
                reason=reason,
            )
        )

    @staticmethod
    def start_assignment(actor, assignment_id):
        """Start delivery operations."""

        return (
            DeliveryAssignmentService.update_assignment_status(
                actor,
                assignment_id,
                DeliveryAssignment.AssignmentStatus.IN_PROGRESS,
            )
        )

    @staticmethod
    def complete_assignment(actor, assignment_id):
        """Complete a delivered shipment assignment."""

        return (
            DeliveryAssignmentService.update_assignment_status(
                actor,
                assignment_id,
                DeliveryAssignment.AssignmentStatus.COMPLETED,
            )
        )

    @staticmethod
    def cancel_assignment(actor, assignment_id, reason):
        """Cancel a delivery assignment."""

        return (
            DeliveryAssignmentService.update_assignment_status(
                actor,
                assignment_id,
                DeliveryAssignment.AssignmentStatus.CANCELLED,
                reason=reason,
            )
        )
