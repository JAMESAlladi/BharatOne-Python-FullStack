"""
BharatOne - WSGI Configuration.

Web Server Gateway Interface for deploying
the BharatOne Django backend.

Supported deployment environments:
    - Gunicorn
    - Apache
    - Docker
    - AWS
"""

import os

from django.core.wsgi import get_wsgi_application


# Configure Django settings module
os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "config.settings"
)


# Initialize WSGI application
application = get_wsgi_application()
