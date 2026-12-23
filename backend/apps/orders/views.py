"""
REST API views for BharatOne Order Management
and Checkout System.
"""

from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)

from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from .permissions import (
    IsCustomer,
    IsOrderAdministrator,
    IsShippingAddressOwner,
    IsOrderOwner,
   
)
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema

from .services import (
    ShippingAddressService,
    OrderService,
)

from .checkout import CheckoutService
from .inventory import InventoryReservationService

from .serializers import (
    ShippingAddressSerializer,
    CheckoutSerializer,
    OrderListSerializer,
    OrderDetailSerializer,
    OrderItemSerializer,
    OrderStatusHistorySerializer,
    OrderCancellationSerializer,
    OrderSummarySerializer,
    OrderStatusUpdateSerializer,
)




class OrderPagination(PageNumberPagination):

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class ServiceAPIView(APIView):
    """
    Shared service execution and pagination.
    """

    @staticmethod
    def execute_service(service, *args, **kwargs):

        try:
            return service(*args, **kwargs)

        except DjangoValidationError as exc:

            raise ValidationError({
                "detail": exc.messages,
            }) from exc

    def paginate_response(
        self,
        request,
        queryset,
        serializer_class,
    ):

        paginator = OrderPagination()

        page = paginator.paginate_queryset(
            queryset,
            request,
            view=self,
        )

        serializer = serializer_class(
            page,
            many=True,
            context={"request": request},
        )

        return paginator.get_paginated_response(
            serializer.data
        )


class CustomerAPIView(ServiceAPIView):

    permission_classes = [
        IsAuthenticated,
        IsCustomer,
    ]


class AdministratorAPIView(ServiceAPIView):

    permission_classes = [
        IsAuthenticated,
        IsOrderAdministrator,
    ]


class ShippingAddressListCreateView(CustomerAPIView):
    """
    List and create customer shipping addresses.
    """

    @extend_schema(
        responses=ShippingAddressSerializer(many=True),
        tags=["Shipping Addresses"],
    )
    def get(self, request):

        addresses = self.execute_service(
            ShippingAddressService.get_addresses,
            request.user,
        )

        return self.paginate_response(
            request,
            addresses,
            ShippingAddressSerializer,
        )

    @extend_schema(
        request=ShippingAddressSerializer,
        responses={201: ShippingAddressSerializer},
        tags=["Shipping Addresses"],
    )
    def post(self, request):

        serializer = ShippingAddressSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        address = self.execute_service(
            ShippingAddressService.create_address,
            request.user,
            **serializer.validated_data,
        )

        return Response(
            ShippingAddressSerializer(address).data,
            status=status.HTTP_201_CREATED,
        )


class ShippingAddressDetailView(CustomerAPIView):
    """
    Retrieve, update and delete shipping addresses.
    """
    
    permission_classes = [
        IsAuthenticated,
        IsShippingAddressOwner,
    ]

    
    @extend_schema(
        responses=ShippingAddressSerializer,
        tags=["Shipping Addresses"],
    )
    def get(self, request, address_id):

        address = self.execute_service(
            ShippingAddressService.get_address,
            request.user,
            address_id,
        )

        self.check_object_permissions(request, address)
    
        return Response(
            ShippingAddressSerializer(address).data
        )

    @extend_schema(
        request=ShippingAddressSerializer,
        responses=ShippingAddressSerializer,
        tags=["Shipping Addresses"],
    )
    def patch(self, request, address_id):

        address = self.execute_service(
            ShippingAddressService.get_address,
            request.user,
            address_id,
        )

        self.check_object_permissions(request, address)

        serializer = ShippingAddressSerializer(
            address,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)

        updated_address = self.execute_service(
            ShippingAddressService.update_address,
            request.user,
            address_id,
            **serializer.validated_data,
        )

        return Response(
            ShippingAddressSerializer(
                updated_address
            ).data
        )

    @extend_schema(
        responses={204: None},
        tags=["Shipping Addresses"],
    )
   
    def delete(self, request, address_id):

        address = self.execute_service(
            ShippingAddressService.get_address,
            request.user,
            address_id,
        )

        self.check_object_permissions(
            request,
            address,
        )

        self.execute_service(
            ShippingAddressService.delete_address,
            request.user,
            address_id,
        )

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )

class SetDefaultAddressView(CustomerAPIView):
    """
    Set the customer's default shipping address.
    """

    permission_classes = [
        IsAuthenticated,
        IsShippingAddressOwner,
    ]

    @extend_schema(
        request=None,
        responses=ShippingAddressSerializer,
        tags=["Shipping Addresses"],
    )
    def post(self, request, address_id):
        address = self.execute_service(
            ShippingAddressService.get_address,
            request.user,
            address_id,
        )

        self.check_object_permissions(
            request,
            address,
        )

        address = self.execute_service(
            ShippingAddressService.set_default_address,
            request.user,
            address_id,
        )

        return Response(
            ShippingAddressSerializer(address).data
        )


class CheckoutView(CustomerAPIView):
    """
    Convert a shopping cart into a customer order.
    """

    @extend_schema(
        request=CheckoutSerializer,
        responses={200: OrderDetailSerializer},
        tags=["Checkout"],
    )
    def post(self, request):

        serializer = CheckoutSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        order = self.execute_service(
            CheckoutService.create_order,
            user=request.user,
            **serializer.validated_data,
        )

        return Response(
            OrderDetailSerializer(
                order,
                context={"request": request},
            ).data,
            status=status.HTTP_200_OK,
        )


class OrderListView(CustomerAPIView):
    """
    List orders belonging to the current customer.
    """

    @extend_schema(
        responses=OrderListSerializer(many=True),
        tags=["Orders"],
    )
    def get(self, request):

        orders = self.execute_service(
            OrderService.get_orders,
            request.user,
        )

        return self.paginate_response(
            request,
            orders,
            OrderListSerializer,
        )


class OrderDetailView(CustomerAPIView):
    """
    Retrieve complete customer order details.
    """

    permission_classes = [
        IsAuthenticated,
        IsOrderOwner,
    ]

    @extend_schema(
        responses=OrderDetailSerializer,
        tags=["Orders"],
    )
    def get(self, request, order_id):

        order = self.execute_service(
            OrderService.get_order,
            request.user,
            order_id,
        )

        self.check_object_permissions(request, order)

        return Response(
            OrderDetailSerializer(
                order,
                context={"request": request},
            ).data
        )


class OrderNumberLookupView(CustomerAPIView):
    """
    Retrieve an owned order by its order number.
    """
    permission_classes = [
        IsAuthenticated,
        IsOrderOwner,
    ]

    
    @extend_schema(
        responses=OrderDetailSerializer,
        tags=["Orders"],
    )
    def get(self, request, order_number):

        order = self.execute_service(
            OrderService.get_order_by_number,
            request.user,
            order_number,
        )

        self.check_object_permissions(request, order)

        return Response(
            OrderDetailSerializer(
                order,
                context={"request": request},
            ).data
        )


class OrderItemsView(CustomerAPIView):
    """
    Retrieve purchased products.
    """

    permission_classes = [
        IsAuthenticated,
        IsOrderOwner,
    ]

    @extend_schema(
        responses=OrderItemSerializer(many=True),
        tags=["Orders"],
    )
    def get(self, request, order_id):

        order = self.execute_service(
            OrderService.get_order,
            request.user,
            order_id,
        )

        self.check_object_permissions(request, order)

        items = self.execute_service(
            OrderService.get_order_items,
            request.user,
            order_id,
        )

        return self.paginate_response(
            request,
            items,
            OrderItemSerializer,
        )


class OrderHistoryView(CustomerAPIView):
    """
    Retrieve customer-visible order status history.
    """

    permission_classes = [
        IsAuthenticated,
        IsOrderOwner,
    ]

    @extend_schema(
        responses=OrderStatusHistorySerializer(many=True),
        tags=["Order Tracking"],
    )
    def get(self, request, order_id):

        order = self.execute_service(
            OrderService.get_order,
            request.user,
            order_id,
        )

        self.check_object_permissions(request, order)

        history = self.execute_service(
            OrderService.get_order_history,
            request.user,
            order_id,
        )

        return self.paginate_response(
            request,
            history,
            OrderStatusHistorySerializer,
        )


class OrderSummaryView(CustomerAPIView):
    """
    Retrieve order pricing and quantity summary.
    """
    permission_classes = [
        IsAuthenticated,
        IsOrderOwner,
    ]

    @extend_schema(
        responses=OrderSummarySerializer,
        tags=["Orders"],
    )
    def get(self, request, order_id):

        order = self.execute_service(
            OrderService.get_order,
            request.user,
            order_id,
        )

        self.check_object_permissions(request, order)

        summary = self.execute_service(
            OrderService.get_order_summary,
            request.user,
            order_id,
        )

        return Response(
            OrderSummarySerializer(summary).data
        )


class OrderCancellationView(CustomerAPIView):
    """
    Cancel an eligible customer order.
    """
    permission_classes = [
        IsAuthenticated,
        IsOrderOwner,
    ]

    @extend_schema(
        request=OrderCancellationSerializer,
        responses=OrderDetailSerializer,
        tags=["Orders"],
    )
    def post(self, request, order_id):

        order = self.execute_service(
            OrderService.get_order,
            request.user,
            order_id,
        )

        self.check_object_permissions(request, order)
        

        
        serializer = OrderCancellationSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        order = self.execute_service(
            InventoryReservationService.cancel_order,
            user=request.user,
            order_id=order_id,
            reason=serializer.validated_data["reason"],
        )

        return Response(
            OrderDetailSerializer(order).data
        )


class AdminOrderConfirmationView(AdministratorAPIView):
    """
    Confirm an order and finalize stock allocation.
    """

    @extend_schema(
        request=None,
        responses=OrderDetailSerializer,
        tags=["Order Administration"],
    )
    def post(self, request, order_id):

        order = self.execute_service(
            InventoryReservationService.confirm_order,
            actor=request.user,
            order_id=order_id,
        )

        return Response(
            OrderDetailSerializer(order).data
        )


class AdminOrderStatusUpdateView(AdministratorAPIView):
    """
    Update an order through authorized status transitions.
    """

    @extend_schema(
        request=OrderStatusUpdateSerializer,
        responses=OrderDetailSerializer,
        tags=["Order Administration"],
    )
    def patch(self, request, order_id):

        serializer = OrderStatusUpdateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        order = self.execute_service(
            OrderService.update_order_status,
            actor=request.user,
            order_id=order_id,
            **serializer.validated_data,
        )

        return Response(
            OrderDetailSerializer(order).data
        )
