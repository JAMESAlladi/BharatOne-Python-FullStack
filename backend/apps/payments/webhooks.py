"""
Razorpay webhook processing for BharatOne.

Handles authenticated webhook events, duplicate detection,
sanitized event storage and payment reconciliation evidence.
"""

import hashlib
import json

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .gateway import (
    RazorpayGateway,
    PaymentGatewayError,
)

from .models import (
    PaymentTransaction,
    PaymentWebhookEvent,
)

from .verification import PaymentVerificationService


class WebhookService:
    """Secure Razorpay webhook event processing."""

    MAX_PAYLOAD_SIZE = 1024 * 1024

    @staticmethod
    def verify_signature(raw_body, signature):
        """Authenticate the original webhook request."""

        if not isinstance(raw_body, bytes):
            raise ValidationError(
                "Invalid webhook request body."
            )

        if len(raw_body) > WebhookService.MAX_PAYLOAD_SIZE:
            raise ValidationError(
                "Webhook payload is too large."
            )

        try:
            return RazorpayGateway.verify_webhook_signature(
                raw_body,
                signature,
            )

        except PaymentGatewayError as exc:
            raise ValidationError(
                "Webhook signature verification failed."
            ) from exc

    @staticmethod
    def parse_payload(raw_body):
        """Parse an authenticated JSON webhook payload."""

        try:
            payload = json.loads(raw_body)

        except (ValueError, UnicodeDecodeError) as exc:
            raise ValidationError(
                "Invalid webhook JSON payload."
            ) from exc

        if not isinstance(payload, dict):
            raise ValidationError(
                "Invalid webhook payload format."
            )

        event_type = payload.get("event")

        if (
            not isinstance(event_type, str)
            or not event_type.strip()
            or len(event_type) > 100
        ):
            raise ValidationError(
                "Invalid webhook event type."
            )

        return payload

    @staticmethod
    def extract_entity(payload, entity_name):
        """Extract a gateway entity safely."""

        data = payload.get("payload", {})

        if not isinstance(data, dict):
            return {}

        wrapper = data.get(entity_name, {})

        if not isinstance(wrapper, dict):
            return {}

        entity = wrapper.get("entity", {})

        if not isinstance(entity, dict):
            return {}

        return entity

    @staticmethod
    def sanitize_payload(payload):
        """Keep only approved gateway event fields."""

        sanitized = {
            "event": payload.get("event"),
            "payload": {},
        }

        allowed_fields = {
            "payment": (
                "id",
                "order_id",
                "amount",
                "currency",
                "status",
                "captured",
                "method",
                "amount_refunded",
            ),
            "order": (
                "id",
                "amount",
                "amount_paid",
                "amount_due",
                "currency",
                "status",
            ),
            "refund": (
                "id",
                "payment_id",
                "amount",
                "currency",
                "status",
            ),
        }

        for entity_name, fields in allowed_fields.items():

            entity = WebhookService.extract_entity(
                payload,
                entity_name,
            )

            if entity:
                sanitized["payload"][entity_name] = {
                    "entity": {
                        field: entity[field]
                        for field in fields
                        if field in entity
                        and isinstance(
                            entity[field],
                            (str, int, bool, type(None)),
                        )
                    }
                }

        return sanitized

    @staticmethod
    def validate_event_id(event_id):
        """Validate the gateway event identifier."""

        if (
            not isinstance(event_id, str)
            or not event_id.strip()
            or len(event_id) > 150
        ):
            raise ValidationError(
                "Invalid webhook event identifier."
            )

        return event_id

    @staticmethod
    def safe_identifier(value):
        """Return a valid identifier or an empty string."""

        if isinstance(value, str) and len(value) <= 150:
            return value

        return ""

    @staticmethod
    @transaction.atomic
    def register_event(event_id, payload, payload_hash):
        """Register an authenticated webhook event once."""

        event_id = WebhookService.validate_event_id(
            event_id
        )

        payment_entity = WebhookService.extract_entity(
            payload,
            "payment",
        )

        order_entity = WebhookService.extract_entity(
            payload,
            "order",
        )

        refund_entity = WebhookService.extract_entity(
            payload,
            "refund",
        )

        gateway_order_id = WebhookService.safe_identifier(
            payment_entity.get("order_id")
            or order_entity.get("id")
        )

        gateway_payment_id = WebhookService.safe_identifier(
            payment_entity.get("id")
            or refund_entity.get("payment_id")
        )

        gateway_refund_id = WebhookService.safe_identifier(
            refund_entity.get("id")
        )

        event, created = (
            PaymentWebhookEvent.objects.get_or_create(
                gateway="razorpay",
                event_id=event_id,
                defaults={
                    "event_type": payload["event"],
                    "status": (
                        PaymentWebhookEvent
                        .EventStatus.RECEIVED
                    ),
                    "gateway_order_id": gateway_order_id,
                    "gateway_payment_id": gateway_payment_id,
                    "gateway_refund_id": gateway_refund_id,
                    "signature_verified": True,
                    "payload_hash": payload_hash,
                    "payload": (
                        WebhookService
                        .sanitize_payload(payload)
                    ),
                },
            )
        )

        if not created and event.payload_hash != payload_hash:
            raise ValidationError(
                "Conflicting webhook event payload."
            )

        return event

    @staticmethod
    def find_payment(event):
        """Locate the corresponding local test payment."""

        queryset = PaymentTransaction.objects.filter(
            is_test_mode=True,
            is_active=True,
            is_deleted=False,
        )

        if event.gateway_order_id:
            return queryset.filter(
                gateway_order_id=event.gateway_order_id,
            ).first()

        if event.gateway_payment_id:
            return queryset.filter(
                gateway_payment_id=event.gateway_payment_id,
            ).first()

        return None

    @staticmethod
    def process_event(event_id):
        """Process an authenticated webhook event."""

        with transaction.atomic():

            event = (
                PaymentWebhookEvent.objects
                .select_for_update()
                .get(id=event_id)
            )

            if not event.signature_verified:
                raise ValidationError(
                    "Webhook signature is not verified."
                )

            if event.status in (
                PaymentWebhookEvent.EventStatus.PROCESSED,
                PaymentWebhookEvent.EventStatus.IGNORED,
                PaymentWebhookEvent.EventStatus.PROCESSING,
            ):
                return event

            max_retries = settings.PAYMENT_SETTINGS[
                "MAX_WEBHOOK_RETRIES"
            ]

            if event.processing_attempts >= max_retries:
                return event

            event.status = (
                PaymentWebhookEvent.EventStatus.PROCESSING
            )

            event.processing_attempts += 1
            event.last_attempt_at = timezone.now()

            event.save(
                update_fields=[
                    "status",
                    "processing_attempts",
                    "last_attempt_at",
                    "updated_at",
                ]
            )

        try:
            supported_events = settings.PAYMENT_SETTINGS[
                "SUPPORTED_WEBHOOK_EVENTS"
            ]

            if event.event_type not in supported_events:

                return WebhookService.finish_event(
                    event.id,
                    PaymentWebhookEvent.EventStatus.IGNORED,
                )

            payment = WebhookService.find_payment(event)

            if not payment:
                raise ValidationError(
                    "Matching payment was not found."
                )

            if event.event_type in (
                "payment.captured",
                "order.paid",
            ):
                if not event.gateway_payment_id:
                    raise ValidationError(
                        "Gateway payment identifier is missing."
                    )

                gateway_payment = (
                    PaymentVerificationService
                    .fetch_verified_payment(
                        payment,
                        event.gateway_payment_id,
                    )
                )

                return WebhookService.record_capture(
                    event.id,
                    payment.id,
                    gateway_payment,
                )

            # Other supported events are stored for
            # subsequent reconciliation and refund handling.
            return WebhookService.record_pending_event(
                event.id,
                payment.id,
            )

        except (ValidationError, PaymentGatewayError):

            return WebhookService.finish_event(
                event.id,
                PaymentWebhookEvent.EventStatus.FAILED,
                error_message=(
                    "Webhook processing requires retry "
                    "or reconciliation."
                ),
            )

    @staticmethod
    @transaction.atomic
    def record_capture(
        event_id,
        payment_id,
        gateway_payment,
    ):
        """Store verified capture evidence atomically."""

        event = (
            PaymentWebhookEvent.objects
            .select_for_update()
            .get(id=event_id)
        )

        payment = (
            PaymentTransaction.objects
            .select_for_update()
            .get(id=payment_id)
        )

        if not event.signature_verified:
            raise ValidationError(
                "Unverified webhook event."
            )

        if not payment.is_test_mode:
            raise ValidationError(
                "Only test payments are supported."
            )

        if (
            event.gateway_payment_id
            != gateway_payment.get("id")
        ):
            raise ValidationError(
                "Gateway payment identifier mismatch."
            )

        PaymentVerificationService.validate_gateway_payment(
            payment,
            gateway_payment,
            event.gateway_payment_id,
        )

        if (
            payment.gateway_payment_id
            and payment.gateway_payment_id
            != event.gateway_payment_id
        ):
            raise ValidationError(
                "Conflicting gateway payment identifier."
            )

        duplicate = PaymentTransaction.objects.filter(
            gateway_payment_id=event.gateway_payment_id,
        ).exclude(
            id=payment.id
        ).exists()

        if duplicate:
            raise ValidationError(
                "Gateway payment is already registered."
            )

        payment.gateway_payment_id = (
            event.gateway_payment_id
        )

        metadata = dict(payment.metadata or {})

        metadata["verified_gateway_payment"] = (
            PaymentVerificationService
            .sanitize_gateway_payment(gateway_payment)
        )

        metadata["webhook_capture_verified"] = True
        metadata["requires_reconciliation"] = True

        payment.metadata = metadata

        payment.save(
            update_fields=[
                "gateway_payment_id",
                "metadata",
                "updated_at",
            ]
        )

        event.payment = payment

        event.status = (
            PaymentWebhookEvent.EventStatus.PROCESSED
        )

        event.processed_at = timezone.now()
        event.error_message = ""

        event.save(
            update_fields=[
                "payment",
                "status",
                "processed_at",
                "error_message",
                "updated_at",
            ]
        )

        return event

    @staticmethod
    @transaction.atomic
    def record_pending_event(event_id, payment_id):
        """Retain events awaiting business reconciliation."""

        event = (
            PaymentWebhookEvent.objects
            .select_for_update()
            .get(id=event_id)
        )

        event.payment_id = payment_id

        event.status = (
            PaymentWebhookEvent.EventStatus.RECEIVED
        )

        event.error_message = (
            "Awaiting payment or refund reconciliation."
        )

        event.save(
            update_fields=[
                "payment",
                "status",
                "error_message",
                "updated_at",
            ]
        )

        return event

    @staticmethod
    @transaction.atomic
    def finish_event(
        event_id,
        status,
        error_message="",
    ):
        """Update the webhook processing result."""

        event = (
            PaymentWebhookEvent.objects
            .select_for_update()
            .get(id=event_id)
        )

        event.status = status
        event.error_message = error_message[:500]

        if status in (
            PaymentWebhookEvent.EventStatus.PROCESSED,
            PaymentWebhookEvent.EventStatus.IGNORED,
        ):
            event.processed_at = timezone.now()

        event.save(
            update_fields=[
                "status",
                "error_message",
                "processed_at",
                "updated_at",
            ]
        )

        return event

    @staticmethod
    def receive_webhook(
        raw_body,
        signature,
        event_id,
    ):
        """Execute the webhook ingestion workflow."""

        WebhookService.verify_signature(
            raw_body,
            signature,
        )

        payload = WebhookService.parse_payload(
            raw_body
        )

        payload_hash = hashlib.sha256(
            raw_body
        ).hexdigest()

        event = WebhookService.register_event(
            event_id=event_id,
            payload=payload,
            payload_hash=payload_hash,
        )

        return WebhookService.process_event(
            event.id
        )
