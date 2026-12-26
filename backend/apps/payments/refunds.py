"""
Payment refund management for BharatOne.

Supports test-mode full and partial refunds,
administrator authorization and refund reconciliation.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.orders.models import Order

from .models import (
    PaymentTransaction,
    PaymentRefund,
)

from .gateway import (
    RazorpayGateway,
    PaymentGatewayError,
    GatewayRequestError,
)

from .services import PaymentService

from .validators import (
    validate_administrator,
    validate_refund_request,
    validate_idempotency_key,
    validate_decimal_amount,
    validate_refund_reason,
)


class RefundService:
    """Business logic for payment refunds."""

    @staticmethod
    def get_refunds(user, payment_id):
        """Retrieve customer refund history."""

        payment = PaymentService.get_payment(
            user,
            payment_id,
        )

        return payment.refunds.filter(
            is_active=True,
            is_deleted=False,
        ).order_by("-created_at")

    @staticmethod
    def get_refund(user, payment_id, refund_id):
        """Retrieve an individual customer refund."""

        refund = RefundService.get_refunds(
            user,
            payment_id,
        ).filter(
            id=refund_id,
        ).first()

        if not refund:
            raise ValidationError(
                "Refund not found."
            )

        return refund

    @staticmethod
    @transaction.atomic
    def request_refund(
        administrator,
        payment_id,
        amount,
        reason,
        idempotency_key,
    ):
        """Create a local refund request safely."""

        validate_administrator(administrator)

        idempotency_key = validate_idempotency_key(
            idempotency_key
        )

        amount = validate_decimal_amount(amount)

        reason = validate_refund_reason(reason)

        payment = (
            PaymentTransaction.objects
            .select_for_update()
            .filter(
                id=payment_id,
                is_active=True,
                is_deleted=False,
                is_test_mode=True,
            )
            .first()
        )

        if not payment:
            raise ValidationError(
                "Payment not found."
            )

        existing = payment.refunds.filter(
            idempotency_key=idempotency_key,
        ).first()

        if existing:

            if (
                existing.amount != amount
                or existing.reason != reason
            ):
                raise ValidationError(
                    "Idempotency key already used "
                    "with different refund details."
                )

            return existing

        validated = validate_refund_request(
            administrator=administrator,
            payment=payment,
            amount=amount,
            reason=reason,
            idempotency_key=idempotency_key,
        )

        if not payment.gateway_payment_id:
            raise ValidationError(
                "Gateway payment identifier is missing."
            )

        refund_type = (
            PaymentRefund.RefundType.FULL
            if validated["amount"] == payment.amount
            else PaymentRefund.RefundType.PARTIAL
        )

        return PaymentRefund.objects.create(
            payment=payment,
            requested_by=administrator,
            refund_type=refund_type,
            status=PaymentRefund.RefundStatus.REQUESTED,
            amount=validated["amount"],
            currency=validated["currency"],
            reason=validated["reason"],
            idempotency_key=validated["idempotency_key"],
        )

    @staticmethod
    def validate_gateway_refund(
        refund,
        gateway_refund,
    ):
        """Validate authoritative gateway refund details."""

        if not isinstance(gateway_refund, dict):
            raise ValidationError(
                "Invalid gateway refund response."
            )

        refund_id = RazorpayGateway.validate_identifier(
            gateway_refund.get("id"),
            "rfnd_",
        )

        if (
            refund.gateway_refund_id
            and refund.gateway_refund_id != refund_id
        ):
            raise ValidationError(
                "Gateway refund identifier mismatch."
            )

        if (
            gateway_refund.get("payment_id")
            != refund.payment.gateway_payment_id
        ):
            raise ValidationError(
                "Gateway payment identifier mismatch."
            )

        amount = gateway_refund.get("amount")

        if (
            type(amount) is not int
            or amount != refund.amount_in_paise
        ):
            raise ValidationError(
                "Gateway refund amount mismatch."
            )

        if gateway_refund.get("currency") != refund.currency:
            raise ValidationError(
                "Gateway refund currency mismatch."
            )

        if gateway_refund.get("status") not in (
            "pending",
            "processed",
            "failed",
        ):
            raise ValidationError(
                "Unknown gateway refund status."
            )

        return refund_id

    @staticmethod
    def sanitize_gateway_refund(gateway_refund):
        """Keep approved refund response fields only."""

        allowed_fields = (
            "id",
            "payment_id",
            "amount",
            "currency",
            "status",
            "receipt",
            "created_at",
        )

        return {
            field: gateway_refund[field]
            for field in allowed_fields
            if field in gateway_refund
            and isinstance(
                gateway_refund[field],
                (str, int, type(None)),
            )
        }

    @staticmethod
    def process_refund(administrator, refund_id):
        """Submit a requested refund to Razorpay."""

        validate_administrator(administrator)

        with RazorpayGateway() as gateway:

            with transaction.atomic():

                refund = (
                    PaymentRefund.objects
                    .select_for_update()
                    .filter(
                        id=refund_id,
                        is_active=True,
                        is_deleted=False,
                        payment__is_test_mode=True,
                    )
                    .first()
                )

                if not refund:
                    raise ValidationError(
                        "Refund not found."
                    )

                if refund.gateway_refund_id:
                    return refund

                if (
                    refund.status
                    != PaymentRefund.RefundStatus.REQUESTED
                ):
                    raise ValidationError(
                        "Refund requires reconciliation."
                    )

                refund.status = (
                    PaymentRefund.RefundStatus.PROCESSING
                )

                refund.processed_by = administrator

                refund.save(
                    update_fields=[
                        "status",
                        "processed_by",
                        "updated_at",
                    ]
                )

                payment_id = refund.payment.gateway_payment_id

                amount = refund.amount

                receipt = refund.refund_reference

            # Network request outside the database lock.
            try:
                gateway_refund = gateway.create_refund(
                    gateway_payment_id=payment_id,
                    amount=amount,
                    receipt=receipt,
                )

                RefundService.validate_gateway_refund(
                    refund,
                    gateway_refund,
                )

                if gateway_refund.get("receipt") != receipt:
                    raise ValidationError(
                        "Gateway refund receipt mismatch."
                    )

            except (
                PaymentGatewayError,
                ValidationError,
            ) as exc:

                failure_reason = (
                    "Gateway refund result is uncertain."
                )

                if isinstance(exc, GatewayRequestError):
                    diagnostics = exc.diagnostic_summary()

                    if diagnostics:
                        failure_reason += f" {diagnostics}."

                PaymentRefund.objects.filter(
                    id=refund_id,
                    status=PaymentRefund.RefundStatus.PROCESSING,
                    gateway_refund_id__isnull=True,
                ).update(
                    failure_code="RECONCILIATION_REQUIRED",
                    failure_reason=failure_reason,
                )

                raise ValidationError(
                    "Refund could not be confirmed. "
                    "Reconcile before retrying."
                ) from exc

            return RefundService.record_gateway_result(
                refund_id,
                gateway_refund,
            )

    @staticmethod
    @transaction.atomic
    def record_gateway_result(
        refund_id,
        gateway_refund,
    ):
        """Apply an authenticated gateway refund result."""

        payment_id, order_id = PaymentRefund.objects.values_list(
            "payment_id",
            "payment__order_id",
        ).get(id=refund_id)

        # Keep the same order -> payment lock order as settlement.
        order = Order.objects.select_for_update().get(id=order_id)

        # Always lock the payment before updating balances.
        payment = (
            PaymentTransaction.objects
            .select_for_update()
            .get(id=payment_id)
        )

        refund = (
            PaymentRefund.objects
            .select_for_update()
            .get(id=refund_id)
        )

        if not payment.is_test_mode:
            raise ValidationError(
                "Only test-mode refunds are supported."
            )

        gateway_refund_id = (
            RefundService.validate_gateway_refund(
                refund,
                gateway_refund,
            )
        )

        if refund.status == PaymentRefund.RefundStatus.PROCESSED:
            return refund

        if refund.status != PaymentRefund.RefundStatus.PROCESSING:
            raise ValidationError(
                "Refund is not awaiting a gateway result."
            )

        duplicate = PaymentRefund.objects.filter(
            gateway_refund_id=gateway_refund_id,
        ).exclude(
            id=refund.id,
        ).exists()

        if duplicate:
            raise ValidationError(
                "Gateway refund is already registered."
            )

        refund.gateway_refund_id = gateway_refund_id

        metadata = dict(refund.metadata or {})

        metadata["gateway_refund"] = (
            RefundService.sanitize_gateway_refund(
                gateway_refund
            )
        )

        refund.metadata = metadata

        gateway_status = gateway_refund.get("status")

        if gateway_status == "processed":

            previous_payment_status = payment.status

            new_total = (
                payment.refunded_amount + refund.amount
            )

            if new_total > payment.amount:
                raise ValidationError(
                    "Refund balance requires reconciliation."
                )

            payment.refunded_amount = new_total

            if new_total == payment.amount:

                payment.status = (
                    PaymentTransaction.PaymentStatus.REFUNDED
                )

                payment.refunded_at = timezone.now()

            else:

                payment.status = (
                    PaymentTransaction
                    .PaymentStatus.PARTIALLY_REFUNDED
                )

            expected_status = {
                "captured": Order.PaymentStatus.PAID,
                "partially_refunded":
                    Order.PaymentStatus.PARTIALLY_REFUNDED,
            }.get(previous_payment_status)

            if (
                expected_status is not None
                and order.is_active
                and not order.is_deleted
                and payment.order_id == order.id
                and payment.user_id == order.user_id
                and payment.amount == order.total_amount
                and payment.currency == order.currency
                and payment.payment_method == order.payment_method
                and order.payment_method != "cod"
                and order.payment_status == expected_status
            ):
                order.payment_status = (
                    Order.PaymentStatus.REFUNDED
                    if new_total == payment.amount
                    else Order.PaymentStatus.PARTIALLY_REFUNDED
                )

                order.save(update_fields=[
                    "payment_status",
                    "updated_at",
                ])

            else:
                # Preserve verified refund evidence even when
                # the order requires manual reconciliation.
                metadata = (
                    dict(payment.metadata)
                    if isinstance(payment.metadata, dict)
                    else {}
                )

                metadata["requires_reconciliation"] = True
                metadata["order_refund_reconciliation_required"] = True

                payment.metadata = metadata

            payment.save(
                update_fields=[
                    "refunded_amount",
                    "status",
                    "refunded_at",
                    "metadata",
                    "updated_at",
                ]
            )

            refund.status = (
                PaymentRefund.RefundStatus.PROCESSED
            )

            refund.processed_at = timezone.now()

            refund.failure_code = ""
            refund.failure_reason = ""

        elif gateway_status == "failed":

            refund.status = (
                PaymentRefund.RefundStatus.FAILED
            )

            refund.failed_at = timezone.now()

            refund.failure_code = "GATEWAY_REFUND_FAILED"

            refund.failure_reason = (
                "Gateway reported an unsuccessful refund."
            )

        else:

            refund.status = (
                PaymentRefund.RefundStatus.PROCESSING
            )

            refund.failure_code = ""
            refund.failure_reason = ""

        refund.save()

        return refund

    @staticmethod
    def refresh_refund_status(
        administrator,
        refund_id,
    ):
        """Retrieve the latest authoritative refund status."""

        validate_administrator(administrator)

        refund = PaymentRefund.objects.filter(
            id=refund_id,
            is_active=True,
            is_deleted=False,
            payment__is_test_mode=True,
        ).first()

        if not refund:
            raise ValidationError(
                "Refund not found."
            )

        if not refund.gateway_refund_id:
            raise ValidationError(
                "Gateway refund identifier is unavailable. "
                "Manual reconciliation is required."
            )

        if refund.status == PaymentRefund.RefundStatus.PROCESSED:
            return refund

        if refund.status != PaymentRefund.RefundStatus.PROCESSING:
            raise ValidationError(
                "Refund is not awaiting reconciliation."
            )

        try:
            with RazorpayGateway() as gateway:

                gateway_refund = gateway.fetch_refund(
                    refund.gateway_refund_id
                )

        except PaymentGatewayError as exc:

            raise ValidationError(
                "Unable to retrieve gateway refund status."
            ) from exc

        return RefundService.record_gateway_result(
            refund.id,
            gateway_refund,
        )

    @staticmethod
    @transaction.atomic
    def cancel_refund(administrator, refund_id):
        """Cancel a refund before gateway submission."""

        validate_administrator(administrator)

        refund = (
            PaymentRefund.objects
            .select_for_update()
            .filter(
                id=refund_id,
                is_active=True,
                is_deleted=False,
                payment__is_test_mode=True,
            )
            .first()
        )

        if not refund:
            raise ValidationError(
                "Refund not found."
            )

        if refund.status == PaymentRefund.RefundStatus.CANCELLED:
            return refund

        if not refund.can_cancel or refund.gateway_refund_id:
            raise ValidationError(
                "Refund can no longer be cancelled."
            )

        refund.status = (
            PaymentRefund.RefundStatus.CANCELLED
        )

        refund.cancelled_at = timezone.now()

        refund.save(
            update_fields=[
                "status",
                "cancelled_at",
                "updated_at",
            ]
        )

        return refund
