
"""
Centralized integration event management for BharatOne.
"""

from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import IntegrationEvent

from .validators import (
    validate_order,
    validate_module,
    validate_event_type,
    validate_event_transition,
    validate_idempotency_key,
    validate_payload,
    validate_retry_count,
    validate_retry_eligibility,
)


class IntegrationEventService:
    """
    Manage integration event lifecycle and
    duplicate event protection.
    """

    @staticmethod
    @transaction.atomic
    def create_event(
        order,
        event_type,
        source_module,
        target_module,
        idempotency_key,
        payload=None,
        max_retries=3,
    ):
        validate_order(order)

        event_type = validate_event_type(event_type)

        source_module = validate_module(source_module)
        target_module = validate_module(target_module)

        key = validate_idempotency_key(idempotency_key)

        validate_retry_count(0, max_retries)

        if payload is None:
            payload = {}

        payload = validate_payload(payload)

        event, created = (
            IntegrationEvent.objects.get_or_create(
                idempotency_key=key,
                defaults={
                    "order": order,
                    "event_type": event_type,
                    "source_module": source_module,
                    "target_module": target_module,
                    "payload": payload,
                    "max_retries": max_retries,
                    "status": "pending",
                },
            )
        )

        if not created:
            if (
                event.order_id != order.id
                or event.event_type != event_type
                or event.source_module != source_module
                or event.target_module != target_module
                or event.payload != payload
                or event.max_retries != max_retries
                or not event.is_active
                or event.is_deleted
            ):
                raise ValidationError(
                    "Integration key was already used "
                    "with different event details."
                )

        return event

    @staticmethod
    def _get_locked_event(event_id):
        try:
            return (
                IntegrationEvent.objects
                .select_for_update()
                .get(
                    id=event_id,
                    is_active=True,
                    is_deleted=False,
                )
            )

        except IntegrationEvent.DoesNotExist:
            raise ValidationError(
                "Integration event not found."
            )

    @classmethod
    @transaction.atomic
    def start_event(cls, event_id):
        event = cls._get_locked_event(event_id)

        validate_event_transition(
            event.status,
            "processing",
        )

        if event.status == "failed":
            validate_retry_eligibility(event)
            event.retry_count += 1

        event.status = "processing"
        event.started_at = timezone.now()
        event.completed_at = None
        event.failed_at = None
        event.next_retry_at = None
        event.error_message = ""
        event.result = {}

        event.save(
            update_fields=[
                "status",
                "started_at",
                "completed_at",
                "failed_at",
                "next_retry_at",
                "error_message",
                "result",
                "retry_count",
                "updated_at",
            ]
        )

        return event

    @classmethod
    @transaction.atomic
    def complete_event(cls, event_id, result=None):
        event = cls._get_locked_event(event_id)

        if result is None:
            result = {}

        result = validate_payload(result)

        if event.status == "completed":
            if event.result != result:
                raise ValidationError(
                    "Completed event result cannot be changed."
                )

            return event

        validate_event_transition(
            event.status,
            "completed",
        )

        event.status = "completed"
        event.result = result
        event.completed_at = timezone.now()
        event.failed_at = None
        event.next_retry_at = None
        event.error_message = ""
        event.requires_manual_review = False

        event.save(
            update_fields=[
                "status",
                "result",
                "completed_at",
                "failed_at",
                "next_retry_at",
                "error_message",
                "requires_manual_review",
                "updated_at",
            ]
        )

        return event

    @classmethod
    @transaction.atomic
    def fail_event(
        cls,
        event_id,
        requires_manual_review=True,
    ):
        event = cls._get_locked_event(event_id)

        if not isinstance(
            requires_manual_review,
            bool,
        ):
            raise ValidationError(
                "Manual review flag must be a boolean."
            )

        validate_event_transition(
            event.status,
            "failed",
        )

        payment_events = {
            "payment_captured",
            "payment_failed",
            "refund_processed",
            "cod_payment_collected",
        }

        event.status = "failed"
        event.failed_at = timezone.now()

        # Do not store raw exceptions or credentials.
        event.error_message = (
            "Integration processing failed."
        )

        event.requires_manual_review = (
            requires_manual_review
            or event.event_type in payment_events
            or event.retry_count >= event.max_retries
        )

        if event.requires_manual_review:
            event.next_retry_at = None

        else:
            delay = 60 * (2 ** event.retry_count)

            event.next_retry_at = (
                timezone.now()
                + timedelta(seconds=delay)
            )

        event.save(
            update_fields=[
                "status",
                "failed_at",
                "error_message",
                "requires_manual_review",
                "next_retry_at",
                "updated_at",
            ]
        )

        return event
