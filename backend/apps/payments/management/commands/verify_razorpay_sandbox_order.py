"""Verify the isolated BharatOne sandbox payment."""

import json
import re
import sys
from uuid import uuid5, NAMESPACE_URL

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.orders.validators import validate_payment_method
from apps.payments.models import PaymentTransaction
from apps.payments.verification import PaymentVerificationService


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

        try:
            data = json.loads(sys.stdin.read(4097))

            order_id = data["razorpay_order_id"]
            payment_id = data["razorpay_payment_id"]
            signature = data["razorpay_signature"]

            if not re.fullmatch(r"pay_[A-Za-z0-9]+", payment_id):
                raise ValueError()

            if not re.fullmatch(r"[a-fA-F0-9]{64}", signature):
                raise ValueError()

        except (ValueError, KeyError, TypeError):
            raise CommandError("Invalid checkout response.") from None

        payment = PaymentTransaction.objects.select_related(
            "user", "order"
        ).get(
            user__username="razorpay_sandbox_customer",
            idempotency_key=uuid5(
                NAMESPACE_URL,
                "bharatone-razorpay-demo-001-payment",
            ),
        )

        if (
            not payment.is_test_mode
            or payment.gateway != "razorpay"
            or payment.gateway_order_id != order_id
            or payment.amount_in_paise != 1000
            or payment.status not in ("pending", "authorized")
        ):
            raise CommandError("Sandbox payment mismatch.")

        try:
            result = PaymentVerificationService.verify_payment(
                user=payment.user,
                payment_id=payment.id,
                gateway_payment_id=payment_id,
                signature=signature,
            )
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages)) from None

        self.stdout.write(
            self.style.SUCCESS("SANDBOX VERIFICATION PASSED")
        )

        self.stdout.write(
            f"Signature verified: {result['signature_verified']}"
        )
        self.stdout.write(
            f"Gateway capture verified: {result['gateway_capture_verified']}"
        )
        self.stdout.write(f"Amount: {payment.amount} {payment.currency}")
        self.stdout.write("Test mode: True")
        self.stdout.write("Local settlement pending.")
