"""
BharatOne E-commerce Database Models.
"""
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator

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
# ==========================================
# PRODUCT MODEL
# ==========================================

class Product(BaseModel):

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        ARCHIVED = "archived", "Archived"

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
    )

    brand = models.ForeignKey(
        Brand,
        on_delete=models.PROTECT,
        related_name="products",
        blank=True,
        null=True,
    )

    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="products",
    )

    name = models.CharField(
        max_length=255,
        db_index=True,
    )

    slug = models.SlugField(
        max_length=280,
        unique=True,
    )

    sku = models.CharField(
        max_length=100,
        unique=True,
    )

    short_description = models.CharField(
        max_length=500,
        blank=True,
    )

    description = models.TextField()

    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.01"))
        ],
    )

    discount_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[
            MinValueValidator(Decimal("0.01"))
        ],
    )

    currency = models.CharField(
        max_length=3,
        default="INR",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )

    is_featured = models.BooleanField(
        default=False,
        db_index=True,
    )

    specifications = models.JSONField(
        default=dict,
        blank=True,
    )

    class Meta:
        db_table = "products"

        ordering = ["-created_at"]

        indexes = [
            models.Index(
                fields=["category", "status"]
            ),
            models.Index(
                fields=["seller", "status"]
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(price__gt=0),
                name="product_positive_price",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(discount_price__isnull=True)
                    | (
                        models.Q(discount_price__gt=0)
                        & models.Q(
                            discount_price__lt=models.F("price")
                        )
                    )
                ),
                name="product_valid_discount",
            ),
        ]

    def __str__(self):
        return self.name

    @property
    def selling_price(self):
        if self.discount_price is not None:
            return self.discount_price

        return self.price

    @property
    def discount_percentage(self):
        if self.discount_price is None:
            return Decimal("0.00")

        discount = (
            (self.price - self.discount_price)
            / self.price
        ) * Decimal("100")

        return round(discount, 2)

    @property
    def is_available(self):
        return (
            self.is_active
            and not self.is_deleted
            and self.status == self.Status.PUBLISHED
        )
# ==========================================
# PRODUCT IMAGE MODEL
# ==========================================

class ProductImage(BaseModel):

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",
    )

    image = models.ImageField(
        upload_to="products/%Y/%m/",
    )

    alt_text = models.CharField(
        max_length=255,
        blank=True,
    )

    caption = models.CharField(
        max_length=255,
        blank=True,
    )

    is_primary = models.BooleanField(
        default=False,
        db_index=True,
    )

    display_order = models.PositiveIntegerField(
        default=0,
    )

    class Meta:
        db_table = "product_images"

        verbose_name = "Product Image"

        verbose_name_plural = "Product Images"

        ordering = [
            "-is_primary",
            "display_order",
            "created_at",
        ]

        constraints = [
            models.UniqueConstraint(
                fields=["product"],
                condition=models.Q(
                    is_primary=True,
                    is_deleted=False,
                ),
                name="unique_primary_product_image",
            ),
        ]

    def __str__(self):
        return f"Image for {self.product.name}"


# ==========================================
# PRODUCT INVENTORY MODEL
# ==========================================

class Inventory(BaseModel):

    product = models.OneToOneField(
        Product,
        on_delete=models.CASCADE,
        related_name="inventory",
    )

    quantity = models.PositiveIntegerField(
        default=0,
    )

    reserved_quantity = models.PositiveIntegerField(
        default=0,
    )

    low_stock_threshold = models.PositiveIntegerField(
        default=10,
    )

    warehouse_location = models.CharField(
        max_length=255,
        blank=True,
    )

    last_restocked_at = models.DateTimeField(
        blank=True,
        null=True,
    )

    class Meta:
        db_table = "product_inventory"

        verbose_name = "Inventory"

        verbose_name_plural = "Inventories"

        ordering = ["-updated_at"]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    quantity__gte=0
                ),
                name="inventory_positive_quantity",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    reserved_quantity__gte=0
                ),
                name="inventory_positive_reserved",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    reserved_quantity__lte=models.F(
                        "quantity"
                    )
                ),
                name="inventory_valid_reserved_stock",
            ),
        ]

    def __str__(self):
        return f"Inventory - {self.product.name}"

    @property
    def available_quantity(self):
        return self.quantity - self.reserved_quantity

    @property
    def is_in_stock(self):
        return self.available_quantity > 0

    @property
    def is_low_stock(self):
        return (
            self.available_quantity
            <= self.low_stock_threshold
        )

    @property
    def stock_status(self):

        if not self.is_in_stock:
            return "out_of_stock"

        if self.is_low_stock:
            return "low_stock"

        return "in_stock"
