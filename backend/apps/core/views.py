"""
BharatOne Core API Views.

Provides database connectivity and
system readiness checks.
"""

import logging

from django.db import connection, DatabaseError

from rest_framework import serializers, status
from drf_spectacular.utils import extend_schema
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny


logger = logging.getLogger(__name__)


class DatabaseHealthResponseSerializer(serializers.Serializer):
    service = serializers.CharField()
    status = serializers.CharField()
    database = serializers.CharField()


class DatabaseHealthView(APIView):
    """
    Check PostgreSQL database connectivity.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        responses={
            200: DatabaseHealthResponseSerializer,
            503: DatabaseHealthResponseSerializer,
        },
    )
    def get(self, request):

        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()

            return Response(
                {
                    "service": "BharatOne",
                    "status": "healthy",
                    "database": "connected",
                },
                status=status.HTTP_200_OK,
            )

        except DatabaseError:

            logger.error("Database health check failed.")

            return Response(
                {
                    "service": "BharatOne",
                    "status": "unhealthy",
                    "database": "disconnected",
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
