
"""
Payment and inventory reconciliation for BharatOne.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError

from apps.orders.models import Order, InventoryReservation
from apps.payments.models import PaymentTransaction

from .models import IntegrationEvent

from .validators import (
    validate_administrator,
    validate_order,
    validate_amount,
)


class PaymentReconciliationService:
    """
    Detect inconsistencies between orders,
    payments and inventory reservations.

    This service does not modify financial records.
    """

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
            raise ValidationError("Order not found.")

        return validate_order(order)

    @classmethod
    def reconcile_order(cls, actor, order_id):
        order = cls.get_order(actor, order_id)

        issues = []
        observations = []

        payments = list(
            PaymentTransaction.objects.filter(
                order=order,
                is_active=True,
                is_deleted=False,
            )
        )

        payment = payments[0] if payments else None

        order_amount = validate_amount(
            order.total_amount
        )

        payment_amount = Decimal("0.00")
        refunded_amount = Decimal("0.00")

        if len(payments) > 1:
            issues.append(
                "DUPLICATE_PAYMENT_TRANSACTIONS"
            )

        if payment is None:

            if order.payment_method == "cod":
                observations.append(
                    "COD_ORDER_WITHOUT_GATEWAY_PAYMENT"
                )

            else:
                issues.append(
                    "PAYMENT_TRANSACTION_MISSING"
                )

            if order.payment_status in {
                "paid",
                "refunded",
                "partially_refunded",
            }:
                cod_evidence = False

                if (
                    order.payment_method == "cod"
                    and order.payment_status == "paid"
                    and order.status == "delivered"
                ):
                    events = IntegrationEvent.objects.filter(
                        order=order,
                        event_type="cod_payment_collected",
                        status="completed",
                        is_active=True,
                        is_deleted=False,
                    )

                    for event in events:
                        result = event.result

                        if not isinstance(result, dict):
                            continue

                        try:
                            amount = validate_amount(
                                result.get("collected_amount"),
                                allow_zero=False,
                            )
                        except ValidationError:
                            continue

                        if (
                            result.get("simulation") is True
                            and result.get("order_id") == str(order.id)
                            and result.get("payment_method") == "cod"
                            and result.get("payment_status") == "paid"
                            and result.get("currency") == order.currency
                            and amount == order_amount
                        ):
                            cod_evidence = True
                            break

                if cod_evidence:
                    observations.append(
                        "SIMULATED_COD_COLLECTION_RECORDED"
                    )
                else:
                    issues.append(
                        "PAYMENT_EVIDENCE_REQUIRES_REVIEW"
                    )

        else:
            payment_amount = validate_amount(
                payment.amount
            )

            refunded_amount = validate_amount(
                payment.refunded_amount
            )

            if payment_amount != order_amount:
                issues.append(
                    "PAYMENT_AMOUNT_MISMATCH"
                )

            if payment.currency != order.currency:
                issues.append(
                    "PAYMENT_CURRENCY_MISMATCH"
                )

            if refunded_amount > payment_amount:
                issues.append(
                    "REFUND_EXCEEDS_PAYMENT"
                )

            if (
                payment.status == "captured"
                and order.payment_status != "paid"
            ):
                issues.append(
                    "CAPTURED_PAYMENT_ORDER_NOT_PAID"
                )

            if (
                payment.status == "refunded"
                and order.payment_status != "refunded"
            ):
                issues.append(
                    "REFUNDED_PAYMENT_ORDER_MISMATCH"
                )

            if (
                payment.status == "partially_refunded"
                and order.payment_status
                != "partially_refunded"
            ):
                issues.append(
                    "PARTIAL_REFUND_ORDER_MISMATCH"
                )

            if (
                order.payment_status == "paid"
                and payment.status != "captured"
            ):
                issues.append(
                    "PAID_ORDER_PAYMENT_NOT_CAPTURED"
                )

        reservations = list(
            InventoryReservation.objects.filter(
                order=order,
                is_active=True,
                is_deleted=False,
            )
        )

        items = list(
            order.items.filter(
                is_active=True,
                is_deleted=False,
            )
        )

        reserved_quantity = 0
        confirmed_quantity = 0
        released_quantity = 0
        expired_quantity = 0

        for reservation in reservations:

            if reservation.status == "reserved":
                reserved_quantity += reservation.quantity

            elif reservation.status == "confirmed":
                confirmed_quantity += reservation.quantity

            elif reservation.status == "released":
                released_quantity += reservation.quantity

            elif reservation.status == "expired":
                expired_quantity += reservation.quantity

        reservation_map = {
            reservation.order_item_id: reservation
            for reservation in reservations
        }

        for item in items:

            reservation = reservation_map.get(item.id)

            if reservation is None:
                issues.append(
                    "ORDER_ITEM_RESERVATION_MISSING"
                )
                continue

            if reservation.quantity != item.quantity:
                issues.append(
                    "RESERVATION_QUANTITY_MISMATCH"
                )

        if order.status == "cancelled":

            if reserved_quantity > 0:
                issues.append(
                    "CANCELLED_ORDER_HAS_RESERVED_STOCK"
                )

            if confirmed_quantity > 0:
                issues.append(
                    "CANCELLED_ORDER_HAS_CONFIRMED_STOCK"
                )

        if order.status in {
            "confirmed",
            "processing",
            "packed",
            "shipped",
            "out_for_delivery",
            "delivered",
        }:
            if reserved_quantity > 0:
                issues.append(
                    "ORDER_INVENTORY_NOT_CONFIRMED"
                )

            if confirmed_quantity != sum(
                item.quantity for item in items
            ):
                issues.append(
                    "CONFIRMED_INVENTORY_QUANTITY_MISMATCH"
                )

        if (
            order.status == "delivered"
            and order.payment_method == "cod"
            and order.payment_status == "pending"
        ):
            observations.append(
                "COD_COLLECTION_PENDING"
            )

        issues = sorted(set(issues))

        return {
            "order_id": str(order.id),
            "order_number": order.order_number,
            "order_status": order.status,
            "payment_method": order.payment_method,
            "order_payment_status": order.payment_status,
            "currency": order.currency,
            "order_amount": str(order_amount),
            "payment_id": (
                str(payment.id) if payment else None
            ),
            "payment_status": (
                payment.status if payment else None
            ),
            "payment_amount": str(payment_amount),
            "refunded_amount": str(refunded_amount),
            "inventory": {
                "reservation_count": len(reservations),
                "reserved_quantity": reserved_quantity,
                "confirmed_quantity": confirmed_quantity,
                "released_quantity": released_quantity,
                "expired_quantity": expired_quantity,
            },
            "issues": issues,
            "observations": observations,
            "issue_count": len(issues),
            "is_consistent": len(issues) == 0,
            "requires_manual_review": len(issues) > 0,
        }
