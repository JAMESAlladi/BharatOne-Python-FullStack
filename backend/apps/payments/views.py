"""
REST API views for BharatOne Payment Management.

Provides authenticated payment APIs, administrator refund
operations and signature-authenticated Razorpay webhooks.
"""

from django.conf import settings
from django.core.exceptions import ValidationError

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated,
    BasePermission,
)
from rest_framework.pagination import PageNumberPagination
from rest_framework.exceptions import (
    ValidationError as APIValidationError,
)
from rest_framework.throttling import UserRateThrottle

from drf_spectacular.utils import extend_schema

from .gateway import PaymentGatewayError

from .models import PaymentWebhookEvent

from .services import PaymentService
from .verification import PaymentVerificationService
from .refunds import RefundService
from .webhooks import WebhookService

from .serializers import (
    PaymentAttemptSerializer,
    PaymentRefundSerializer,
    PaymentListSerializer,
    PaymentDetailSerializer,
    PaymentCreateSerializer,
    PaymentVerificationSerializer,
    PaymentVerificationResultSerializer,
    PaymentCheckoutSerializer,
    PaymentSummarySerializer,
    RefundRequestSerializer,
    AdminRefundSerializer,
    PaymentWebhookEventSerializer,
    WebhookResponseSerializer,
)


class IsPaymentCustomer(BasePermission):
    """Allow active customer accounts only."""

    def has_permission(self, request, view):

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role == "customer"
        )


class IsPaymentAdministrator(BasePermission):
    """Allow active superusers only."""

    def has_permission(self, request, view):

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.is_superuser
        )


class PaymentThrottle(UserRateThrottle):
    """Limit customer payment requests."""

    scope = "payment_operations"

    rate = "30/min"


class PaymentPagination(PageNumberPagination):
    """Pagination for payment records."""

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class PaymentServiceAPIView(APIView):
    """Shared payment API functionality."""

    @staticmethod
    def execute_service(service, *args, **kwargs):

        try:
            return service(*args, **kwargs)

        except ValidationError as exc:

            raise APIValidationError({
                "detail": exc.messages,
            }) from exc

        except PaymentGatewayError as exc:

            raise APIValidationError({
                "detail": "Payment gateway is unavailable.",
            }) from exc

    @staticmethod
    def paginate(request, queryset, serializer_class):

        paginator = PaymentPagination()

        page = paginator.paginate_queryset(
            queryset,
            request,
        )

        serializer = serializer_class(
            page,
            many=True,
        )

        return paginator.get_paginated_response(
            serializer.data
        )


class CustomerPaymentAPIView(PaymentServiceAPIView):
    """Authenticated customer payment API."""

    permission_classes = [
        IsAuthenticated,
        IsPaymentCustomer,
    ]

    throttle_classes = [PaymentThrottle]


class AdministratorPaymentAPIView(PaymentServiceAPIView):
    """Administrator-only payment API."""

    permission_classes = [
        IsAuthenticated,
        IsPaymentAdministrator,
    ]

    throttle_classes = [PaymentThrottle]


class PaymentListCreateView(CustomerPaymentAPIView):
    """List customer payments or initialize a payment."""

    @extend_schema(
        responses=PaymentListSerializer(many=True),
        tags=["Payments"],
    )
    def get(self, request):

        payments = self.execute_service(
            PaymentService.get_payments,
            request.user,
        )

        return self.paginate(
            request,
            payments,
            PaymentListSerializer,
        )

    @extend_schema(
        request=PaymentCreateSerializer,
        responses={200: PaymentDetailSerializer},
        tags=["Payments"],
    )
    def post(self, request):

        serializer = PaymentCreateSerializer(
            data=request.data,
        )

        serializer.is_valid(raise_exception=True)

        payment = self.execute_service(
            PaymentService.create_payment,
            user=request.user,
            **serializer.validated_data,
        )

        return Response(
            PaymentDetailSerializer(payment).data,
            status=status.HTTP_200_OK,
        )


class PaymentDetailView(CustomerPaymentAPIView):
    """Retrieve an individual customer payment."""

    @extend_schema(
        responses=PaymentDetailSerializer,
        tags=["Payments"],
    )
    def get(self, request, payment_id):

        payment = self.execute_service(
            PaymentService.get_payment,
            request.user,
            payment_id,
        )

        return Response(
            PaymentDetailSerializer(payment).data,
        )


class PaymentReferenceView(CustomerPaymentAPIView):
    """Retrieve payment by reference."""

    @extend_schema(
        responses=PaymentDetailSerializer,
        tags=["Payments"],
    )
    def get(self, request, payment_reference):

        payment = self.execute_service(
            PaymentService.get_payment_by_reference,
            request.user,
            payment_reference,
        )

        return Response(
            PaymentDetailSerializer(payment).data,
        )


class PaymentSummaryView(CustomerPaymentAPIView):
    """Retrieve payment summary."""

    @extend_schema(
        responses=PaymentSummarySerializer,
        tags=["Payments"],
    )
    def get(self, request, payment_id):

        summary = self.execute_service(
            PaymentService.get_payment_summary,
            request.user,
            payment_id,
        )

        return Response(
            PaymentSummarySerializer(summary).data,
        )


class PaymentCheckoutView(CustomerPaymentAPIView):
    """Retrieve public Razorpay checkout configuration."""

    @extend_schema(
        responses=PaymentCheckoutSerializer,
        tags=["Payments"],
    )
    def get(self, request, payment_id):

        configuration = self.execute_service(
            PaymentService.get_checkout_configuration,
            request.user,
            payment_id,
        )

        return Response(
            PaymentCheckoutSerializer(
                configuration
            ).data,
        )


class PaymentAttemptListCreateView(CustomerPaymentAPIView):
    """List or initialize local payment attempts."""

    @extend_schema(
        responses=PaymentAttemptSerializer(many=True),
        tags=["Payment Attempts"],
    )
    def get(self, request, payment_id):

        attempts = self.execute_service(
            PaymentService.get_payment_attempts,
            request.user,
            payment_id,
        )

        return self.paginate(
            request,
            attempts,
            PaymentAttemptSerializer,
        )

    @extend_schema(
        request=None,
        responses={200: PaymentAttemptSerializer},
        tags=["Payment Attempts"],
    )
    def post(self, request, payment_id):

        if not settings.RAZORPAY_ENABLED:
            return Response(
                {"detail": "Payment gateway is disabled."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        attempt = self.execute_service(
            PaymentService.create_payment_attempt,
            request.user,
            payment_id,
        )

        return Response(
            PaymentAttemptSerializer(attempt).data,
            status=status.HTTP_200_OK,
        )


class PaymentVerifyView(CustomerPaymentAPIView):
    """Verify Razorpay checkout payment evidence."""

    @extend_schema(
        request=PaymentVerificationSerializer,
        responses=PaymentVerificationResultSerializer,
        tags=["Payments"],
    )
    def post(self, request, payment_id):

        serializer = PaymentVerificationSerializer(
            data=request.data,
        )

        serializer.is_valid(raise_exception=True)

        result = self.execute_service(
            PaymentVerificationService.verify_payment,
            user=request.user,
            payment_id=payment_id,
            **serializer.validated_data,
        )

        return Response(
            PaymentVerificationResultSerializer(
                result
            ).data,
        )


class PaymentRefundListView(CustomerPaymentAPIView):
    """Retrieve customer refund history."""

    @extend_schema(
        responses=PaymentRefundSerializer(many=True),
        tags=["Refunds"],
    )
    def get(self, request, payment_id):

        refunds = self.execute_service(
            RefundService.get_refunds,
            request.user,
            payment_id,
        )

        return self.paginate(
            request,
            refunds,
            PaymentRefundSerializer,
        )


class PaymentRefundDetailView(CustomerPaymentAPIView):
    """Retrieve individual customer refund details."""

    @extend_schema(
        responses=PaymentRefundSerializer,
        tags=["Refunds"],
    )
    def get(self, request, payment_id, refund_id):

        refund = self.execute_service(
            RefundService.get_refund,
            request.user,
            payment_id,
            refund_id,
        )

        return Response(
            PaymentRefundSerializer(refund).data,
        )


class AdminRefundRequestView(AdministratorPaymentAPIView):
    """Create an administrator refund request."""

    @extend_schema(
        request=RefundRequestSerializer,
        responses={200: AdminRefundSerializer},
        tags=["Admin Refunds"],
    )
    def post(self, request, payment_id):

        serializer = RefundRequestSerializer(
            data=request.data,
        )

        serializer.is_valid(raise_exception=True)

        refund = self.execute_service(
            RefundService.request_refund,
            administrator=request.user,
            payment_id=payment_id,
            **serializer.validated_data,
        )

        return Response(
            AdminRefundSerializer(refund).data,
            status=status.HTTP_200_OK,
        )


class AdminRefundProcessView(AdministratorPaymentAPIView):
    """Submit an authorized refund to Razorpay."""

    @extend_schema(
        request=None,
        responses=AdminRefundSerializer,
        tags=["Admin Refunds"],
    )
    def post(self, request, refund_id):

        refund = self.execute_service(
            RefundService.process_refund,
            request.user,
            refund_id,
        )

        return Response(
            AdminRefundSerializer(refund).data,
        )


class AdminRefundRefreshView(AdministratorPaymentAPIView):
    """Refresh authoritative gateway refund status."""

    @extend_schema(
        request=None,
        responses=AdminRefundSerializer,
        tags=["Admin Refunds"],
    )
    def post(self, request, refund_id):

        refund = self.execute_service(
            RefundService.refresh_refund_status,
            request.user,
            refund_id,
        )

        return Response(
            AdminRefundSerializer(refund).data,
        )


class AdminRefundCancelView(AdministratorPaymentAPIView):
    """Cancel a refund before gateway submission."""

    @extend_schema(
        request=None,
        responses=AdminRefundSerializer,
        tags=["Admin Refunds"],
    )
    def post(self, request, refund_id):

        refund = self.execute_service(
            RefundService.cancel_refund,
            request.user,
            refund_id,
        )

        return Response(
            AdminRefundSerializer(refund).data,
        )


class RazorpayWebhookView(APIView):
    """Receive signature-authenticated Razorpay webhooks."""

    authentication_classes = []

    permission_classes = [AllowAny]

    throttle_classes = []

    @extend_schema(
        request=None,
        responses={
            200: WebhookResponseSerializer,
            202: WebhookResponseSerializer,
            400: None,
            503: None,
        },
        tags=["Payment Webhooks"],
    )
    def post(self, request):

        if not settings.RAZORPAY_ENABLED:

            return Response(
                {"detail": "Payment gateway is disabled."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        signature = request.headers.get(
            "X-Razorpay-Signature",
            "",
        )

        event_id = request.headers.get(
            "X-Razorpay-Event-Id",
            "",
        )

        try:

            event = WebhookService.receive_webhook(
                raw_body=request.body,
                signature=signature,
                event_id=event_id,
            )

        except (ValidationError, PaymentGatewayError):

            return Response(
                {"detail": "Webhook could not be accepted."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        result = {
            "received": True,
            "event_id": event.event_id,
            "status": event.status,
        }

        if event.status == PaymentWebhookEvent.EventStatus.FAILED:

            response_status = (
                status.HTTP_503_SERVICE_UNAVAILABLE
            )

        elif event.status in (
            PaymentWebhookEvent.EventStatus.RECEIVED,
            PaymentWebhookEvent.EventStatus.PROCESSING,
        ):

            response_status = status.HTTP_202_ACCEPTED

        else:

            response_status = status.HTTP_200_OK

        return Response(
            WebhookResponseSerializer(result).data,
            status=response_status,
        )


class AdminWebhookListView(AdministratorPaymentAPIView):
    """Monitor registered webhook events."""

    @extend_schema(
        responses=PaymentWebhookEventSerializer(many=True),
        tags=["Admin Webhooks"],
    )
    def get(self, request):

        events = PaymentWebhookEvent.objects.all().order_by(
            "-created_at"
        )

        return self.paginate(
            request,
            events,
            PaymentWebhookEventSerializer,
        )


class AdminWebhookDetailView(AdministratorPaymentAPIView):
    """Retrieve webhook event details."""

    @extend_schema(
        responses=PaymentWebhookEventSerializer,
        tags=["Admin Webhooks"],
    )
    def get(self, request, webhook_id):

        event = PaymentWebhookEvent.objects.filter(
            id=webhook_id,
        ).first()

        if not event:

            return Response(
                {"detail": "Webhook event not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            PaymentWebhookEventSerializer(event).data,
        )
