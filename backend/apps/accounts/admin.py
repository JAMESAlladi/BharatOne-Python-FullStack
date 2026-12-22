"""
BharatOne - Accounts Administration

Custom Django administration interface
for user and account management.

Project: BharatOne
Developer: James Alladi
Framework: Django
License: MIT
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth import get_user_model


User = get_user_model()


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """
    Administration interface for BharatOne users.
    """

    model = User

    # ==========================================
    # USER LIST DISPLAY
    # ==========================================

    list_display = (
        "id",
        "username",
        "email",
        "first_name",
        "last_name",
        "role",
        "is_active",
        "is_staff",
        "is_email_verified",
        "is_phone_verified",
        "created_at",
    )

    # ==========================================
    # ADMIN FILTERS
    # ==========================================

    list_filter = (
        "role",
        "is_active",
        "is_staff",
        "is_superuser",
        "is_email_verified",
        "is_phone_verified",
        "country",
        "preferred_language",
        "created_at",
    )

    # ==========================================
    # SEARCH CONFIGURATION
    # ==========================================

    search_fields = (
        "username",
        "email",
        "first_name",
        "last_name",
        "phone_number",
    )

    ordering = (
        "-created_at",
    )

    list_per_page = 25

    list_display_links = (
        "id",
        "username",
        "email",
    )

    date_hierarchy = "created_at"

    # ==========================================
    # READ-ONLY FIELDS
    # ==========================================

    readonly_fields = (
        "last_login",
        "date_joined",
        "created_at",
        "updated_at",
    )

    # ==========================================
    # USER EDIT FORM
    # ==========================================

    fieldsets = (

        (
            "Authentication",
            {
                "fields": (
                    "username",
                    "password",
                )
            },
        ),

        (
            "Personal Information",
            {
                "fields": (
                    "first_name",
                    "last_name",
                    "email",
                    "phone_number",
                    "profile_picture",
                    "bio",
                )
            },
        ),

        (
            "User Preferences",
            {
                "fields": (
                    "preferred_language",
                    "country",
                )
            },
        ),

        (
            "Account Role",
            {
                "fields": (
                    "role",
                )
            },
        ),

        (
            "Verification Status",
            {
                "fields": (
                    "is_email_verified",
                    "is_phone_verified",
                )
            },
        ),

        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),

        (
            "Important Dates",
            {
                "fields": (
                    "last_login",
                    "date_joined",
                    "created_at",
                    "updated_at",
                )
            },
        ),

    )

    # ==========================================
    # USER CREATION FORM
    # ==========================================

    add_fieldsets = (

        (
            "Create BharatOne User",
            {
                "classes": ("wide",),

                "fields": (
                    "username",
                    "email",
                    "first_name",
                    "last_name",
                    "password1",
                    "password2",
                ),
            },
        ),

    )

    filter_horizontal = (
        "groups",
        "user_permissions",
    )

    # ==========================================
    # ADMINISTRATIVE SECURITY
    # ==========================================

    def has_module_permission(self, request):

        return request.user.is_superuser

    def has_view_permission(
        self, request, obj=None
    ):

        return request.user.is_superuser

    def has_add_permission(self, request):

        return request.user.is_superuser

    def has_change_permission(
        self, request, obj=None
    ):

        return request.user.is_superuser

    def has_delete_permission(
        self, request, obj=None
    ):

        # Prevent administrators from deleting
        # their own account through this interface.

        if obj is not None:
            if obj.pk == request.user.pk:
                return False

        return request.user.is_superuser

    def get_actions(self, request):

        actions = super().get_actions(request)

        # Disable bulk account deletion.
        actions.pop("delete_selected", None)

        return actions
