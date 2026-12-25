"""
Transactional inventory reservation service
for BharatOne Order Management.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.integrations.cancellation import ShipmentCancellationService
from apps.products.models import Inventory

from .models import (
    Order,
    InventoryReservation,
)

from .services import OrderService

from .validators import (
    validate_customer,
    validate_order_ownership,
    validate_order_cancellation,
    validate_status_transition,
)


class InventoryReservationService:
    """
    Manage inventory reservations and stock allocation.
    """

    @staticmethod
    def _lock_order(order_id):

        try:
            return Order.objects.select_for_update().get(
                id=order_id,
                is_active=True,
                is_deleted=False,
            )

        except Order.DoesNotExist:
            raise ValidationError("Order not found.")

    @staticmethod
    def _lock_inventories(inventory_ids):

        inventories = (
            Inventory.objects.select_for_update()
            .filter(id__in=inventory_ids)
            .order_by("id")
        )

        return {
            inventory.id: inventory
            for inventory in inventories
        }

    @staticmethod
    @transaction.atomic
    def reserve_order(order):

        order = (
            InventoryReservationService._lock_order(
                order.id
            )
        )

        if order.status != Order.OrderStatus.PENDING:
            raise ValidationError(
                "Only pending orders can reserve stock."
            )

        if order.inventory_reservations.exists():
            raise ValidationError(
                "Inventory is already reserved for this order."
            )

        items = list(
            order.items.filter(
                is_active=True,
                is_deleted=False,
            )
        )

        if not items:
            raise ValidationError(
                "Cannot reserve inventory for an empty order."
            )

        product_ids = [
            item.product_id for item in items
        ]

        inventories = list(
            Inventory.objects.select_for_update()
            .filter(product_id__in=product_ids)
            .order_by("id")
        )

        inventory_map = {
            inventory.product_id: inventory
            for inventory in inventories
        }

        reservations = []

        for item in items:

            inventory = inventory_map.get(
                item.product_id
            )

            if (
                inventory is None
                or not inventory.is_active
                or inventory.is_deleted
            ):
                raise ValidationError(
                    f"Inventory unavailable for "
                    f"{item.product_name}."
                )

            available_stock = (
                inventory.quantity
                - inventory.reserved_quantity
            )

            if available_stock < item.quantity:
                raise ValidationError(
                    f"Insufficient stock for "
                    f"{item.product_name}."
                )

            inventory.reserved_quantity += (
                item.quantity
            )

            inventory.save(
                update_fields=[
                    "reserved_quantity",
                    "updated_at",
                ]
            )

            reservation = (
                InventoryReservation.objects.create(
                    order=order,
                    order_item=item,
                    inventory=inventory,
                    quantity=item.quantity,
                )
            )

            reservations.append(reservation)

        return reservations

    @staticmethod
    @transaction.atomic
    def confirm_order(actor, order_id):

        if not (
            actor
            and actor.is_authenticated
            and actor.is_active
            and actor.is_superuser
        ):
            raise ValidationError(
                "Only authorized administrators "
                "can confirm orders."
            )

        order = (
            InventoryReservationService._lock_order(
                order_id
            )
        )

        if (
            order.payment_method != Order.PaymentMethod.COD
            and order.payment_status != Order.PaymentStatus.PAID
        ):
            raise ValidationError(
                "Online payment must be completed "
                "before confirming the order."
            )

        if order.status == Order.OrderStatus.CONFIRMED:
            return order

        validate_status_transition(
            order.status,
            Order.OrderStatus.CONFIRMED,
        )

        reservations = list(
            order.inventory_reservations
            .select_for_update()
            .order_by("inventory_id")
        )

        if not reservations:
            raise ValidationError(
                "No inventory reservations found."
            )

        inventory_map = (
            InventoryReservationService
            ._lock_inventories(
                [
                    reservation.inventory_id
                    for reservation in reservations
                ]
            )
        )

        now = timezone.now()

        for reservation in reservations:

            if not reservation.is_reserved:
                raise ValidationError(
                    "Invalid reservation status."
                )

            if reservation.expires_at <= now:
                raise ValidationError(
                    "Inventory reservation has expired."
                )

            inventory = inventory_map[
                reservation.inventory_id
            ]

            if (
                inventory.reserved_quantity
                < reservation.quantity
                or inventory.quantity
                < reservation.quantity
            ):
                raise ValidationError(
                    "Inventory quantities are inconsistent."
                )

            inventory.quantity -= (
                reservation.quantity
            )

            inventory.reserved_quantity -= (
                reservation.quantity
            )

            inventory.save(
                update_fields=[
                    "quantity",
                    "reserved_quantity",
                    "updated_at",
                ]
            )

            reservation.status = (
                InventoryReservation
                .ReservationStatus.CONFIRMED
            )

            reservation.confirmed_at = now

            reservation.save(
                update_fields=[
                    "status",
                    "confirmed_at",
                    "updated_at",
                ]
            )

        previous_status = order.status

        order.status = Order.OrderStatus.CONFIRMED
        order.confirmed_at = now

        order.save(
            update_fields=[
                "status",
                "confirmed_at",
                "updated_at",
            ]
        )

        OrderService._record_status_history(
            order=order,
            previous_status=previous_status,
            new_status=order.status,
            changed_by=actor,
            notes="Order confirmed successfully.",
        )

        return order

    @staticmethod
    def _release_reservations(
        order,
        reason,
        expired=False,
    ):

        reservations = list(
            order.inventory_reservations
            .select_for_update()
            .order_by("inventory_id")
        )

        inventory_map = (
            InventoryReservationService
            ._lock_inventories(
                [
                    reservation.inventory_id
                    for reservation in reservations
                ]
            )
        )

        now = timezone.now()

        released_count = 0

        for reservation in reservations:

            if reservation.is_released:
                continue

            inventory = inventory_map[
                reservation.inventory_id
            ]

            if reservation.is_reserved:

                if (
                    inventory.reserved_quantity
                    < reservation.quantity
                ):
                    raise ValidationError(
                        "Reserved inventory is inconsistent."
                    )

                inventory.reserved_quantity -= (
                    reservation.quantity
                )

            elif reservation.is_confirmed:

                if expired:
                    raise ValidationError(
                        "Confirmed reservations cannot expire."
                    )

                inventory.quantity += (
                    reservation.quantity
                )

            else:
                raise ValidationError(
                    "Unknown reservation status."
                )

            inventory.save(
                update_fields=[
                    "quantity",
                    "reserved_quantity",
                    "updated_at",
                ]
            )

            reservation.status = (
                InventoryReservation
                .ReservationStatus.EXPIRED
                if expired
                else InventoryReservation
                .ReservationStatus.RELEASED
            )

            reservation.released_at = now
            reservation.release_reason = reason[:500]

            reservation.save(
                update_fields=[
                    "status",
                    "released_at",
                    "release_reason",
                    "updated_at",
                ]
            )

            released_count += 1

        return released_count

    @staticmethod
    @transaction.atomic
    def cancel_order(user, order_id, reason):

        validate_customer(user)

        order = (
            InventoryReservationService._lock_order(
                order_id
            )
        )

        validate_order_ownership(user, order)

        if order.is_cancelled:
            return order

        validate_order_cancellation(order, reason)

        if order.payment_status in (
            Order.PaymentStatus.PAID,
            Order.PaymentStatus.PARTIALLY_REFUNDED,
        ):
            raise ValidationError(
                "Paid orders require the refund workflow."
            )

        previous_status = order.status

        InventoryReservationService._release_reservations(
            order=order,
            reason=reason,
        )

        order.status = Order.OrderStatus.CANCELLED
        order.cancellation_reason = reason
        order.cancelled_at = timezone.now()

        order.save(
            update_fields=[
                "status",
                "cancellation_reason",
                "cancelled_at",
                "updated_at",
            ]
        )

        OrderService._record_status_history(
            order=order,
            previous_status=previous_status,
            new_status=order.status,
            changed_by=user,
            notes="Order cancelled by customer.",
        )

        # Any failure rolls back the order, history and stock release
        # with the shipment cancellation in the same transaction.
        ShipmentCancellationService.synchronize_cancelled_order(
            order_id=order.id,
            reason=reason,
        )

        return order

    @staticmethod
    @transaction.atomic
    def expire_order(order_id):

        order = (
            InventoryReservationService._lock_order(
                order_id
            )
        )

        if order.status != Order.OrderStatus.PENDING:
            return False

        if order.payment_status != Order.PaymentStatus.PENDING:
            return False

        has_expired = (
            order.inventory_reservations.filter(
                status=(
                    InventoryReservation
                    .ReservationStatus.RESERVED
                ),
                expires_at__lte=timezone.now(),
            ).exists()
        )

        if not has_expired:
            return False

        reason = "Inventory reservation expired."

        InventoryReservationService._release_reservations(
            order=order,
            reason=reason,
            expired=True,
        )

        previous_status = order.status

        order.status = Order.OrderStatus.CANCELLED
        order.cancellation_reason = reason
        order.cancelled_at = timezone.now()

        order.save(
            update_fields=[
                "status",
                "cancellation_reason",
                "cancelled_at",
                "updated_at",
            ]
        )

        OrderService._record_status_history(
            order=order,
            previous_status=previous_status,
            new_status=order.status,
            notes=reason,
        )

        # Any failure rolls back the order, history and stock release
        # with the shipment cancellation in the same transaction.
        ShipmentCancellationService.synchronize_cancelled_order(
            order_id=order.id,
            reason=reason,
        )

        return True

    @staticmethod
    def expire_reservations():

        order_ids = list(
            InventoryReservation.objects.filter(
                status=(
                    InventoryReservation
                    .ReservationStatus.RESERVED
                ),
                expires_at__lte=timezone.now(),
                order__status=Order.OrderStatus.PENDING,
            ).values_list(
                "order_id",
                flat=True,
            ).distinct()
        )

        expired_orders = 0

        for order_id in order_ids:

            if InventoryReservationService.expire_order(
                order_id
            ):
                expired_orders += 1

        return expired_orders
