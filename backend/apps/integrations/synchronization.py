
"""
Order and shipment consistency checks for BharatOne.
"""

from django.core.exceptions import ValidationError

from apps.orders.models import Order
from apps.shipping.models import Shipment

from .validators import (
    validate_administrator,
    validate_order,
)


class OrderShipmentSyncService:
    """
    Validate consistency between commerce orders
    and shipment lifecycle records.
    """

    ALLOWED_ORDER_STATUSES = {
        "pending": {
            "confirmed",
            "processing",
            "packed",
        },
        "assigned": {
            "confirmed",
            "processing",
            "packed",
        },
        "packed": {
            "packed",
        },
        "picked_up": {
            "shipped",
        },
        "in_transit": {
            "shipped",
        },
        "out_for_delivery": {
            "out_for_delivery",
        },
        "delivered": {
            "delivered",
        },
        "failed": {
            "out_for_delivery",
        },
        "cancelled": {
            "cancelled",
        },
        "returned": {
            "returned",
        },
    }

    @staticmethod
    def get_order(actor, order_id):

        validate_administrator(actor)

        try:
            order = Order.objects.get(
                id=order_id,
                is_active=True,
                is_deleted=False,
            )

        except Order.DoesNotExist:
            raise ValidationError(
                "Order not found."
            )

        validate_order(order)

        return order

    @classmethod
    def check_consistency(cls, actor, order_id):

        order = cls.get_order(
            actor=actor,
            order_id=order_id,
        )

        shipment = Shipment.objects.filter(
            order=order,
            is_active=True,
            is_deleted=False,
        ).first()

        issues = []
        observations = []

        if shipment is None:

            if order.status in {
                "packed",
                "shipped",
                "out_for_delivery",
                "delivered",
                "returned",
            }:
                issues.append(
                    "SHIPMENT_RECORD_MISSING"
                )
            else:
                observations.append(
                    "SHIPMENT_NOT_CREATED"
                )

        else:

            allowed_statuses = (
                cls.ALLOWED_ORDER_STATUSES.get(
                    shipment.status,
                    set(),
                )
            )

            if order.status not in allowed_statuses:
                issues.append(
                    "ORDER_SHIPMENT_STATUS_MISMATCH"
                )

            if shipment.currency != order.currency:
                issues.append(
                    "SHIPMENT_CURRENCY_MISMATCH"
                )

            if (
                shipment.shipping_charge
                != order.shipping_charge
            ):
                issues.append(
                    "SHIPPING_CHARGE_MISMATCH"
                )

            if (
                shipment.shipping_address_snapshot
                != order.shipping_address_snapshot
            ):
                issues.append(
                    "SHIPPING_ADDRESS_MISMATCH"
                )

            if (
                order.status == "cancelled"
                and shipment.status != "cancelled"
            ):
                issues.append(
                    "CANCELLED_ORDER_HAS_ACTIVE_SHIPMENT"
                )

            if shipment.status == "delivered":

                if shipment.delivered_at is None:
                    issues.append(
                        "SHIPMENT_DELIVERY_TIMESTAMP_MISSING"
                    )

                if order.delivered_at is None:
                    issues.append(
                        "ORDER_DELIVERY_TIMESTAMP_MISSING"
                    )

            if shipment.is_delayed:
                observations.append(
                    "SHIPMENT_DELIVERY_DELAYED"
                )

        return {
            "order_id": str(order.id),
            "order_number": order.order_number,
            "order_status": order.status,
            "payment_status": order.payment_status,
            "shipment_id": (
                str(shipment.id)
                if shipment else None
            ),
            "tracking_number": (
                shipment.tracking_number
                if shipment else None
            ),
            "shipment_status": (
                shipment.status
                if shipment else None
            ),
            "currency": order.currency,
            "order_shipping_charge": str(
                order.shipping_charge
            ),
            "shipment_shipping_charge": (
                str(shipment.shipping_charge)
                if shipment else None
            ),
            "issues": sorted(set(issues)),
            "observations": sorted(set(observations)),
            "issue_count": len(set(issues)),
            "is_consistent": not issues,
            "requires_manual_review": bool(issues),
        }

    @classmethod
    def get_inconsistent_orders(cls, actor, limit=100):

        validate_administrator(actor)

        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or not 1 <= limit <= 100
        ):
            raise ValidationError(
                "Limit must be between 1 and 100."
            )

        orders = Order.objects.filter(
            is_active=True,
            is_deleted=False,
        ).order_by("-created_at", "-id")[:limit]

        results = []

        for order in orders:

            report = cls.check_consistency(
                actor=actor,
                order_id=order.id,
            )

            if not report["is_consistent"]:
                results.append(report)

        return {
            "scanned_orders": len(orders),
            "inconsistent_orders": len(results),
            "results": results,
        }
