"""
BharatOne - Accounts Serializers

Handles user registration, input validation
and secure account creation.

Project: BharatOne
Developer: James Alladi
Framework: Django REST Framework
License: MIT
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import (
    validate_password,
)
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from rest_framework import serializers


User = get_user_model()


class UserRegistrationSerializer(
    serializers.ModelSerializer
):
    """
    Serializer for registering new customer accounts.
    """

    password = serializers.CharField(
        write_only=True,
        required=True,
        min_length=12,
        max_length=128,
        trim_whitespace=False,
        style={"input_type": "password"},
    )

    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        max_length=128,
        trim_whitespace=False,
        style={"input_type": "password"},
    )

    email = serializers.EmailField(
        required=True,
        max_length=254,
    )

    class Meta:
        model = User

        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "password",
            "password_confirm",
            "role",
            "created_at",
        )

        read_only_fields = (
            "id",
            "role",
            "created_at",
        )

    def validate_username(self, value):
        """
        Normalize and validate the username.
        """

        value = User.normalize_username(
            value.strip()
        )

        if len(value) < 3:
            raise serializers.ValidationError(
                "Username must contain at least "
                "3 characters."
            )

        if User.objects.filter(
            username=value
        ).exists():
            raise serializers.ValidationError(
                "This username is already registered."
            )

        return value

    def validate_email(self, value):
        """
        Normalize email and prevent duplicates.
        """

        value = value.strip().lower()

        if User.objects.filter(
            email__iexact=value
        ).exists():
            raise serializers.ValidationError(
                "This email address is already registered."
            )

        return value

    def validate(self, attrs):
        """
        Validate password confirmation and
        Django password security requirements.
        """

        password = attrs.get("password")

        password_confirm = attrs.get(
            "password_confirm"
        )

        if password != password_confirm:
            raise serializers.ValidationError(
                {
                    "password_confirm": (
                        "Passwords do not match."
                    )
                }
            )

        # Temporary user for password validation
        user = User(
            username=attrs.get("username", ""),
            email=attrs.get("email", ""),
            first_name=attrs.get("first_name", ""),
            last_name=attrs.get("last_name", ""),
        )

        try:
            validate_password(
                password,
                user=user,
            )

        except ValidationError as error:
            raise serializers.ValidationError(
                {
                    "password": error.messages
                }
            )

        return attrs

    def create(self, validated_data):
        """
        Create a new customer account using
        the custom user manager.
        """

        validated_data.pop(
            "password_confirm"
        )

        password = validated_data.pop(
            "password"
        )

        try:
            with transaction.atomic():

                user = User.objects.create_user(
                    password=password,
                    role=User.Role.CUSTOMER,
                    **validated_data,
                )

        except IntegrityError:
            raise serializers.ValidationError(
                {
                    "detail": (
                        "Unable to create the account. "
                        "The username or email may "
                        "already be registered."
                    )
                }
            )

        return user
