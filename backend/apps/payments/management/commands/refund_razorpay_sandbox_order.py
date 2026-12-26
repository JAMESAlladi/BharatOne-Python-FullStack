"""Refund the verified BharatOne sandbox payment."""

from decimal import Decimal
from uuid import uuid5, NAMESPACE_URL

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.orders.validators import validate_payment_method
from apps.payments.models import PaymentTransaction
from apps.payments.refunds import RefundService


class Command(BaseCommand):

    def handle(self, *args, **options):

        database = settings.DATABASES["default"]

        if (
            database["NAME"] != "bharatone_dev"
            or database["HOST"] != "db"
        ):
            raise CommandError("Local Docker database required.")

        try:
            validate_payment_method("card")
        except ValidationError:
            raise CommandError("Sandbox checkout is disabled.")

        payment = PaymentTransaction.objects.get(
            user__username="razorpay_sandbox_customer",
            idempotency_key=uuid5(
                NAMESPACE_URL,
                "bharatone-razorpay-demo-001-payment",
            ),
        )

        if (
            not payment.is_test_mode
            or not payment.signature_verified
            or payment.amount_in_paise != 1000
            or payment.metadata.get(
                "test_settlement_completed"
            ) is not True
        ):
            raise CommandError("Settled sandbox payment required.")

        actor = get_user_model().objects.get(
            username="razorpay_sandbox_settlement_actor",
            is_superuser=True,
            is_active=True,
        )

        try:
            refund = RefundService.request_refund(
                administrator=actor,
                payment_id=payment.id,
                amount=Decimal("10.00"),
                reason="BharatOne sandbox integration test",
                idempotency_key=uuid5(
                    NAMESPACE_URL,
                    "bharatone-razorpay-demo-001-refund",
                ),
            )

            if refund.status == "requested":
                refund = RefundService.process_refund(
                    administrator=actor,
                    refund_id=refund.id,
                )

            elif refund.status == "processing":
                refund = RefundService.refresh_refund_status(
                    administrator=actor,
                    refund_id=refund.id,
                )

        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages)) from None

        refund.refresh_from_db()
        payment.refresh_from_db()
        order = payment.order

        print("Refund status:", refund.status)
        print("Refund amount:", refund.amount)
        print("Payment status:", payment.status)
        print("Order payment status:", order.payment_status)
        print("Total refunded:", payment.refunded_amount)

        if refund.status == "processed":
            self.stdout.write(
                self.style.SUCCESS("SANDBOX REFUND COMPLETED")
            )
        else:
            print("Refund completion is not yet confirmed.")
