"""
Administrator-controlled test-mode payment settlement.

No live payments or client-supplied capture evidence.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.orders.models import Order
from apps.orders.inventory import InventoryReservationService
from apps.integrations.audit import TransactionAuditService
from apps.integrations.validators import validate_administrator

from .models import (
    PaymentTransaction, PaymentWebhookEvent, PaymentAttempt,
)
from .verification import PaymentVerificationService
from .validators import validate_order_for_payment


class PaymentSettlementService:
    """Finalize independently verified test-mode payments."""

    @staticmethod
    def validate_access(actor):
        validate_administrator(actor)

        if not (
            settings.DEBUG
            and settings.RAZORPAY_ENABLED
            and settings.RAZORPAY_TEST_MODE
        ):
            raise ValidationError(
                "Test payment settlement is disabled."
            )

    @staticmethod
    def validate_relationship(payment, order):
        if not isinstance(payment.metadata, dict):
            raise ValidationError("Invalid payment metadata.")

        if (
            not payment.is_test_mode
            or payment.gateway != "razorpay"
            or payment.user_id != order.user_id
            or payment.order_id != order.id
            or not order.is_active
            or order.is_deleted
        ):
            raise ValidationError(
                "Payment and order relationship is invalid."
            )

        if (
            payment.amount != order.total_amount
            or payment.currency != order.currency
            or payment.payment_method != order.payment_method
            or payment.refunded_amount != 0
            or order.payment_method == "cod"
        ):
            raise ValidationError(
                "Payment requires manual reconciliation."
            )

    @staticmethod
    def validate_evidence(payment):
        if not isinstance(payment.metadata, dict):
            raise ValidationError("Invalid payment metadata.")

        if not (
            payment.gateway_order_id
            and payment.gateway_payment_id
        ):
            raise ValidationError(
                "Gateway identifiers are required."
            )

        webhook_verified = False

        if payment.metadata.get("webhook_capture_verified") is True:
            webhook_verified = PaymentWebhookEvent.objects.filter(
                payment=payment,
                gateway_order_id=payment.gateway_order_id,
                gateway_payment_id=payment.gateway_payment_id,
                signature_verified=True,
                status="processed",
                event_type__in=["payment.captured", "order.paid"],
                is_active=True,
                is_deleted=False,
            ).exists()

        if not (payment.signature_verified or webhook_verified):
            raise ValidationError(
                "Verified payment evidence is required."
            )

        evidence = payment.metadata.get("verified_gateway_payment")

        PaymentVerificationService.validate_gateway_payment(
            payment,
            evidence,
            payment.gateway_payment_id,
        )

    @staticmethod
    def synchronize_attempt(payment, evidence):
        attempts = list(
            payment.attempts.select_for_update().order_by("id")
        )

        if any(attempt.status == "success" for attempt in attempts):
            raise ValidationError(
                "Existing successful attempt requires reconciliation."
            )

        active = [
            attempt for attempt in attempts
            if attempt.is_active
            and not attempt.is_deleted
            and attempt.status in (
                "initiated", "pending", "authorized",
            )
        ]

        if len(active) > 1:
            raise ValidationError(
                "Multiple active payment attempts."
            )

        attempt = active[0] if active else None

        duplicates = PaymentAttempt.objects.filter(
            gateway_payment_id=payment.gateway_payment_id
        )

        if attempt:
            duplicates = duplicates.exclude(id=attempt.id)

        if duplicates.exists():
            raise ValidationError(
                "Gateway payment attempt requires reconciliation."
            )

        # A webhook can arrive without a local attempt.
        # Do not fabricate a historical attempt.
        if not attempt:
            return

        if (
            attempt.amount != payment.amount
            or attempt.currency != payment.currency
            or attempt.payment_method != payment.payment_method
            or (
                attempt.gateway_payment_id
                and attempt.gateway_payment_id
                != payment.gateway_payment_id
            )
        ):
            raise ValidationError(
                "Payment attempt details do not match."
            )

        attempt.status = PaymentAttempt.AttemptStatus.SUCCESS
        attempt.gateway_payment_id = payment.gateway_payment_id
        attempt.completed_at = timezone.now()
        attempt.error_code = ""
        attempt.error_message = ""

        attempt.gateway_response = (
            PaymentVerificationService.sanitize_gateway_payment(
                evidence
            )
        )

        attempt.save(update_fields=[
            "status",
            "gateway_payment_id",
            "completed_at",
            "error_code",
            "error_message",
            "gateway_response",
            "updated_at",
        ])

    @classmethod
    def settle(cls, actor, payment_id):
        cls.validate_access(actor)

        try:
            payment = PaymentTransaction.objects.select_related(
                "order", "user"
            ).get(
                id=payment_id,
                is_active=True,
                is_deleted=False,
            )
        except PaymentTransaction.DoesNotExist:
            raise ValidationError("Payment not found.")

        cls.validate_relationship(payment, payment.order)

        if payment.status == "captured":
            return cls._apply(
                actor, payment.order_id, payment.id, None
            )

        cls.validate_evidence(payment)

        if payment.status not in ("pending", "authorized"):
            raise ValidationError(
                "Payment is not eligible for settlement."
            )

        validate_order_for_payment(payment.user, payment.order)

        # Read authoritative payment evidence outside database locks.
        evidence = PaymentVerificationService.fetch_verified_payment(
            payment, payment.gateway_payment_id
        )

        return cls._apply(
            actor, payment.order_id, payment.id, evidence
        )

    @classmethod
    @transaction.atomic
    def _apply(cls, actor, order_id, payment_id, evidence):
        cls.validate_access(actor)

        order = Order.objects.select_for_update().get(
            id=order_id,
            is_active=True,
            is_deleted=False,
        )

        payment = PaymentTransaction.objects.select_for_update().get(
            id=payment_id,
            is_active=True,
            is_deleted=False,
        )

        cls.validate_relationship(payment, order)

        if payment.status == "captured":
            if (
                order.payment_status == "paid"
                and payment.captured_at
                and payment.metadata.get("test_settlement_completed") is True
                and order.status in (
                    "confirmed", "processing", "packed",
                    "shipped", "out_for_delivery", "delivered",
                )
            ):
                return payment

            raise ValidationError(
                "Existing capture requires manual reconciliation."
            )

        if payment.status not in ("pending", "authorized"):
            raise ValidationError("Invalid settlement status.")

        validate_order_for_payment(payment.user, order)
        cls.validate_evidence(payment)

        PaymentVerificationService.validate_gateway_payment(
            payment, evidence, payment.gateway_payment_id
        )

        if (
            evidence.get("method") != payment.payment_method
            or type(evidence.get("amount_refunded")) is not int
            or evidence["amount_refunded"] != 0
            or evidence.get("refund_status") not in (None, "")
        ):
            raise ValidationError(
                "Gateway payment requires manual reconciliation."
            )

        # Reject missing, inactive or mismatched reservations.
        items = {
            item.id: (item.quantity, item.product_id)
            for item in order.items.select_for_update().filter(
                is_active=True, is_deleted=False
            )
        }

        reservations = list(
            order.inventory_reservations.select_for_update()
            .order_by("inventory_id", "id")
        )

        inventory_map = (
            InventoryReservationService._lock_inventories(
                [reservation.inventory_id for reservation in reservations]
            )
        )

        if not items or len(items) != len(reservations):
            raise ValidationError(
                "Order inventory requires manual reconciliation."
            )

        for reservation in reservations:
            inventory = inventory_map.get(reservation.inventory_id)

            if (
                not reservation.is_active
                or reservation.is_deleted
                or reservation.status != "reserved"
                or not inventory
                or not inventory.is_active
                or inventory.is_deleted
                or items.get(reservation.order_item_id)
                != (reservation.quantity, inventory.product_id)
            ):
                raise ValidationError(
                    "Order inventory requires manual reconciliation."
                )

        if len(inventory_map) != len(reservations):
            raise ValidationError(
                "Order inventory requires manual reconciliation."
            )

        cls.synchronize_attempt(payment, evidence)

        previous_status = payment.status

        confirmed_order = InventoryReservationService.confirm_order(
            actor, order.id
        )

        payment.status = PaymentTransaction.PaymentStatus.CAPTURED
        payment.captured_at = timezone.now()

        payment.metadata = {
            **payment.metadata,
            "verified_gateway_payment":
                PaymentVerificationService.sanitize_gateway_payment(
                    evidence
                ),
            "requires_reconciliation": False,
            "test_settlement_completed": True,
        }

        payment.save(update_fields=[
            "status",
            "captured_at",
            "metadata",
            "updated_at",
        ])

        confirmed_order.payment_status = Order.PaymentStatus.PAID

        confirmed_order.save(update_fields=[
            "payment_status",
            "updated_at",
        ])

        TransactionAuditService.create_log(
            order=confirmed_order,
            actor=actor,
            module="payments",
            action="update",
            outcome="success",
            entity_type="payment_transaction",
            entity_id=payment.id,
            previous_state={"status": previous_status},
            new_state={"status": "captured"},
            metadata={"test_mode": True},
        )

        return payment
