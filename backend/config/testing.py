"""
BharatOne - Automated Testing Settings

Isolated database, cache, email and security
configuration for automated testing and CI/CD.

Project: BharatOne
Developer: James Alladi
Framework: Django REST Framework
License: MIT
"""

import os
from datetime import timedelta

# Test-only signing key.
os.environ["SECRET_KEY"] = (
    "bharatone-test-only-key-not-for-production-2027"
)

from .settings import *


# ==========================================
# TESTING ENVIRONMENT
# ==========================================

DEBUG = False

ENVIRONMENT = "testing"

ALLOWED_HOSTS = [
    "testserver",
    "localhost",
    "127.0.0.1",
]


# ==========================================
# ISOLATED DATABASE CONFIGURATION
# ==========================================

if os.getenv("TEST_USE_POSTGRES", "False").lower() == "true":

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",

            "NAME": "bharatone_ci",

            "USER": os.getenv(
                "TEST_DB_USER",
                "postgres",
            ),

            "PASSWORD": os.getenv(
                "TEST_DB_PASSWORD",
                "",
            ),

            "HOST": os.getenv(
                "TEST_DB_HOST",
                "127.0.0.1",
            ),

            "PORT": os.getenv(
                "TEST_DB_PORT",
                "5432",
            ),

            "CONN_MAX_AGE": 0,

            "TEST": {
                "NAME": "test_bharatone_ci",
            },
        }
    }

else:

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",

            "NAME": ":memory:",

            "TEST": {
                "NAME": ":memory:",
            },
        }
    }


# ==========================================
# ISOLATED CACHE
# ==========================================

CACHES = {
    "default": {
        "BACKEND": (
            "django.core.cache.backends.locmem.LocMemCache"
        ),

        "LOCATION": "bharatone-testing-cache",

        "TIMEOUT": 300,

        "KEY_PREFIX": "bharatone_test",
    }
}


# ==========================================
# TEST PASSWORD HASHING
# ==========================================

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]


# ==========================================
# TEST EMAIL CONFIGURATION
# ==========================================

EMAIL_BACKEND = (
    "django.core.mail.backends.locmem.EmailBackend"
)

DEFAULT_FROM_EMAIL = "testing@example.com"


# ==========================================
# JWT TEST CONFIGURATION
# ==========================================

SIMPLE_JWT = {
    **SIMPLE_JWT,

    "ACCESS_TOKEN_LIFETIME": timedelta(
        minutes=30
    ),

    "REFRESH_TOKEN_LIFETIME": timedelta(
        days=7
    ),

    "ROTATE_REFRESH_TOKENS": True,

    "BLACKLIST_AFTER_ROTATION": True,

    "UPDATE_LAST_LOGIN": False,

    "SIGNING_KEY": SECRET_KEY,
}


# ==========================================
# CELERY TEST CONFIGURATION
# ==========================================

CELERY_BROKER_URL = "memory://"

CELERY_RESULT_BACKEND = "cache+memory://"

CELERY_TASK_ALWAYS_EAGER = True

CELERY_TASK_EAGER_PROPAGATES = True


# ==========================================
# TEST FILE STORAGE
# ==========================================

STORAGES = {
    "default": {
        "BACKEND": (
            "django.core.files.storage.InMemoryStorage"
        ),
    },

    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
        ),
    },
}


# ==========================================
# TEST SECURITY CONFIGURATION
# ==========================================

SECURE_SSL_REDIRECT = False

SESSION_COOKIE_SECURE = False

CSRF_COOKIE_SECURE = False

SECURE_HSTS_SECONDS = 0

SECURE_HSTS_INCLUDE_SUBDOMAINS = False

SECURE_HSTS_PRELOAD = False


# ==========================================
# TEST SESSION CONFIGURATION
# ==========================================

SESSION_ENGINE = (
    "django.contrib.sessions.backends.db"
)


# ==========================================
# TEST LOGGING CONFIGURATION
# ==========================================

LOGGING = {
    "version": 1,

    "disable_existing_loggers": False,

    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
        },
    },

    "root": {
        "handlers": ["console"],

        "level": "WARNING",
    },
}


# ==========================================
# TEST RUNNER
# ==========================================

TEST_RUNNER = (
    "django.test.runner.DiscoverRunner"
)


# ==========================================
# TESTING SETTINGS COMPLETE
# ==========================================
