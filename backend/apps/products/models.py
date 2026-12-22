"""
BharatOne E-commerce Database Models.
"""

from django.db import models

from apps.core.models import BaseModel


# ==========================================
# PRODUCT CATEGORY MODEL
# ==========================================

class Category(BaseModel):

    name = models.CharField(
        max_length=150,
        unique=True,
    )

    slug = models.SlugField(
        max_length=180,
        unique=True,
    )

    description = models.TextField(
        blank=True,
    )

    image = models.ImageField(
        upload_to="categories/",
        blank=True,
        null=True,
    )

    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        related_name="subcategories",
        blank=True,
        null=True,
    )

    display_order = models.PositiveIntegerField(
        default=0,
    )

    class Meta:
        db_table = "product_categories"

        verbose_name = "Category"

        verbose_name_plural = "Categories"

        ordering = ["display_order", "name"]

    def __str__(self):
        return self.name

    @property
    def is_root_category(self):
        return self.parent_id is None

# ==========================================
# PRODUCT BRAND MODEL
# ==========================================

class Brand(BaseModel):

    name = models.CharField(
        max_length=150,
        unique=True,
    )

    slug = models.SlugField(
        max_length=180,
        unique=True,
    )

    description = models.TextField(
        blank=True,
    )

    logo = models.ImageField(
        upload_to="brands/",
        blank=True,
        null=True,
    )

    website = models.URLField(
        max_length=500,
        blank=True,
    )

    country_of_origin = models.CharField(
        max_length=100,
        blank=True,
    )

    is_featured = models.BooleanField(
        default=False,
        db_index=True,
    )

    class Meta:
        db_table = "product_brands"

        verbose_name = "Brand"

        verbose_name_plural = "Brands"

        ordering = ["name"]

    def __str__(self):
        return self.name
