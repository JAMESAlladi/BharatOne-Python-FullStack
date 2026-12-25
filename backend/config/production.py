"""BharatOne production configuration."""

import os
from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured

# Require explicitly supplied deployment environment variables.
deployment_env = dict(os.environ)

from .settings import *


def required_env(name):
    value = deployment_env.get(name, "").strip()

    if not value:
        raise ImproperlyConfigured(
            f"{name} is required in production."
        )

    return value


def https_origins(name):
    origins = [
        value.strip()
        for value in required_env(name).split(",")
        if value.strip()
    ]

    if not origins:
        raise ImproperlyConfigured(
            f"At least one HTTPS origin is required in {name}."
        )

    for origin in origins:
        parsed = urlsplit(origin)

        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.path
            or parsed.query
            or parsed.fragment
            or "*" in origin
        ):
            raise ImproperlyConfigured(
                f"Invalid HTTPS origin in {name}."
            )

    return origins


ENVIRONMENT = "production"

DEBUG = False

SECRET_KEY = required_env("SECRET_KEY")
JWT_SIGNING_KEY = required_env("JWT_SIGNING_KEY")

for key in (SECRET_KEY, JWT_SIGNING_KEY):
    if len(key) < 50 or len(set(key)) < 10:
        raise ImproperlyConfigured(
            "Deployment signing keys must be strong."
        )

if SECRET_KEY == JWT_SIGNING_KEY:
    raise ImproperlyConfigured(
        "Use separate Django and JWT signing keys."
    )

ALLOWED_HOSTS = [
    host.strip()
    for host in required_env("ALLOWED_HOSTS").split(",")
    if host.strip()
]

if not ALLOWED_HOSTS or any(
    "*" in host
    or host.startswith(".")
    or "/" in host
    for host in ALLOWED_HOSTS
):
    raise ImproperlyConfigured(
        "Explicit production hostnames are required."
    )

CORS_ALLOWED_ORIGINS = https_origins("CORS_ALLOWED_ORIGINS")
CSRF_TRUSTED_ORIGINS = https_origins("CSRF_TRUSTED_ORIGINS")

CORS_ALLOW_ALL_ORIGINS = False

SIMPLE_JWT = {
    **SIMPLE_JWT,
    "SIGNING_KEY": JWT_SIGNING_KEY,
}

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": required_env("DB_NAME"),
        "USER": required_env("DB_USER"),
        "PASSWORD": required_env("DB_PASSWORD"),
        "HOST": required_env("DB_HOST"),
        "PORT": deployment_env.get("DB_PORT", "5432"),
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
        "OPTIONS": {
            "connect_timeout": 10,
            "sslmode": "verify-full",
            "sslrootcert": required_env("DB_SSLROOTCERT"),
        },
    }
}

REDIS_URL = required_env("REDIS_URL")

if urlsplit(REDIS_URL).scheme != "rediss":
    raise ImproperlyConfigured(
        "Production Redis must use TLS."
    )

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
        "TIMEOUT": 300,
        "KEY_PREFIX": "bharatone_production",
    }
}

SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

SECURE_HSTS_SECONDS = 300
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False

SECURE_PROXY_SSL_HEADER = None

# Live and test gateway operations are disabled in production.
RAZORPAY_ENABLED = False
RAZORPAY_SANDBOX_CHECKOUT_ENABLED = False
RAZORPAY_TEST_MODE = True
RAZORPAY_KEY_ID = ""
RAZORPAY_KEY_SECRET = ""
RAZORPAY_WEBHOOK_SECRET = ""
