"""
BharatOne Centralized Exception Handling.
"""

import logging

from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Handle API exceptions while preserving
    existing response formats and status codes.
    """

    response = exception_handler(exc, context)

    if response is not None:

        if response.status_code >= 500:
            logger.error(
                "API server error: %s",
                type(exc).__name__,
            )

        return response

    logger.error(
        "Unhandled API exception: %s",
        type(exc).__name__,
    )

    return None
