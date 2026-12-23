
"""
Simulated Cash on Delivery collection for BharatOne.

Development and demonstration use only.
"""

import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction

from apps.orders.models import Order
from apps.payments.models import PaymentTransaction

from .events import IntegrationEventService
from .audit import TransactionAuditService

from .validators import (
    validate_administrator,
    validate_order,
    validate_amount,
)


class CODPaymentService:
    """
    Record simulated COD collection for delivered orders.
    """

    @classmethod
    @transaction.atomic
    def collect_payment(
        cls,
        actor,
        order_id,
        collected_amount,
    ):
        validate_administrator(actor)

        if not settings.DEBUG:
            raise ValidationError(
                "Simulated COD collection is available "
                "only in development mode."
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

        validate_order(order)

        if order.payment_method != "cod":
            raise ValidationError(
                "Order does not use Cash on Delivery."
            )

        if order.status != "delivered":
            raise ValidationError(
                "COD collection requires a delivered order."
            )

        collected_amount = validate_amount(
            collected_amount,
            allow_zero=False,
        )

        expected_amount = validate_amount(
            order.total_amount,
            allow_zero=False,
        )

        if collected_amount != expected_amount:
            raise ValidationError(
                "Collected amount does not match order total."
            )

        if PaymentTransaction.objects.filter(
            order=order
        ).exists():
            raise ValidationError(
                "Gateway payment records require manual review."
            )

        # Generate a stable key for this order.
        idempotency_key = uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"bharatone:simulated-cod:{order.id}",
        )

        event = IntegrationEventService.create_event(
            order=order,
            event_type="cod_payment_collected",
            source_module="payments",
            target_module="orders",
            idempotency_key=idempotency_key,
            payload={
                "amount": str(collected_amount),
                "currency": order.currency,
                "payment_method": "cod",
                "simulation": True,
            },
            max_retries=0,
        )

        if event.status == "completed":

            if order.payment_status != "paid":
                raise ValidationError(
                    "COD records require manual reconciliation."
                )

            return event.result

        if order.payment_status != "pending":
            raise ValidationError(
                "Order payment status does not permit collection."
            )

        event = IntegrationEventService.start_event(
            event.id
        )

        previous_status = order.payment_status

        order.payment_status = Order.PaymentStatus.PAID

        order.save(
            update_fields=[
                "payment_status",
                "updated_at",
            ]
        )

        result = {
            "order_id": str(order.id),
            "order_number": order.order_number,
            "payment_method": "cod",
            "payment_status": "paid",
            "collected_amount": str(collected_amount),
            "currency": order.currency,
            "simulation": True,
        }

        TransactionAuditService.create_log(
            order=order,
            module="payments",
            action="update",
            outcome="success",
            entity_type="Order",
            entity_id=order.id,
            actor=actor,
            integration_event=event,
            previous_state={
                "payment_status": previous_status,
            },
            new_state={
                "payment_status": "paid",
            },
            metadata={
                "amount": str(collected_amount),
                "currency": order.currency,
                "payment_method": "cod",
                "simulation": True,
            },
        )

        IntegrationEventService.complete_event(
            event_id=event.id,
            result=result,
        )

        return result
