from django.apps import AppConfig


class IntegrationsConfig(AppConfig):
    """
    Django configuration for the BharatOne
    Integration application.
    """

    default_auto_field = "django.db.models.BigAutoField"

    name = "apps.integrations"

    label = "integrations"

    verbose_name = "BharatOne Integration System"
