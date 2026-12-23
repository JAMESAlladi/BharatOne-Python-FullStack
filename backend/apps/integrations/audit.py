
"""
Centralized transaction audit logging for BharatOne.
"""

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import TransactionAuditLog

from .validators import (
    validate_administrator,
    validate_order,
    validate_module,
    validate_audit_action,
    validate_audit_outcome,
    validate_payload,
    validate_text,
)


class TransactionAuditService:
    """
    Record and retrieve business transaction audit logs.
    """

    @staticmethod
    @transaction.atomic
    def create_log(
        order,
        module,
        action,
        outcome,
        entity_type,
        entity_id,
        actor=None,
        integration_event=None,
        previous_state=None,
        new_state=None,
        metadata=None,
    ):
        validate_order(order)

        module = validate_module(module)
        action = validate_audit_action(action)
        outcome = validate_audit_outcome(outcome)

        entity_type = validate_text(
            entity_type,
            field_name="Entity type",
            required=True,
        )

        entity_id = validate_text(
            str(entity_id),
            field_name="Entity ID",
            required=True,
        )

        if len(entity_type) > 100:
            raise ValidationError(
                "Entity type cannot exceed 100 characters."
            )

        if len(entity_id) > 100:
            raise ValidationError(
                "Entity ID cannot exceed 100 characters."
            )

        if actor is not None:
            if (
                not actor.is_authenticated
                or not actor.is_active
            ):
                raise ValidationError(
                    "Invalid audit actor."
                )

            if (
                not actor.is_superuser
                and actor.id != order.user_id
            ):
                raise ValidationError(
                    "Actor is not authorized for this order."
                )

        if integration_event is not None:
            if integration_event.order_id != order.id:
                raise ValidationError(
                    "Integration event order mismatch."
                )

            if (
                not integration_event.is_active
                or integration_event.is_deleted
            ):
                raise ValidationError(
                    "Invalid integration event."
                )

        previous_state = validate_payload(
            {} if previous_state is None
            else previous_state
        )

        new_state = validate_payload(
            {} if new_state is None
            else new_state
        )

        metadata = validate_payload(
            {} if metadata is None
            else metadata
        )

        description = (
            f"{module}: {action} - {outcome}"
        )

        error_message = ""

        if outcome == "failed":
            error_message = (
                "Business transaction failed."
            )

        return TransactionAuditLog.objects.create(
            order=order,
            integration_event=integration_event,
            actor=actor,
            module=module,
            action=action,
            outcome=outcome,
            entity_type=entity_type,
            entity_id=entity_id,
            previous_state=previous_state,
            new_state=new_state,
            description=description,
            error_message=error_message,
            metadata=metadata,
        )

    @staticmethod
    def get_order_logs(actor, order_id):
        validate_administrator(actor)

        return (
            TransactionAuditLog.objects.filter(
                order_id=order_id,
                is_active=True,
                is_deleted=False,
            )
            .select_related(
                "order",
                "actor",
                "integration_event",
            )
            .order_by(
                "-event_timestamp",
                "-created_at",
                "-id",
            )
        )

    @staticmethod
    def get_event_logs(actor, event_id):
        validate_administrator(actor)

        return (
            TransactionAuditLog.objects.filter(
                integration_event_id=event_id,
                is_active=True,
                is_deleted=False,
            )
            .order_by(
                "-event_timestamp",
                "-created_at",
                "-id",
            )
        )

    @staticmethod
    def get_failed_logs(actor):
        validate_administrator(actor)

        return (
            TransactionAuditLog.objects.filter(
                outcome="failed",
                is_active=True,
                is_deleted=False,
            )
            .select_related("order")
            .order_by("-event_timestamp", "-id")
        )

    @staticmethod
    def get_module_logs(actor, module):
        validate_administrator(actor)

        module = validate_module(module)

        return (
            TransactionAuditLog.objects.filter(
                module=module,
                is_active=True,
                is_deleted=False,
            )
            .order_by("-event_timestamp", "-id")
        )

    @classmethod
    def get_order_audit_summary(cls, actor, order_id):
        logs = cls.get_order_logs(
            actor=actor,
            order_id=order_id,
        )

        total = logs.count()

        successful = logs.filter(
            outcome="success"
        ).count()

        failed = logs.filter(
            outcome="failed"
        ).count()

        pending = logs.filter(
            outcome="pending"
        ).count()

        skipped = logs.filter(
            outcome="skipped"
        ).count()

        return {
            "order_id": str(order_id),
            "total_logs": total,
            "successful_operations": successful,
            "failed_operations": failed,
            "pending_operations": pending,
            "skipped_operations": skipped,
            "success_rate": (
                round(successful / total * 100, 2)
                if total else 0
            ),
        }
