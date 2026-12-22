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
        
        
class UserProfileSerializer(serializers.ModelSerializer):
    """Retrieve and update user profile information."""

    full_name = serializers.CharField(read_only=True)

    role_display = serializers.CharField(
        source="get_role_display",
        read_only=True,
    )

    is_verified = serializers.BooleanField(
        read_only=True,
    )

    class Meta:
        model = User

        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "phone_number",
            "role",
            "role_display",
            "profile_picture",
            "bio",
            "preferred_language",
            "country",
            "is_active",
            "is_email_verified",
            "is_phone_verified",
            "is_verified",
            "date_joined",
            "last_login",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "username",
            "email",
            "full_name",
            "role",
            "role_display",
            "profile_picture",
            "is_active",
            "is_email_verified",
            "is_phone_verified",
            "is_verified",
            "date_joined",
            "last_login",
            "created_at",
            "updated_at",
        ]

    def validate_first_name(self, value):
        return value.strip()

    def validate_last_name(self, value):
        return value.strip()

    def validate_bio(self, value):
        value = value.strip()

        if len(value) > 500:
            raise serializers.ValidationError(
                "Biography cannot exceed 500 characters."
            )

        return value

    def validate_preferred_language(self, value):
        supported_languages = [
            "en", "hi", "te", "ta", "kn",
            "ml", "mr", "bn", "gu", "pa",
        ]

        value = value.strip().lower()

        if value not in supported_languages:
            raise serializers.ValidationError(
                "Unsupported language preference."
            )

        return value

    def validate_country(self, value):
        supported_countries = [
            "IN", "US", "GB", "FR", "DE",
            "CA", "AU", "AE", "SG", "JP",
        ]

        value = value.strip().upper()

        if value not in supported_countries:
            raise serializers.ValidationError(
                "Unsupported country code."
            )

        return value

    def update(self, instance, validated_data):
        editable_fields = [
            "first_name",
            "last_name",
            "phone_number",
            "bio",
            "preferred_language",
            "country",
        ]

        update_fields = []

        if (
            "phone_number" in validated_data
            and validated_data["phone_number"]
            != instance.phone_number
        ):
            instance.is_phone_verified = False
            update_fields.append("is_phone_verified")

        for field in editable_fields:
            if field in validated_data:
                setattr(
                    instance,
                    field,
                    validated_data[field],
                )
                update_fields.append(field)

        if update_fields:
            update_fields.append("updated_at")
            instance.save(update_fields=update_fields)

        return instance
