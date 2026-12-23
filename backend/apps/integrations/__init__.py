"""
BharatOne Advanced Integration System.

Coordinates order, payment, inventory, and shipping
operations across backend applications.
"""

APP_NAME = "BharatOne Integration System"
APP_VERSION = "1.0.0"
APP_AUTHOR = "James Alladi"

SUPPORTED_MODULES = (
    "accounts",
    "products",
    "cart",
    "orders",
    "payments",
    "shipping",
)

SUPPORTED_CURRENCIES = ("INR",)
SUPPORTED_COUNTRIES = ("IN",)

INTEGRATION_ENVIRONMENT = "development"

INTEGRATION_EVENT_TYPES = (
    "order_created",
    "order_confirmed",
    "order_cancelled",
    "payment_captured",
    "payment_failed",
    "refund_processed",
    "inventory_reserved",
    "inventory_confirmed",
    "inventory_released",
    "shipment_created",
    "shipment_delivered",
    "shipment_cancelled",
    "cod_payment_collected",
)

INTEGRATION_EVENT_STATUSES = (
    "pending",
    "processing",
    "completed",
    "failed",
)

MAX_INTEGRATION_RETRIES = 3
