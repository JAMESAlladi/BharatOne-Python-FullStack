"""
BharatOne - Authentication Views

Handles user registration, profile management,
password changes and JWT logout.

Project: BharatOne
Developer: James Alladi
Framework: Django REST Framework
License: MIT
"""

from drf_spectacular.utils import extend_schema, inline_serializer
from django.contrib.auth.password_validation import (
    validate_password,
)
from django.core.exceptions import ValidationError
from django.db import transaction

from rest_framework import generics, serializers, status
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated,
)
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import (
    OutstandingToken,
    BlacklistedToken,
)

from .serializers import (
    UserRegistrationSerializer,
    UserProfileSerializer,
)


# ==========================================
# REGISTRATION RATE LIMIT
# ==========================================

class RegistrationThrottle(AnonRateThrottle):

    rate = "5/hour"

    scope = "registration"


# ==========================================
# USER REGISTRATION
# ==========================================

class UserRegistrationView(generics.CreateAPIView):
    """
    Register a new BharatOne customer account.
    """

    serializer_class = UserRegistrationSerializer

    permission_classes = [AllowAny]

    authentication_classes = []

    throttle_classes = [RegistrationThrottle]


# ==========================================
# USER PROFILE
# ==========================================

class UserProfileView(
    generics.RetrieveUpdateAPIView
):
    """
    Retrieve or update the authenticated
    user's own profile.
    """

    serializer_class = UserProfileSerializer

    permission_classes = [IsAuthenticated]

    def get_object(self):

        user = self.request.user

        self.check_object_permissions(
            self.request,
            user,
        )

        return user


# ==========================================
# PASSWORD CHANGE SERIALIZER
# ==========================================

class ChangePasswordSerializer(
    serializers.Serializer
):

    old_password = serializers.CharField(
        write_only=True,
        max_length=128,
        trim_whitespace=False,
    )

    new_password = serializers.CharField(
        write_only=True,
        min_length=12,
        max_length=128,
        trim_whitespace=False,
    )

    confirm_password = serializers.CharField(
        write_only=True,
        max_length=128,
        trim_whitespace=False,
    )

    def validate(self, attrs):

        user = self.context["request"].user

        old_password = attrs["old_password"]

        new_password = attrs["new_password"]

        confirm_password = attrs["confirm_password"]

        if not user.check_password(old_password):

            raise serializers.ValidationError(
                {
                    "old_password": (
                        "Current password is incorrect."
                    )
                }
            )

        if new_password != confirm_password:

            raise serializers.ValidationError(
                {
                    "confirm_password": (
                        "Passwords do not match."
                    )
                }
            )

        if user.check_password(new_password):

            raise serializers.ValidationError(
                {
                    "new_password": (
                        "New password must be different "
                        "from the current password."
                    )
                }
            )

        try:

            validate_password(
                new_password,
                user=user,
            )

        except ValidationError as error:

            raise serializers.ValidationError(
                {
                    "new_password": error.messages
                }
            )

        return attrs


# ==========================================
# PASSWORD CHANGE VIEW
# ==========================================

class ChangePasswordView(APIView):
    """
    Change the authenticated user's password.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=ChangePasswordSerializer,
        responses={
            200: inline_serializer(
                name="ChangePasswordResponse",
                fields={
                    "message": serializers.CharField(),
                },
            ),
        },
    )
    @transaction.atomic
    def post(self, request):

        serializer = ChangePasswordSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(
            raise_exception=True
        )

        user = request.user

        user.set_password(
            serializer.validated_data[
                "new_password"
            ]
        )

        user.save(
            update_fields=[
                "password",
                "updated_at",
            ]
        )

        # Revoke outstanding refresh tokens
        tokens = OutstandingToken.objects.filter(
            user=user
        )

        for token in tokens:

            BlacklistedToken.objects.get_or_create(
                token=token
            )

        return Response(
            {
                "message": (
                    "Password changed successfully. "
                    "Please log in again."
                )
            },
            status=status.HTTP_200_OK,
        )


# ==========================================
# LOGOUT SERIALIZER
# ==========================================

class LogoutSerializer(serializers.Serializer):

    refresh = serializers.CharField(
        write_only=True,
        max_length=4096,
        trim_whitespace=False,
    )


# ==========================================
# USER LOGOUT
# ==========================================

class UserLogoutView(APIView):
    """
    Revoke the authenticated user's
    submitted refresh token.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=LogoutSerializer,
        responses={204: None},
    )

    
    def post(self, request):

        serializer = LogoutSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:

            token = RefreshToken(
                serializer.validated_data[
                    "refresh"
                ]
            )

            # Prevent revoking another user's token
            if str(token.get("user_id")) != str(
                request.user.pk
            ):

                return Response(
                    {
                        "detail": (
                            "Token does not belong "
                            "to this user."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            token.blacklist()

        except TokenError:

            return Response(
                {
                    "detail": (
                        "Invalid, expired or "
                        "revoked refresh token."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            status=status.HTTP_204_NO_CONTENT,
        )


# ==========================================
# ACCOUNT STATUS
# ==========================================

class AccountStatusView(APIView):
    """
    Retrieve the authenticated user's
    account and verification status.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={
            200: inline_serializer(
                name="AccountStatusResponse",
                fields={
                    "username": serializers.CharField(),
                    "role": serializers.CharField(),
                    "is_active": serializers.BooleanField(),
                    "is_email_verified": serializers.BooleanField(),
                    "is_phone_verified": serializers.BooleanField(),
                    "is_verified": serializers.BooleanField(),
                },
            ),
        },
    )
    def get(self, request):

        user = request.user

        return Response(
            {
                "username": user.username,
                "role": user.role,
                "is_active": user.is_active,
                "is_email_verified": (
                    user.is_email_verified
                ),
                "is_phone_verified": (
                    user.is_phone_verified
                ),
                "is_verified": user.is_verified,
            },
            status=status.HTTP_200_OK,
        )
