
"""
Tests for centralized integration validators.
"""

import uuid

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from apps.integrations.validators import (
    validate_amount,
    validate_currency,
    validate_module,
    validate_event_type,
    validate_event_status,
    validate_event_transition,
    validate_idempotency_key,
    validate_payload,
    validate_retry_count,
    validate_text,
    validate_audit_action,
    validate_audit_outcome,
)


class IntegrationValidatorTests(SimpleTestCase):

    def test_valid_amount(self):
        self.assertEqual(
            validate_amount("1500.50"),
            Decimal("1500.50"),
        )

    def test_zero_amount(self):
        self.assertEqual(
            validate_amount("0"),
            Decimal("0.00"),
        )

    def test_negative_amount(self):
        with self.assertRaises(ValidationError):
            validate_amount("-100")

    def test_zero_amount_not_allowed(self):
        with self.assertRaises(ValidationError):
            validate_amount("0", allow_zero=False)

    def test_float_amount_rejected(self):
        with self.assertRaises(ValidationError):
            validate_amount(10.25)

    def test_boolean_amount_rejected(self):
        with self.assertRaises(ValidationError):
            validate_amount(True)

    def test_invalid_decimal_precision(self):
        with self.assertRaises(ValidationError):
            validate_amount("10.999")

    def test_non_finite_amount(self):
        for value in ["NaN", "Infinity", "-Infinity"]:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    validate_amount(value)

    def test_valid_currency(self):
        self.assertEqual(
            validate_currency("INR"),
            "INR",
        )

    def test_invalid_currency(self):
        with self.assertRaises(ValidationError):
            validate_currency("USD")

    def test_valid_module(self):
        self.assertEqual(
            validate_module("payments"),
            "payments",
        )

    def test_invalid_module(self):
        with self.assertRaises(ValidationError):
            validate_module("unknown")

    def test_valid_event_type(self):
        self.assertEqual(
            validate_event_type("order_created"),
            "order_created",
        )

    def test_invalid_event_type(self):
        with self.assertRaises(ValidationError):
            validate_event_type("unknown_event")

    def test_valid_event_status(self):
        self.assertEqual(
            validate_event_status("pending"),
            "pending",
        )

    def test_invalid_event_status(self):
        with self.assertRaises(ValidationError):
            validate_event_status("unknown")

    def test_valid_event_transition(self):
        self.assertEqual(
            validate_event_transition(
                "pending",
                "processing",
            ),
            "processing",
        )

    def test_invalid_event_transition(self):
        with self.assertRaises(ValidationError):
            validate_event_transition(
                "pending",
                "completed",
            )

    def test_completed_event_is_terminal(self):
        with self.assertRaises(ValidationError):
            validate_event_transition(
                "completed",
                "processing",
            )

    def test_valid_idempotency_key(self):
        key = uuid.uuid4()

        self.assertEqual(
            validate_idempotency_key(str(key)),
            key,
        )

    def test_invalid_idempotency_key(self):
        with self.assertRaises(ValidationError):
            validate_idempotency_key("invalid")

    def test_empty_uuid_rejected(self):
        with self.assertRaises(ValidationError):
            validate_idempotency_key(
                uuid.UUID(int=0)
            )

    def test_valid_payload(self):
        payload = {
            "status": "confirmed",
            "amount": "500.00",
        }

        self.assertEqual(
            validate_payload(payload),
            payload,
        )

    def test_sensitive_payload_rejected(self):
        with self.assertRaises(ValidationError):
            validate_payload({
                "password": "example",
            })

    def test_nested_sensitive_payload_rejected(self):
        with self.assertRaises(ValidationError):
            validate_payload({
                "details": [
                    {"access_token": "example"}
                ]
            })

    def test_non_dictionary_payload(self):
        with self.assertRaises(ValidationError):
            validate_payload(["invalid"])

    def test_oversized_payload(self):
        with self.assertRaises(ValidationError):
            validate_payload({
                "description": "x" * 70000,
            })

    def test_invalid_json_value(self):
        with self.assertRaises(ValidationError):
            validate_payload({
                "amount": Decimal("100.00"),
            })

    def test_valid_retry_count(self):
        self.assertEqual(
            validate_retry_count(2, 3),
            2,
        )

    def test_retry_limit_exceeded(self):
        with self.assertRaises(ValidationError):
            validate_retry_count(4, 3)

    def test_negative_retry_count(self):
        with self.assertRaises(ValidationError):
            validate_retry_count(-1, 3)

    def test_boolean_retry_count(self):
        with self.assertRaises(ValidationError):
            validate_retry_count(True, 3)

    def test_valid_text(self):
        self.assertEqual(
            validate_text("  BharatOne  "),
            "BharatOne",
        )

    def test_required_text(self):
        with self.assertRaises(ValidationError):
            validate_text("", required=True)

    def test_oversized_text(self):
        with self.assertRaises(ValidationError):
            validate_text("x" * 1001)

    def test_valid_audit_action(self):
        self.assertEqual(
            validate_audit_action("reconcile"),
            "reconcile",
        )

    def test_invalid_audit_action(self):
        with self.assertRaises(ValidationError):
            validate_audit_action("unknown")

    def test_valid_audit_outcome(self):
        self.assertEqual(
            validate_audit_outcome("success"),
            "success",
        )

    def test_invalid_audit_outcome(self):
        with self.assertRaises(ValidationError):
            validate_audit_outcome("unknown")
