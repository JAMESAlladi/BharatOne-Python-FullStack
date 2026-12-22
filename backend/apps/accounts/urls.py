"""
BharatOne - Authentication URL Configuration

Defines REST API endpoints for authentication,
user registration and account management.

Project: BharatOne
Developer: James Alladi
Framework: Django REST Framework
License: MIT
"""

from django.urls import path

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

from .views import (
    UserRegistrationView,
    UserProfileView,
    ChangePasswordView,
    UserLogoutView,
    AccountStatusView,
)


# Application namespace
app_name = "accounts"


urlpatterns = [

    # ==========================================
    # USER REGISTRATION
    # ==========================================

    path(
        "register/",
        UserRegistrationView.as_view(),
        name="register",
    ),

    # ==========================================
    # JWT AUTHENTICATION
    # ==========================================

    path(
        "login/",
        TokenObtainPairView.as_view(),
        name="login",
    ),

    path(
        "token/refresh/",
        TokenRefreshView.as_view(),
        name="token_refresh",
    ),

    path(
        "token/verify/",
        TokenVerifyView.as_view(),
        name="token_verify",
    ),

    # ==========================================
    # USER PROFILE MANAGEMENT
    # ==========================================

    path(
        "profile/",
        UserProfileView.as_view(),
        name="profile",
    ),

    # ==========================================
    # PASSWORD MANAGEMENT
    # ==========================================

    path(
        "change-password/",
        ChangePasswordView.as_view(),
        name="change_password",
    ),

    # ==========================================
    # USER LOGOUT
    # ==========================================

    path(
        "logout/",
        UserLogoutView.as_view(),
        name="logout",
    ),

    # ==========================================
    # ACCOUNT STATUS
    # ==========================================

    path(
        "status/",
        AccountStatusView.as_view(),
        name="account_status",
    ),

]
