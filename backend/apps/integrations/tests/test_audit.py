
"""
Automated tests for transaction audit logging.
"""

import uuid

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.orders.models import Order

from apps.integrations.models import TransactionAuditLog
from apps.integrations.events import IntegrationEventService
from apps.integrations.audit import TransactionAuditService


User = get_user_model()


class TransactionAuditTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.admin = User.objects.create_superuser(
            username="audit_admin",
            email="audit_admin@example.com",
            password="TestPassword123!",
        )

        cls.customer = User.objects.create_user(
            username="audit_customer",
            email="audit_customer@example.com",
            password="TestPassword123!",
        )

        cls.other_customer = User.objects.create_user(
            username="other_audit_customer",
            email="other_audit@example.com",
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

        cls.other_order = Order.objects.create(
            user=cls.other_customer,
            idempotency_key=uuid.uuid4(),
            status="pending",
            payment_status="pending",
            payment_method="cod",
            currency="INR",
            subtotal=Decimal("500.00"),
            discount_amount=Decimal("0.00"),
            tax_amount=Decimal("0.00"),
            shipping_charge=Decimal("49.00"),
            total_amount=Decimal("549.00"),
            shipping_address_snapshot={
                "country": "IN",
                "postal_code": "500001",
            },
        )

    def create_log(self, **overrides):

        data = {
            "order": self.order,
            "module": "orders",
            "action": "create",
            "outcome": "success",
            "entity_type": "Order",
            "entity_id": self.order.id,
            "actor": self.admin,
            "previous_state": {},
            "new_state": {
                "status": "pending",
            },
        }

        data.update(overrides)

        return TransactionAuditService.create_log(
            **data
        )

    def create_event(self, order=None):

        return IntegrationEventService.create_event(
            order=order or self.order,
            event_type="order_created",
            source_module="orders",
            target_module="products",
            idempotency_key=uuid.uuid4(),
        )

    def test_create_audit_log(self):

        log = self.create_log()

        self.assertEqual(log.module, "orders")
        self.assertEqual(log.action, "create")
        self.assertEqual(log.outcome, "success")
        self.assertEqual(log.order_id, self.order.id)

    def test_audit_reference_generated(self):

        log = self.create_log()

        self.assertIsNotNone(log.audit_reference)

    def test_successful_audit_property(self):

        log = self.create_log()

        self.assertTrue(log.is_successful)
        self.assertFalse(log.is_failed)

    def test_failed_audit_property(self):

        log = self.create_log(outcome="failed")

        self.assertTrue(log.is_failed)
        self.assertFalse(log.is_successful)

    def test_failed_audit_generic_error(self):

        log = self.create_log(outcome="failed")

        self.assertEqual(
            log.error_message,
            "Business transaction failed.",
        )

    def test_audit_previous_state(self):

        log = self.create_log(
            previous_state={"status": "pending"},
        )

        self.assertEqual(
            log.previous_state,
            {"status": "pending"},
        )

    def test_audit_new_state(self):

        log = self.create_log(
            new_state={"status": "confirmed"},
        )

        self.assertEqual(
            log.new_state,
            {"status": "confirmed"},
        )

    def test_audit_metadata(self):

        log = self.create_log(
            metadata={"amount": "1000.00"},
        )

        self.assertEqual(
            log.metadata,
            {"amount": "1000.00"},
        )

    def test_invalid_module(self):

        with self.assertRaises(ValidationError):
            self.create_log(module="unknown")

    def test_invalid_action(self):

        with self.assertRaises(ValidationError):
            self.create_log(action="unknown")

    def test_invalid_outcome(self):

        with self.assertRaises(ValidationError):
            self.create_log(outcome="unknown")

    def test_empty_entity_type(self):

        with self.assertRaises(ValidationError):
            self.create_log(entity_type="")

    def test_oversized_entity_type(self):

        with self.assertRaises(ValidationError):
            self.create_log(entity_type="x" * 101)

    def test_oversized_entity_id(self):

        with self.assertRaises(ValidationError):
            self.create_log(entity_id="x" * 101)

    def test_sensitive_previous_state(self):

        with self.assertRaises(ValidationError):
            self.create_log(
                previous_state={
                    "password": "example",
                },
            )

    def test_sensitive_new_state(self):

        with self.assertRaises(ValidationError):
            self.create_log(
                new_state={
                    "access_token": "example",
                },
            )

    def test_sensitive_metadata(self):

        with self.assertRaises(ValidationError):
            self.create_log(
                metadata={
                    "api_key": "example",
                },
            )

    def test_system_generated_audit(self):

        log = self.create_log(actor=None)

        self.assertIsNone(log.actor)

    def test_customer_own_order_audit(self):

        log = self.create_log(actor=self.customer)

        self.assertEqual(
            log.actor_id,
            self.customer.id,
        )

    def test_other_customer_rejected(self):

        with self.assertRaises(ValidationError):
            self.create_log(
                actor=self.other_customer,
            )

    def test_inactive_actor_rejected(self):

        self.customer.is_active = False

        with self.assertRaises(ValidationError):
            self.create_log(actor=self.customer)

    def test_link_integration_event(self):

        event = self.create_event()

        log = self.create_log(
            integration_event=event,
        )

        self.assertEqual(
            log.integration_event_id,
            event.id,
        )

    def test_mismatched_event_order_rejected(self):

        event = self.create_event(
            order=self.other_order,
        )

        with self.assertRaises(ValidationError):
            self.create_log(
                integration_event=event,
            )

    def test_inactive_event_rejected(self):

        event = self.create_event()

        event.is_active = False
        event.save(update_fields=["is_active"])

        with self.assertRaises(ValidationError):
            self.create_log(
                integration_event=event,
            )

    def test_admin_can_retrieve_order_logs(self):

        self.create_log()

        logs = TransactionAuditService.get_order_logs(
            actor=self.admin,
            order_id=self.order.id,
        )

        self.assertEqual(logs.count(), 1)

    def test_customer_cannot_retrieve_audit_logs(self):

        self.create_log()

        with self.assertRaises(ValidationError):
            TransactionAuditService.get_order_logs(
                actor=self.customer,
                order_id=self.order.id,
            )

    def test_get_event_logs(self):

        event = self.create_event()

        self.create_log(integration_event=event)

        logs = TransactionAuditService.get_event_logs(
            actor=self.admin,
            event_id=event.id,
        )

        self.assertEqual(logs.count(), 1)

    def test_get_failed_logs(self):

        self.create_log(outcome="success")
        self.create_log(outcome="failed")

        logs = TransactionAuditService.get_failed_logs(
            actor=self.admin,
        )

        self.assertEqual(logs.count(), 1)
        self.assertEqual(logs.first().outcome, "failed")

    def test_get_module_logs(self):

        self.create_log(module="orders")
        self.create_log(module="payments")

        logs = TransactionAuditService.get_module_logs(
            actor=self.admin,
            module="payments",
        )

        self.assertEqual(logs.count(), 1)

    def test_order_audit_summary(self):

        self.create_log(outcome="success")
        self.create_log(outcome="success")
        self.create_log(outcome="failed")
        self.create_log(outcome="pending")
        self.create_log(outcome="skipped")

        summary = (
            TransactionAuditService.get_order_audit_summary(
                actor=self.admin,
                order_id=self.order.id,
            )
        )

        self.assertEqual(summary["total_logs"], 5)
        self.assertEqual(summary["successful_operations"], 2)
        self.assertEqual(summary["failed_operations"], 1)
        self.assertEqual(summary["pending_operations"], 1)
        self.assertEqual(summary["skipped_operations"], 1)
        self.assertEqual(summary["success_rate"], 40.0)

    def test_empty_audit_summary(self):

        summary = (
            TransactionAuditService.get_order_audit_summary(
                actor=self.admin,
                order_id=self.order.id,
            )
        )

        self.assertEqual(summary["total_logs"], 0)
        self.assertEqual(summary["success_rate"], 0)

    def test_deleted_logs_excluded(self):

        log = self.create_log()

        log.is_deleted = True
        log.save(update_fields=["is_deleted"])

        logs = TransactionAuditService.get_order_logs(
            actor=self.admin,
            order_id=self.order.id,
        )

        self.assertEqual(logs.count(), 0)

    def test_inactive_logs_excluded(self):

        log = self.create_log()

        log.is_active = False
        log.save(update_fields=["is_active"])

        logs = TransactionAuditService.get_order_logs(
            actor=self.admin,
            order_id=self.order.id,
        )

        self.assertEqual(logs.count(), 0)

    def test_invalid_audit_does_not_create_record(self):

        with self.assertRaises(ValidationError):
            self.create_log(
                metadata={"password": "example"},
            )

        self.assertEqual(
            TransactionAuditLog.objects.count(),
            0,
        )
