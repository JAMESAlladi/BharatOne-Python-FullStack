"""
BharatOne - Custom User Manager

Handles secure user creation, superuser
creation and account management.

Project: BharatOne
Developer: James Alladi
Framework: Django
Database: PostgreSQL
License: MIT
"""

from django.contrib.auth.models import BaseUserManager


class UserManager(BaseUserManager):
    """
    Custom manager for the BharatOne User model.
    """

    use_in_migrations = True

    def _create_user(
        self,
        username,
        email,
        password,
        **extra_fields,
    ):
        """
        Create and save a user with a securely
        hashed password.
        """

        if not username or not username.strip():
            raise ValueError(
                "The username must be provided."
            )

        if not email or not email.strip():
            raise ValueError(
                "The email address must be provided."
            )

        if not password:
            raise ValueError(
                "The password must be provided."
            )

        # Normalize username and email
        username = self.model.normalize_username(
            username.strip()
        )

        email = self.normalize_email(
            email.strip()
        ).lower()

        # Create user instance
        user = self.model(
            username=username,
            email=email,
            **extra_fields,
        )

        # Securely hash the password
        user.set_password(password)

        # Save user to database
        user.save(using=self._db)

        return user

    def create_user(
        self,
        username,
        email,
        password=None,
        **extra_fields,
    ):
        """
        Create a standard BharatOne user.
        """

        extra_fields.setdefault(
            "is_staff", False
        )

        extra_fields.setdefault(
            "is_superuser", False
        )

        extra_fields.setdefault(
            "is_active", True
        )

        extra_fields.setdefault(
            "role", "customer"
        )

        if extra_fields["is_staff"] is not False:
            raise ValueError(
                "Standard users cannot have staff access."
            )

        if extra_fields["is_superuser"] is not False:
            raise ValueError(
                "Standard users cannot be superusers."
            )

        if extra_fields["role"] != "customer":
            raise ValueError(
                "New standard users must have the customer role."
            )

        return self._create_user(
            username,
            email,
            password,
            **extra_fields,
        )

    def create_superuser(
        self,
        username,
        email,
        password=None,
        **extra_fields,
    ):
        """
        Create a BharatOne administrator
        with Django superuser permissions.
        """

        extra_fields.setdefault(
            "is_staff", True
        )

        extra_fields.setdefault(
            "is_superuser", True
        )

        extra_fields.setdefault(
            "is_active", True
        )

        extra_fields.setdefault(
            "role", "administrator"
        )

        if extra_fields["is_staff"] is not True:
            raise ValueError(
                "Superuser must have is_staff=True."
            )

        if extra_fields["is_superuser"] is not True:
            raise ValueError(
                "Superuser must have is_superuser=True."
            )

        if extra_fields["is_active"] is not True:
            raise ValueError(
                "Superuser must have is_active=True."
            )

        if extra_fields["role"] != "administrator":
            raise ValueError(
                "Superuser must have the administrator role."
            )

        return self._create_user(
            username,
            email,
            password,
            **extra_fields,
        )
