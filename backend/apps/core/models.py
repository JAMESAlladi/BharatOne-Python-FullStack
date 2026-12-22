"""
BharatOne - Reusable Base Models

Provides shared abstract database models
for BharatOne applications.

Project: BharatOne
Developer: James Alladi
License: MIT
"""

import uuid

from django.db import models
from django.utils import timezone


# ==========================================
# TIMESTAMP MODEL
# ==========================================

class TimeStampedModel(models.Model):
    """Provides automatic creation and update timestamps."""

    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        abstract = True
        ordering = ["-created_at"]


# ==========================================
# UUID MODEL
# ==========================================

class UUIDModel(models.Model):
    """Provides a UUID primary key."""

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    class Meta:
        abstract = True


# ==========================================
# ACTIVE STATUS MODEL
# ==========================================

class ActiveModel(models.Model):
    """Provides activation and deactivation functionality."""

    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )

    class Meta:
        abstract = True

    def activate(self):
        """Activate the record."""

        self.is_active = True
        self.save()

    def deactivate(self):
        """Deactivate the record."""

        self.is_active = False
        self.save()


# ==========================================
# SOFT DELETE MODEL
# ==========================================

class SoftDeleteModel(models.Model):
    """Supports logical deletion and restoration."""

    is_deleted = models.BooleanField(
        default=False,
        db_index=True,
    )

    deleted_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    class Meta:
        abstract = True

    def soft_delete(self):
        """Mark the record as deleted."""

        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save()

    def restore(self):
        """Restore a soft-deleted record."""

        self.is_deleted = False
        self.deleted_at = None
        self.save()


# ==========================================
# ENTERPRISE BASE MODEL
# ==========================================

class BaseModel(
    UUIDModel,
    TimeStampedModel,
    ActiveModel,
    SoftDeleteModel,
):
    """Combined reusable model for BharatOne applications."""

    class Meta:
        abstract = True
        ordering = ["-created_at"]
