"""
REST API views for BharatOne Shipping.
"""

from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)

from rest_framework import generics, status
from rest_framework.exceptions import ValidationError

from rest_framework.permissions import IsAuthenticated

from .permissions import (
    IsShippingCustomer,
    IsShippingAdministrator,
    IsShipmentOwner,
    ShippingQuoteThrottle,
    ShippingTrackingThrottle,
    ShippingAdminThrottle,
)

from rest_framework.response import Response
from rest_framework.views import APIView

from .models import DeliveryPartner, ShippingZone

from .pricing import ShippingPricingService
from .services import ShipmentService
from .assignments import DeliveryAssignmentService
from .tracking import OrderTrackingService
from .delivery import DeliveryStatusService
from .estimation import DeliveryEstimationService

from .serializers import (
    DeliveryPartnerSerializer,
    ShippingZoneSerializer,
    ShipmentListSerializer,
    ShipmentDetailSerializer,
    ShipmentTrackingEventSerializer,
    DeliveryAssignmentSerializer,
    ShippingQuoteRequestSerializer,
    ShipmentCreateSerializer,
    DeliveryAssignmentCreateSerializer,
    AssignmentStatusUpdateSerializer,
    ShipmentStatusUpdateSerializer,
    TrackingEventCreateSerializer,
    DeliveryEstimateSerializer,
    ShippingServiceabilitySerializer,
)


# ==================================================
# Permissions
# ==================================================



# ==================================================
# Exception handling
# ==================================================


class ShippingExceptionMixin:
    """Convert Django validation errors into API errors."""

    def handle_exception(self, exc):

        if isinstance(exc, DjangoValidationError):

            if hasattr(exc, "message_dict"):
                exc = ValidationError(exc.message_dict)

            else:
                exc = ValidationError(
                    {"detail": exc.messages}
                )

        return super().handle_exception(exc)

class CustomerShippingAPIView(
    ShippingExceptionMixin,
    APIView,
):
    """Base customer shipping API."""

    permission_classes = [
        IsAuthenticated,
        IsShippingCustomer,
    ]

    throttle_classes = [
        ShippingTrackingThrottle,
    ]

class AdminShippingAPIView(
    ShippingExceptionMixin,
    APIView,
):
    """Base administrator shipping API."""

    permission_classes = [
        IsAuthenticated,
        IsShippingAdministrator,
    ]

    throttle_classes = [
        ShippingAdminThrottle,
    ]



# ==================================================
# Shipping partners and zones
# ==================================================


class DeliveryPartnerListAPIView(
    ShippingExceptionMixin,
    generics.ListAPIView,
):
    """List available delivery partners."""

    throttle_classes = [
        ShippingTrackingThrottle,
    ]

    permission_classes = [
        IsAuthenticated,
        IsShippingCustomer,
    ]

    serializer_class = DeliveryPartnerSerializer

    def get_queryset(self):

        return DeliveryPartner.objects.filter(
            is_active=True,
            is_deleted=False,
            is_available=True,
        ).order_by("name")


class ShippingZoneListAPIView(
    ShippingExceptionMixin,
    generics.ListAPIView,
):
    """List active shipping zones."""

    throttle_classes = [
        ShippingTrackingThrottle,
    ]

    permission_classes = [
        IsAuthenticated,
        IsShippingCustomer,
    ]

    serializer_class = ShippingZoneSerializer

    def get_queryset(self):

        return ShippingZone.objects.filter(
            is_active=True,
            is_deleted=False,
        ).order_by("state", "city", "name")


# ==================================================
# Shipping quotes and serviceability
# ==================================================


class ShippingQuoteAPIView(CustomerShippingAPIView):
    """Calculate a shipping quote."""

    throttle_classes = [
        ShippingQuoteThrottle,
    ]

    def post(self, request):

        serializer = ShippingQuoteRequestSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        quote = ShippingPricingService.get_shipping_quote(
            **serializer.validated_data
        )

        return Response(
            quote,
            status=status.HTTP_200_OK,
        )


class ShippingServiceabilityAPIView(
    CustomerShippingAPIView
):
    """Check postal code serviceability."""

    throttle_classes = [
        ShippingQuoteThrottle,
    ]

    def post(self, request):

        serializer = ShippingServiceabilitySerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        result = ShippingPricingService.check_serviceability(
            **serializer.validated_data
        )

        return Response(
            result,
            status=status.HTTP_200_OK,
        )


# ==================================================
# Customer shipment APIs
# ==================================================


class CustomerShipmentListAPIView(
    ShippingExceptionMixin,
    generics.ListAPIView,
):
    """List shipments owned by the customer."""

    throttle_classes = [
        ShippingTrackingThrottle,
    ]

    permission_classes = [
        IsAuthenticated,
        IsShippingCustomer,
    ]

    serializer_class = ShipmentListSerializer

    def get_queryset(self):

        return ShipmentService.get_shipments(
            self.request.user
        )

class CustomerShipmentDetailAPIView(
    CustomerShippingAPIView
):
    """Retrieve an owned shipment."""

    permission_classes = [
        IsAuthenticated,
        IsShippingCustomer,
        IsShipmentOwner,
    ]

    def get(self, request, shipment_id):

        shipment = ShipmentService.get_shipment(
            request.user,
            shipment_id,
        )

        self.check_object_permissions(
            request,
            shipment,
        )

        serializer = ShipmentDetailSerializer(
            shipment
        )

        return Response(serializer.data)


class ShipmentByTrackingNumberAPIView(
    CustomerShippingAPIView
):
    """Track a shipment by tracking number."""

    def get(self, request, tracking_number):

        result = (
            OrderTrackingService.track_by_tracking_number(
                request.user,
                tracking_number,
            )
        )

        return Response(result)


class ShipmentByOrderAPIView(
    CustomerShippingAPIView
):
    """Track a shipment by order UUID."""

    def get(self, request, order_id):

        result = OrderTrackingService.track_by_order(
            request.user,
            order_id,
        )

        return Response(result)


class ShipmentTimelineAPIView(
    CustomerShippingAPIView
):
    """Retrieve customer-visible tracking events."""

    def get(self, request, shipment_id):

        timeline = (
            OrderTrackingService.get_tracking_timeline(
                request.user,
                shipment_id,
            )
        )

        return Response(timeline)


class ShipmentSummaryAPIView(
    CustomerShippingAPIView
):
    """Retrieve a shipment summary."""

    def get(self, request, shipment_id):

        summary = ShipmentService.get_shipment_summary(
            request.user,
            shipment_id,
        )

        return Response(summary)


class ShipmentEstimateAPIView(
    CustomerShippingAPIView
):
    """Retrieve estimated delivery information."""

    def get(self, request, shipment_id):

        result = (
            DeliveryEstimationService.get_delivery_estimate(
                request.user,
                shipment_id,
            )
        )

        serializer = DeliveryEstimateSerializer(result)

        return Response(serializer.data)


class ShipmentLatestLocationAPIView(
    CustomerShippingAPIView
):
    """Retrieve the latest reported location."""

    def get(self, request, shipment_id):

        result = OrderTrackingService.get_latest_location(
            request.user,
            shipment_id,
        )

        return Response(
            {"latest_location": result}
        )


# ==================================================
# Administrator shipment APIs
# ==================================================


class AdminShipmentListAPIView(
    ShippingExceptionMixin,
    generics.ListAPIView,
):
    """List shipments for administrators."""

    throttle_classes = [
        ShippingAdminThrottle,
    ]

    permission_classes = [
        IsAuthenticated,
        IsShippingAdministrator,
    ]

    serializer_class = ShipmentListSerializer

    def get_queryset(self):

        return ShipmentService.get_admin_shipments(
            self.request.user
        )


class AdminShipmentDetailAPIView(
    AdminShippingAPIView
):
    """Retrieve an administrator shipment record."""

    def get(self, request, shipment_id):

        shipment = ShipmentService.get_admin_shipment(
            request.user,
            shipment_id,
        )

        serializer = ShipmentDetailSerializer(shipment)

        return Response(serializer.data)


class AdminShipmentCreateAPIView(
    AdminShippingAPIView
):
    """Create or retrieve an eligible shipment."""

    def post(self, request):

        serializer = ShipmentCreateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        shipment = ShipmentService.create_shipment(
            actor=request.user,
            **serializer.validated_data,
        )

        result = ShipmentDetailSerializer(shipment)

        return Response(
            result.data,
            status=status.HTTP_200_OK,
        )


class AdminShipmentStatusAPIView(
    AdminShippingAPIView
):
    """Update a shipment lifecycle status."""

    def post(self, request, shipment_id):

        serializer = ShipmentStatusUpdateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        shipment = (
            DeliveryStatusService.update_shipment_status(
                actor=request.user,
                shipment_id=shipment_id,
                **serializer.validated_data,
            )
        )

        result = ShipmentDetailSerializer(shipment)

        return Response(result.data)


# ==================================================
# Administrator delivery assignments
# ==================================================


class AdminAssignmentListAPIView(
    ShippingExceptionMixin,
    generics.ListAPIView,
):
    """List delivery assignments for a shipment."""

    throttle_classes = [
        ShippingAdminThrottle,
    ]

    permission_classes = [
        IsAuthenticated,
        IsShippingAdministrator,
    ]

    serializer_class = DeliveryAssignmentSerializer

    def get_queryset(self):

        return DeliveryAssignmentService.get_assignments(
            actor=self.request.user,
            shipment_id=self.kwargs["shipment_id"],
        )


class AdminAssignPartnerAPIView(
    AdminShippingAPIView
):
    """Assign a delivery partner."""

    def post(self, request, shipment_id):

        serializer = DeliveryAssignmentCreateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        assignment = (
            DeliveryAssignmentService.assign_delivery_partner(
                actor=request.user,
                shipment_id=shipment_id,
                **serializer.validated_data,
            )
        )

        result = DeliveryAssignmentSerializer(
            assignment
        )

        return Response(
            result.data,
            status=status.HTTP_201_CREATED,
        )


class AdminAssignmentStatusAPIView(
    AdminShippingAPIView
):
    """Update delivery assignment status."""

    def post(self, request, assignment_id):

        serializer = AssignmentStatusUpdateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        assignment = (
            DeliveryAssignmentService.update_assignment_status(
                actor=request.user,
                assignment_id=assignment_id,
                **serializer.validated_data,
            )
        )

        result = DeliveryAssignmentSerializer(
            assignment
        )

        return Response(result.data)


# ==================================================
# Administrator tracking APIs
# ==================================================


class AdminTrackingEventCreateAPIView(
    AdminShippingAPIView
):
    """Record a shipment tracking update."""

    def post(self, request, shipment_id):

        serializer = TrackingEventCreateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        event = OrderTrackingService.record_location_event(
            actor=request.user,
            shipment_id=shipment_id,
            **serializer.validated_data,
        )

        result = ShipmentTrackingEventSerializer(event)

        return Response(
            result.data,
            status=status.HTTP_200_OK,
        )


# ==================================================
# Administrator delivery estimates
# ==================================================


class AdminShipmentEstimateAPIView(
    AdminShippingAPIView
):
    """Initialize a shipment delivery estimate."""

    def post(self, request, shipment_id):

        shipment = (
            DeliveryEstimationService.update_shipment_estimate(
                actor=request.user,
                shipment_id=shipment_id,
            )
        )

        result = ShipmentDetailSerializer(shipment)

        return Response(result.data)


class AdminDelayedShipmentListAPIView(
    ShippingExceptionMixin,
    generics.ListAPIView,
):
    """List overdue shipments."""

    throttle_classes = [
        ShippingAdminThrottle,
    ]

    permission_classes = [
        IsAuthenticated,
        IsShippingAdministrator,
    ]

    serializer_class = ShipmentListSerializer

    def get_queryset(self):

        return (
            DeliveryEstimationService.get_delayed_shipments(
                self.request.user
            )
        )
