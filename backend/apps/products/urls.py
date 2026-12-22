"""
BharatOne E-commerce API URL Configuration.
"""

from rest_framework.routers import DefaultRouter, APIRootView
from rest_framework.permissions import AllowAny

from .views import (
    CategoryViewSet,
    BrandViewSet,
    ProductViewSet,
)

app_name = "products"


class PublicCatalogRootView(APIRootView):

    permission_classes = [AllowAny]

    authentication_classes = []


class PublicCatalogRouter(DefaultRouter):

    APIRootView = PublicCatalogRootView


router = PublicCatalogRouter()

router.register(
    r"categories",
    CategoryViewSet,
    basename="category",
)

router.register(
    r"brands",
    BrandViewSet,
    basename="brand",
)

router.register(
    r"products",
    ProductViewSet,
    basename="product",
)

urlpatterns = router.urls
