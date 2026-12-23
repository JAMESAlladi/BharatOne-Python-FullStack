
"""
Automated tests for integration event management.
"""

import uuid

from decimal import Decimal
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.orders.models import Order
from apps.integrations.models import IntegrationEvent
from apps.integrations.events import IntegrationEventService


User = get_user_model()


class IntegrationEventTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.customer = User.objects.create_user(
            username="integration_customer",
            email="integration@example.com",
            password="TestPassword123!",
        )

        cls.order = Order.objects.create(
            user=cls.customer,
            idempotency_key=uuid.uuid4(),
            status="pending",
            payment_status="pending",
            payment_method="cod",
            currency="INR",
            subtotal=Decimal("1000.00"),
            discount_amount=Decimal("0.00"),
            tax_amount=Decimal("0.00"),
            shipping_charge=Decimal("0.00"),
            total_amount=Decimal("1000.00"),
            shipping_address_snapshot={
                "country": "IN",
                "postal_code": "500001",
            },
        )

    def create_event(self, **overrides):
        data = {
            "order": self.order,
            "event_type": "order_created",
            "source_module": "orders",
            "target_module": "products",
            "idempotency_key": uuid.uuid4(),
            "payload": {"amount": "1000.00"},
        }

        data.update(overrides)

        return IntegrationEventService.create_event(
            **data
        )

    def test_create_event(self):
        event = self.create_event()

        self.assertEqual(event.status, "pending")
        self.assertEqual(event.order_id, self.order.id)
        self.assertEqual(event.retry_count, 0)

    def test_event_reference_generated(self):
        event = self.create_event()

        self.assertIsNotNone(event.event_reference)

    def test_duplicate_event_is_idempotent(self):
        key = uuid.uuid4()

        first = self.create_event(
            idempotency_key=key
        )

        second = self.create_event(
            idempotency_key=key
        )

        self.assertEqual(first.id, second.id)
        self.assertEqual(
            IntegrationEvent.objects.count(),
            1,
        )

    def test_duplicate_key_different_payload(self):
        key = uuid.uuid4()

        self.create_event(idempotency_key=key)

        with self.assertRaises(ValidationError):
            self.create_event(
                idempotency_key=key,
                payload={"amount": "2000.00"},
            )

    def test_duplicate_key_different_event_type(self):
        key = uuid.uuid4()

        self.create_event(idempotency_key=key)

        with self.assertRaises(ValidationError):
            self.create_event(
                idempotency_key=key,
                event_type="order_cancelled",
            )

    def test_invalid_source_module(self):
        with self.assertRaises(ValidationError):
            self.create_event(
                source_module="unknown"
            )

    def test_invalid_target_module(self):
        with self.assertRaises(ValidationError):
            self.create_event(
                target_module="unknown"
            )

    def test_invalid_event_type(self):
        with self.assertRaises(ValidationError):
            self.create_event(
                event_type="unknown_event"
            )

    def test_sensitive_payload_rejected(self):
        with self.assertRaises(ValidationError):
            self.create_event(
                payload={"password": "example"}
            )

    def test_start_event(self):
        event = self.create_event()

        event = IntegrationEventService.start_event(
            event.id
        )

        self.assertEqual(event.status, "processing")
        self.assertIsNotNone(event.started_at)

    def test_start_processing_event_rejected(self):
        event = self.create_event()

        IntegrationEventService.start_event(event.id)

        with self.assertRaises(ValidationError):
            IntegrationEventService.start_event(
                event.id
            )

    def test_complete_event(self):
        event = self.create_event()

        IntegrationEventService.start_event(event.id)

        event = IntegrationEventService.complete_event(
            event.id,
            result={"success": True},
        )

        self.assertEqual(event.status, "completed")
        self.assertTrue(event.is_completed)
        self.assertIsNotNone(event.completed_at)
        self.assertEqual(
            event.result,
            {"success": True},
        )

    def test_complete_pending_event_rejected(self):
        event = self.create_event()

        with self.assertRaises(ValidationError):
            IntegrationEventService.complete_event(
                event.id
            )

    def test_complete_event_idempotently(self):
        event = self.create_event()

        IntegrationEventService.start_event(event.id)

        first = IntegrationEventService.complete_event(
            event.id,
            result={"success": True},
        )

        second = IntegrationEventService.complete_event(
            event.id,
            result={"success": True},
        )

        self.assertEqual(first.id, second.id)
        self.assertEqual(
            first.completed_at,
            second.completed_at,
        )

    def test_completed_result_cannot_change(self):
        event = self.create_event()

        IntegrationEventService.start_event(event.id)

        IntegrationEventService.complete_event(
            event.id,
            result={"success": True},
        )

        with self.assertRaises(ValidationError):
            IntegrationEventService.complete_event(
                event.id,
                result={"success": False},
            )

    def test_completed_event_cannot_restart(self):
        event = self.create_event()

        IntegrationEventService.start_event(event.id)
        IntegrationEventService.complete_event(event.id)

        with self.assertRaises(ValidationError):
            IntegrationEventService.start_event(
                event.id
            )

    def test_fail_event(self):
        event = self.create_event()

        IntegrationEventService.start_event(event.id)

        event = IntegrationEventService.fail_event(
            event.id
        )

        self.assertEqual(event.status, "failed")
        self.assertIsNotNone(event.failed_at)
        self.assertTrue(event.requires_manual_review)

    def test_fail_pending_event_rejected(self):
        event = self.create_event()

        with self.assertRaises(ValidationError):
            IntegrationEventService.fail_event(
                event.id
            )

    def test_retry_scheduled(self):
        event = self.create_event()

        IntegrationEventService.start_event(event.id)

        event = IntegrationEventService.fail_event(
            event.id,
            requires_manual_review=False,
        )

        self.assertFalse(event.requires_manual_review)
        self.assertIsNotNone(event.next_retry_at)
        self.assertGreater(
            event.next_retry_at,
            timezone.now(),
        )

    def test_retry_before_scheduled_time_rejected(self):
        event = self.create_event()

        IntegrationEventService.start_event(event.id)

        IntegrationEventService.fail_event(
            event.id,
            requires_manual_review=False,
        )

        with self.assertRaises(ValidationError):
            IntegrationEventService.start_event(
                event.id
            )

    def test_retry_after_scheduled_time(self):
        event = self.create_event()

        IntegrationEventService.start_event(event.id)

        IntegrationEventService.fail_event(
            event.id,
            requires_manual_review=False,
        )

        IntegrationEvent.objects.filter(
            id=event.id
        ).update(
            next_retry_at=(
                timezone.now() - timedelta(seconds=1)
            )
        )

        event = IntegrationEventService.start_event(
            event.id
        )

        self.assertEqual(event.status, "processing")
        self.assertEqual(event.retry_count, 1)
        self.assertIsNone(event.failed_at)
        self.assertIsNone(event.next_retry_at)

    def test_retry_limit_reached(self):
        event = self.create_event(max_retries=0)

        IntegrationEventService.start_event(event.id)

        event = IntegrationEventService.fail_event(
            event.id,
            requires_manual_review=False,
        )

        self.assertTrue(event.requires_manual_review)
        self.assertIsNone(event.next_retry_at)

        with self.assertRaises(ValidationError):
            IntegrationEventService.start_event(
                event.id
            )

    def test_payment_failure_requires_manual_review(self):
        event = self.create_event(
            event_type="payment_captured",
            source_module="payments",
            target_module="orders",
        )

        IntegrationEventService.start_event(event.id)

        event = IntegrationEventService.fail_event(
            event.id,
            requires_manual_review=False,
        )

        self.assertTrue(event.requires_manual_review)
        self.assertIsNone(event.next_retry_at)

    def test_refund_failure_cannot_retry(self):
        event = self.create_event(
            event_type="refund_processed",
            source_module="payments",
            target_module="orders",
        )

        IntegrationEventService.start_event(event.id)

        IntegrationEventService.fail_event(
            event.id,
            requires_manual_review=False,
        )

        with self.assertRaises(ValidationError):
            IntegrationEventService.start_event(
                event.id
            )

    def test_missing_event_rejected(self):
        with self.assertRaises(ValidationError):
            IntegrationEventService.start_event(
                uuid.uuid4()
            )

    def test_inactive_event_rejected(self):
        event = self.create_event()

        event.is_active = False
        event.save(update_fields=["is_active"])

        with self.assertRaises(ValidationError):
            IntegrationEventService.start_event(
                event.id
            )

    def test_deleted_event_rejected(self):
        event = self.create_event()

        event.is_deleted = True
        event.save(update_fields=["is_deleted"])

        with self.assertRaises(ValidationError):
            IntegrationEventService.start_event(
                event.id
            )

    def test_sensitive_result_rejected(self):
        event = self.create_event()

        IntegrationEventService.start_event(event.id)

        with self.assertRaises(ValidationError):
            IntegrationEventService.complete_event(
                event.id,
                result={"access_token": "example"},
            )

        event.refresh_from_db()

        self.assertEqual(event.status, "processing")

    def test_invalid_manual_review_flag(self):
        event = self.create_event()

        IntegrationEventService.start_event(event.id)

        with self.assertRaises(ValidationError):
            IntegrationEventService.fail_event(
                event.id,
                requires_manual_review="yes",
            )

    def test_failure_message_is_generic(self):
        event = self.create_event()

        IntegrationEventService.start_event(event.id)

        event = IntegrationEventService.fail_event(
            event.id
        )

        self.assertEqual(
            event.error_message,
            "Integration processing failed.",
        )
