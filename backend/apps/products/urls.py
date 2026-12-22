"""
BharatOne E-commerce API URL Configuration.
"""

from rest_framework.routers import DefaultRouter

from .views import (
    CategoryViewSet,
    BrandViewSet,
    ProductViewSet,
)

app_name = "products"

router = DefaultRouter()

# Category API routes
router.register(
    r"categories",
    CategoryViewSet,
    basename="category",
)

# Brand API routes
router.register(
    r"brands",
    BrandViewSet,
    basename="brand",
)

# Product API routes
router.register(
    r"products",
    ProductViewSet,
    basename="product",
)

urlpatterns = router.urls
