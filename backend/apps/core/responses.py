"""
BharatOne - API Response Utilities

Provides standardized JSON responses
for BharatOne REST APIs.

Project: BharatOne
Developer: James Alladi
License: MIT
"""

from rest_framework import status
from rest_framework.response import Response


# ==========================================
# SUCCESS RESPONSE
# ==========================================

def success_response(
    data=None,
    message="Request completed successfully.",
    status_code=status.HTTP_200_OK,
):
    """Return a standardized success response."""

    return Response(
        {
            "success": True,
            "message": message,
            "data": data,
        },
        status=status_code,
    )


# ==========================================
# ERROR RESPONSE
# ==========================================

def error_response(
    message="An error occurred.",
    errors=None,
    status_code=status.HTTP_400_BAD_REQUEST,
):
    """Return a standardized error response."""

    return Response(
        {
            "success": False,
            "message": message,
            "errors": errors,
        },
        status=status_code,
    )


# ==========================================
# CREATED RESPONSE
# ==========================================

def created_response(
    data=None,
    message="Resource created successfully.",
):
    """Return an HTTP 201 response."""

    return success_response(
        data=data,
        message=message,
        status_code=status.HTTP_201_CREATED,
    )


# ==========================================
# NOT FOUND RESPONSE
# ==========================================

def not_found_response(
    message="Resource not found.",
):
    """Return an HTTP 404 response."""

    return error_response(
        message=message,
        status_code=status.HTTP_404_NOT_FOUND,
    )


# ==========================================
# FORBIDDEN RESPONSE
# ==========================================

def forbidden_response(
    message="Permission denied.",
):
    """Return an HTTP 403 response."""

    return error_response(
        message=message,
        status_code=status.HTTP_403_FORBIDDEN,
    )


# ==========================================
# VALIDATION ERROR RESPONSE
# ==========================================

def validation_error_response(
    errors=None,
    message="Validation failed.",
):
    """Return an HTTP 400 validation response."""

    return error_response(
        message=message,
        errors=errors,
        status_code=status.HTTP_400_BAD_REQUEST,
    )


# ==========================================
# SERVER ERROR RESPONSE
# ==========================================

def server_error_response():
    """Return a safe HTTP 500 response."""

    return error_response(
        message="An internal server error occurred.",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


# ==========================================
# NO CONTENT RESPONSE
# ==========================================

def no_content_response():
    """Return an HTTP 204 response without a body."""

    return Response(
        status=status.HTTP_204_NO_CONTENT,
    )
