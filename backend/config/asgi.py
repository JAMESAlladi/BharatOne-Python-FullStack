"""
BharatOne - ASGI Configuration.

Asynchronous Server Gateway Interface for
the BharatOne enterprise backend.

Planned real-time features:
    - Live customer support
    - Real-time notifications
    - Order tracking
    - Delivery tracking
    - AI chatbot communication
"""

import os

from django.core.asgi import get_asgi_application


# Configure Django settings module
os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "config.settings"
)


# Initialize ASGI application
application = get_asgi_application()
