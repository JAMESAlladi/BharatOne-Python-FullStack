"""
BharatOne - Main URL Configuration.

Central routing system for the enterprise
digital services platform.
"""
from django.urls import path, include
from django.contrib import admin
from django.urls import include, path
from django.http import JsonResponse
from django.conf import settings
from django.conf.urls.static import static

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)


# =====================================
# HOME ENDPOINT
# =====================================

def home(request):
    return JsonResponse({
        "project": "BharatOne",
        "description": "AI-Powered Digital Super App",
        "version": "0.1.0",
        "status": "active",
        "documentation": "/api/docs/"
    })


# =====================================
# HEALTH CHECK ENDPOINT
# =====================================

def health_check(request):
    return JsonResponse({
        "status": "healthy",
        "service": "BharatOne Backend",
        "version": "0.1.0"
    })


# =====================================
# ADMIN CONFIGURATION
# =====================================

admin.site.site_header = "BharatOne Administration"
admin.site.site_title = "BharatOne Admin"
admin.site.index_title = "Enterprise Management Dashboard"


# =====================================
# URL PATTERNS
# =====================================

urlpatterns = [


     # Accounts Authentication API
    path("api/v1/auth/", include("apps.accounts.urls")),

    # Core API
    path("api/v1/core/", include("apps.core.urls")),

    # E-commerce Catalog API
    path("api/v1/catalog/", include("apps.products.urls")),

    path("api/v1/cart/", include("apps.cart.urls")),

    path("api/v1/commerce/", include("apps.orders.urls")),

    # Payment Management API
    path("api/v1/payments/", include("apps.payments.urls")),

    path("api/v1/shipping/", include("apps.shipping.urls")),


    # Home
    path(
        "",
        home,
        name="home"
    ),

    # Django Administration
    path(
        "admin/",
        admin.site.urls
    ),

    # Health Check
    path(
        "api/health/",
        health_check,
        name="health-check"
    ),

    # JWT Authentication
    path(
        "api/auth/token/",
        TokenObtainPairView.as_view(),
        name="token-obtain"
    ),

    path(
        "api/auth/token/refresh/",
        TokenRefreshView.as_view(),
        name="token-refresh"
    ),

    path(
        "api/auth/token/verify/",
        TokenVerifyView.as_view(),
        name="token-verify"
    ),

    # OpenAPI Schema
    path(
        "api/schema/",
        SpectacularAPIView.as_view(),
        name="schema"
    ),

    # Swagger Documentation
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(
            url_name="schema"
        ),
        name="swagger-ui"
    ),

    # ReDoc Documentation
    path(
        "api/redoc/",
        SpectacularRedocView.as_view(
            url_name="schema"
        ),
        name="redoc"
    ),
]
      


# =====================================
# DEVELOPMENT MEDIA FILES
# =====================================

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
