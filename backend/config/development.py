"""
BharatOne - Development Environment Settings

PostgreSQL database configuration, Redis caching,
logging and local development settings.

Project: BharatOne
Developer: James Alladi
Framework: Django
Database: PostgreSQL
License: MIT
"""

import os

from .settings import *


# ==========================================
# DEVELOPMENT CONFIGURATION
# ==========================================

DEBUG = True

ENVIRONMENT = "development"

ALLOWED_HOSTS = [
    "localhost",
    "127.0.0.1",
    "[::1]",
]


# ==========================================
# POSTGRESQL DATABASE
# ==========================================

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",

        "NAME": os.getenv(
            "DB_NAME",
            "bharatone_db",
        ),

        "USER": os.getenv(
            "DB_USER",
            "postgres",
        ),

        "PASSWORD": os.getenv(
            "DB_PASSWORD",
            "",
        ),

        "HOST": os.getenv(
            "DB_HOST",
            "localhost",
        ),

        "PORT": os.getenv(
            "DB_PORT",
            "5432",
        ),

        "CONN_MAX_AGE": 60,

        "CONN_HEALTH_CHECKS": True,

        "OPTIONS": {
            "connect_timeout": 10,
        },
    }
}


# ==========================================
# CACHE CONFIGURATION
# ==========================================

if os.getenv("USE_REDIS_CACHE", "False").lower() == "true":

    CACHES = {
        "default": {
            "BACKEND": (
                "django.core.cache.backends.redis.RedisCache"
            ),

            "LOCATION": os.getenv(
                "REDIS_URL",
                "redis://localhost:6379/0",
            ),

            "TIMEOUT": 300,

            "KEY_PREFIX": "bharatone_dev",
        }
    }

else:

    CACHES = {
        "default": {
            "BACKEND": (
                "django.core.cache.backends.locmem.LocMemCache"
            ),

            "LOCATION": "bharatone-development-cache",

            "TIMEOUT": 300,
        }
    }


# ==========================================
# EMAIL CONFIGURATION
# ==========================================

EMAIL_BACKEND = (
    "django.core.mail.backends.console.EmailBackend"
)

DEFAULT_FROM_EMAIL = "noreply@example.com"


# ==========================================
# FRONTEND CONFIGURATION
# ==========================================

CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

CSRF_TRUSTED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


# ==========================================
# LOCAL DEVELOPMENT SECURITY
# ==========================================

SECURE_SSL_REDIRECT = False

SESSION_COOKIE_SECURE = False

CSRF_COOKIE_SECURE = False

SECURE_HSTS_SECONDS = 0

SECURE_HSTS_INCLUDE_SUBDOMAINS = False

SECURE_HSTS_PRELOAD = False


# ==========================================
# LOGGING CONFIGURATION
# ==========================================

LOGGING = {
    "version": 1,

    "disable_existing_loggers": False,

    "formatters": {
        "verbose": {
            "format": (
                "{levelname} {asctime} "
                "{name} {message}"
            ),

            "style": "{",
        },

        "simple": {
            "format": "{levelname} {message}",

            "style": "{",
        },
    },

    "handlers": {
        "console": {
            "class": "logging.StreamHandler",

            "formatter": "verbose",
        },
    },

    "root": {
        "handlers": ["console"],

        "level": "INFO",
    },

    "loggers": {
        "django": {
            "handlers": ["console"],

            "level": "INFO",

            "propagate": False,
        },

        "django.request": {
            "handlers": ["console"],

            "level": "WARNING",

            "propagate": False,
        },

        "apps": {
            "handlers": ["console"],

            "level": "DEBUG",

            "propagate": False,
        },
    },
}


# ==========================================
# DEVELOPMENT SETTINGS COMPLETE
# ==========================================
