"""
BharatOne - Accounts Application

This application is responsible for user
authentication, authorization and account
management.

Project: BharatOne
Developer: James Alladi
Framework: Django REST Framework
License: MIT
"""

# Application metadata
__version__ = "0.1.0"
__author__ = "James Alladi"
__app_name__ = "accounts"


# Planned account features
ACCOUNT_FEATURES = (
    "user_registration",
    "user_login",
    "user_logout",
    "user_profile",
    "password_management",
    "email_verification",
    "jwt_authentication",
    "role_based_access_control",
    "user_address_management",
    "account_security",
)


# Proposed user roles
USER_ROLES = (
    "customer",
    "seller",
    "employer",
    "restaurant_manager",
    "hotel_manager",
    "healthcare_provider",
    "support_agent",
    "administrator",
)


# Application description
APP_DESCRIPTION = (
    "Authentication, authorization and "
    "user account management for BharatOne."
)
