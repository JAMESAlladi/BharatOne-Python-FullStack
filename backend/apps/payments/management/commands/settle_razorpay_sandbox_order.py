"""Settle an independently verified sandbox payment."""

from uuid import uuid5, NAMESPACE_URL

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.orders.validators import validate_payment_method
from apps.payments.models import PaymentTransaction
from apps.payments.settlement import PaymentSettlementService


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

        payment = PaymentTransaction.objects.select_related(
            "order", "user"
        ).get(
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
        ):
            raise CommandError("Verified test payment required.")

        User = get_user_model()

        actor, created = User.objects.get_or_create(
            username="razorpay_sandbox_settlement_actor",
            defaults={
                "email": "settlement@example.invalid",
                "password": make_password(None),
                "role": "administrator",
                "is_staff": True,
                "is_superuser": True,
                "is_active": True,
            },
        )

        if (
            not actor.is_superuser
            or not actor.is_staff
            or not actor.is_active
            or actor.has_usable_password()
            or actor.role != "administrator"
            or actor.email != "settlement@example.invalid"
        ):
            raise CommandError("Invalid sandbox administrator.")

        try:
            PaymentSettlementService.settle(
                actor=actor,
                payment_id=payment.id,
            )
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages)) from None

        payment.refresh_from_db()
        order = payment.order
        order.refresh_from_db()

        self.stdout.write(
            self.style.SUCCESS("SANDBOX SETTLEMENT COMPLETED")
        )

        print("Payment status:", payment.status)
        print("Order payment status:", order.payment_status)
        print("Order status:", order.status)

        print(
            "Inventory reservations:",
            list(
                order.inventory_reservations.values_list(
                    "status", flat=True
                )
            ),
        )

        print(
            "Payment attempts:",
            list(
                payment.attempts.values_list(
                    "status", flat=True
                )
            ),
        )

        print(
            "Requires reconciliation:",
            payment.metadata.get("requires_reconciliation"),
        )
