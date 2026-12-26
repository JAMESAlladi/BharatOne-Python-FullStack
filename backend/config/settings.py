"""
BharatOne - Django Backend Settings.
"""

import os
from pathlib import Path
from datetime import timedelta

from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured


# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables
load_dotenv(BASE_DIR.parent / ".env")


# =====================================
# SECURITY CONFIGURATION
# =====================================

DEBUG = os.getenv("DEBUG", "False").lower() == "true"

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise ImproperlyConfigured(
        "SECRET_KEY environment variable is required."
    )

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv(
        "ALLOWED_HOSTS", "localhost,127.0.0.1"
    ).split(",")
    if host.strip()
]


# =====================================
# INSTALLED APPLICATIONS
# =====================================

INSTALLED_APPS = [
    # Django applications
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Third-party applications
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "django_filters",
    "drf_spectacular",

    "apps.accounts.apps.AccountsConfig",
    "apps.core.apps.CoreConfig",
    "apps.products.apps.ProductsConfig",
    "apps.cart.apps.CartConfig",
    "apps.orders.apps.OrdersConfig",
    "apps.payments.apps.PaymentsConfig",
    "apps.shipping.apps.ShippingConfig",
    "apps.integrations.apps.IntegrationsConfig",
    
]

# ==========================================
# BHARATONE USER AUTHENTICATION
# ==========================================

AUTH_USER_MODEL = "accounts.User"

AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
]

LOGIN_URL = "/admin/login/"

LOGIN_REDIRECT_URL = "/"

LOGOUT_REDIRECT_URL = "/"


# =====================================
# MIDDLEWARE CONFIGURATION
# =====================================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# =====================================
# URL CONFIGURATION
# =====================================

ROOT_URLCONF = "config.urls"

WSGI_APPLICATION = "config.wsgi.application"

ASGI_APPLICATION = "config.asgi.application"


# =====================================
# TEMPLATE CONFIGURATION
# =====================================

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


# =====================================
# DATABASE CONFIGURATION
# =====================================

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("DB_NAME", "bharatone_db"),
        "USER": os.getenv("DB_USER", "postgres"),
        "PASSWORD": os.getenv("DB_PASSWORD", ""),
        "HOST": os.getenv("DB_HOST", "localhost"),
        "PORT": os.getenv("DB_PORT", "5432"),
    }
}


# ==========================================
# PASSWORD SECURITY
# ==========================================

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
        "OPTIONS": {
            "min_length": 12,
        },
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]


# ==========================================
# DJANGO REST FRAMEWORK
# ==========================================

REST_FRAMEWORK = {
    "EXCEPTION_HANDLER": "apps.core.exceptions.custom_exception_handler",

    
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication."
        "JWTAuthentication",
    ),

    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),

    "DEFAULT_PAGINATION_CLASS": (
        "rest_framework.pagination.PageNumberPagination"
    ),

    "PAGE_SIZE": 20,

    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),

    "DEFAULT_SCHEMA_CLASS": (
        "drf_spectacular.openapi.AutoSchema"
    ),

    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ),

    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/minute",
        "user": "300/minute",
    },
}


# ==========================================
# JWT AUTHENTICATION CONFIGURATION
# ==========================================

SIMPLE_JWT = {
    # Token lifetime
    "ACCESS_TOKEN_LIFETIME": timedelta(
        minutes=int(
            os.getenv(
                "JWT_ACCESS_TOKEN_LIFETIME",
                "30",
            )
        )
    ),

    "REFRESH_TOKEN_LIFETIME": timedelta(
        days=int(
            os.getenv(
                "JWT_REFRESH_TOKEN_LIFETIME",
                "7",
            )
        )
    ),

    # Refresh token security
    "ROTATE_REFRESH_TOKENS": True,

    "BLACKLIST_AFTER_ROTATION": True,

    "UPDATE_LAST_LOGIN": False,

    # Token signing
    "ALGORITHM": "HS256",

    "SIGNING_KEY": os.getenv(
        "JWT_SIGNING_KEY"
    ) or SECRET_KEY,

    # Authorization header
    "AUTH_HEADER_TYPES": ("Bearer",),

    "AUTH_HEADER_NAME": "HTTP_AUTHORIZATION",

    # User identification
    "USER_ID_FIELD": "id",

    "USER_ID_CLAIM": "user_id",

    # Token configuration
    "AUTH_TOKEN_CLASSES": (
        "rest_framework_simplejwt.tokens.AccessToken",
    ),

    "TOKEN_TYPE_CLAIM": "token_type",

    "JTI_CLAIM": "jti",
}


# =====================================
# API DOCUMENTATION
# =====================================

SPECTACULAR_SETTINGS = {
    "TITLE": "BharatOne API",
    "DESCRIPTION": "Enterprise Digital Services Platform",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,

    "ENUM_NAME_OVERRIDES": {
        "OrderStatusEnum":
            "apps.orders.models.Order.OrderStatus",

        "OrderPaymentStatusEnum":
            "apps.orders.models.Order.PaymentStatus",

        "OrderPaymentMethodEnum":
            "apps.orders.models.Order.PaymentMethod",

        "PaymentTransactionStatusEnum":
            "apps.payments.models.PaymentTransaction.PaymentStatus",

        "GatewayPaymentMethodEnum":
            "apps.payments.models.PaymentTransaction.PaymentMethod",

        "PaymentAttemptStatusEnum":
            "apps.payments.models.PaymentAttempt.AttemptStatus",

        "PaymentRefundStatusEnum":
            "apps.payments.models.PaymentRefund.RefundStatus",

        "PaymentWebhookStatusEnum":
            "apps.payments.models.PaymentWebhookEvent.EventStatus",

        "ShipmentStatusEnum":
            "apps.shipping.models.Shipment.ShipmentStatus",

        "ShippingTypeEnum":
            "apps.shipping.models.Shipment.ShippingType",

        "DeliveryAssignmentStatusEnum":
            "apps.shipping.models.DeliveryAssignment.AssignmentStatus",
    },
}


# =====================================
# CORS CONFIGURATION
# =====================================

CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:5173"
    ).split(",")
    if origin.strip()
]


# =====================================
# INTERNATIONALIZATION
# =====================================

LANGUAGE_CODE = "en-us"

TIME_ZONE = "Asia/Kolkata"

USE_I18N = True

USE_TZ = True


# =====================================
# STATIC AND MEDIA FILES
# =====================================

STATIC_URL = "/static/"

STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"

MEDIA_ROOT = BASE_DIR / "media"


# =====================================
# DEFAULT PRIMARY KEY
# =====================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# =====================================
# REDIS AND CELERY CONFIGURATION
# =====================================

CELERY_BROKER_URL = os.getenv(
    "REDIS_URL",
    "redis://localhost:6379/0"
)

CELERY_RESULT_BACKEND = os.getenv(
    "CELERY_RESULT_BACKEND",
    "redis://localhost:6379/1"
)

CELERY_ACCEPT_CONTENT = ["json"]

CELERY_TASK_SERIALIZER = "json"

CELERY_RESULT_SERIALIZER = "json"

CELERY_TIMEZONE = TIME_ZONE


# =====================================
# PRODUCTION SECURITY
# =====================================

if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_CONTENT_TYPE_NOSNIFF = True

X_FRAME_OPTIONS = "DENY"

# ==========================================================
# BHARATONE PAYMENT GATEWAY CONFIGURATION
# ==========================================================

RAZORPAY_ENABLED = (
    os.getenv("RAZORPAY_ENABLED", "False").lower() == "true"
)

RAZORPAY_SANDBOX_CHECKOUT_ENABLED = (
    os.getenv(
        "RAZORPAY_SANDBOX_CHECKOUT_ENABLED",
        "False",
    ).lower() == "true"
)

RAZORPAY_KEY_ID = os.getenv(
    "RAZORPAY_KEY_ID",
    "",
)

RAZORPAY_KEY_SECRET = os.getenv(
    "RAZORPAY_KEY_SECRET",
    "",
)

RAZORPAY_WEBHOOK_SECRET = os.getenv(
    "RAZORPAY_WEBHOOK_SECRET",
    "",
)

RAZORPAY_TEST_MODE = True

RAZORPAY_CURRENCY = "INR"

RAZORPAY_TIMEOUT = 30


# ==========================================================
# PAYMENT MANAGEMENT SETTINGS
# ==========================================================

PAYMENT_SETTINGS = {
    "DEFAULT_GATEWAY": "razorpay",
    "DEFAULT_CURRENCY": "INR",
    "TEST_MODE": True,
    "MIN_AMOUNT": "1.00",
    "MAX_AMOUNT": "500000.00",
    "MAX_PAYMENT_ATTEMPTS": 5,
    "MAX_WEBHOOK_RETRIES": 5,
    "PAYMENT_EXPIRY_MINUTES": 30,
    "SUPPORTED_METHODS": [
        "upi",
        "card",
        "net_banking",
        "wallet",
    ],
    "SUPPORTED_WEBHOOK_EVENTS": [
        "payment.authorized",
        "payment.captured",
        "payment.failed",
        "order.paid",
        "refund.created",
        "refund.processed",
        "refund.failed",
    ],
}


# ==========================================================
# PAYMENT SECURITY CONFIGURATION
# ==========================================================

PAYMENT_SECURITY = {
    "VERIFY_PAYMENT_SIGNATURE": True,
    "VERIFY_WEBHOOK_SIGNATURE": True,
    "VERIFY_PAYMENT_AMOUNT": True,
    "VERIFY_PAYMENT_CURRENCY": True,
    "VERIFY_ORDER_OWNERSHIP": True,
    "ALLOW_LIVE_PAYMENTS": False,
    "STORE_SENSITIVE_PAYMENT_DATA": False,
}


# ==========================================================
# RAZORPAY CONFIGURATION VALIDATION
# ==========================================================

if RAZORPAY_ENABLED:
    from django.core.exceptions import ImproperlyConfigured

    if not RAZORPAY_KEY_ID.startswith("rzp_test_"):
        raise ImproperlyConfigured(
            "Only Razorpay test-mode keys are supported."
        )

    if not RAZORPAY_KEY_SECRET:
        raise ImproperlyConfigured(
            "Razorpay key secret is required."
        )

    if not RAZORPAY_WEBHOOK_SECRET:
        raise ImproperlyConfigured(
            "Razorpay webhook secret is required."
        )
