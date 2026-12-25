"""Private staging configuration behind a trusted HTTPS proxy."""

from .production import *

SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https",
)

RAZORPAY_ENABLED = False

CELERY_BROKER_URL = required_env("CELERY_BROKER_URL")
CELERY_RESULT_ACCEPT_CONTENT = ["json"]
CELERY_WORKER_ENABLE_REMOTE_CONTROL = False
