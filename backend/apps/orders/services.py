"""
Business service layer for BharatOne Order Management
and Checkout System.
"""

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import (
    ShippingAddress,
    Order,
    OrderItem,
    OrderStatusHistory,
)

from .validators import (
    validate_customer,
    validate_shipping_address,
    validate_order_ownership,
    validate_status_transition,
)


User = get_user_model()


ADDRESS_FIELDS = {
    "full_name",
    "phone_number",
    "address_type",
    "address_line_1",
    "address_line_2",
    "landmark",
    "city",
    "state",
    "postal_code",
    "country",
    "is_default",
}


class ShippingAddressService:
    """
    Manage customer shipping addresses.
    """

    @staticmethod
    def get_addresses(user):

        validate_customer(user)

        return ShippingAddress.objects.filter(
            user=user,
            is_active=True,
            is_deleted=False,
        )

    @staticmethod
    def get_address(user, address_id):

        validate_customer(user)

        try:
            address = ShippingAddress.objects.get(
                id=address_id,
                user=user,
                is_active=True,
                is_deleted=False,
            )

        except (
            ShippingAddress.DoesNotExist,
            ValidationError,
            ValueError,
        ):
            raise ValidationError(
                "Shipping address not found."
            )

        return address

    @staticmethod
    @transaction.atomic
    def create_address(user, **address_data):

        validate_customer(user)

        User.objects.select_for_update().get(
            pk=user.pk
        )

        data = {
            key: value
            for key, value in address_data.items()
            if key in ADDRESS_FIELDS
        }

        existing_addresses = (
            ShippingAddressService.get_addresses(user)
        )

        if not existing_addresses.exists():
            data["is_default"] = True

        if data.get("is_default", False):
            existing_addresses.filter(
                is_default=True
            ).update(
                is_default=False,
                updated_at=timezone.now(),
            )

        address = ShippingAddress(
            user=user,
            **data,
        )

        address.full_clean()
        address.save()

        return address

    @staticmethod
    @transaction.atomic
    def update_address(
        user,
        address_id,
        **address_data,
    ):

        validate_customer(user)

        User.objects.select_for_update().get(
            pk=user.pk
        )

        address = ShippingAddressService.get_address(
            user,
            address_id,
        )

        data = {
            key: value
            for key, value in address_data.items()
            if key in ADDRESS_FIELDS
        }

        if data.get("is_default", False):
            ShippingAddressService.get_addresses(
                user
            ).exclude(
                pk=address.pk
            ).filter(
                is_default=True
            ).update(
                is_default=False,
                updated_at=timezone.now(),
            )

        for field, value in data.items():
            setattr(address, field, value)

        address.full_clean()
        address.save()

        return address

    @staticmethod
    @transaction.atomic
    def set_default_address(user, address_id):

        return ShippingAddressService.update_address(
            user=user,
            address_id=address_id,
            is_default=True,
        )

    @staticmethod
    @transaction.atomic
    def delete_address(user, address_id):

        validate_customer(user)

        User.objects.select_for_update().get(
            pk=user.pk
        )

        address = ShippingAddressService.get_address(
            user,
            address_id,
        )

        was_default = address.is_default

        address.is_default = False
        address.soft_delete()

        if was_default:

            replacement = (
                ShippingAddressService
                .get_addresses(user)
                .order_by("-created_at", "id")
                .first()
            )

            if replacement:
                replacement.is_default = True
                replacement.save(
                    update_fields=[
                        "is_default",
                        "updated_at",
                    ]
                )

        return True

    @staticmethod
    def create_address_snapshot(user, address):

        validate_shipping_address(user, address)

        return {
            "full_name": address.full_name,
            "phone_number": address.phone_number,
            "address_type": address.address_type,
            "address_line_1": address.address_line_1,
            "address_line_2": address.address_line_2,
            "landmark": address.landmark,
            "city": address.city,
            "state": address.state,
            "postal_code": address.postal_code,
            "country": address.country,
            "formatted_address": address.formatted_address,
        }


class OrderService:
    """
    Manage customer orders and order history.
    """

    @staticmethod
    def get_orders(user):

        validate_customer(user)

        return Order.objects.filter(
            user=user,
            is_active=True,
            is_deleted=False,
        ).select_related(
            "shipping_address",
        ).order_by(
            "-created_at",
            "-id",
        )

    @staticmethod
    def get_order(user, order_id):

        try:
            order = OrderService.get_orders(
                user
            ).get(
                id=order_id,
            )

        except (
            Order.DoesNotExist,
            ValidationError,
            ValueError,
        ):
            raise ValidationError(
                "Order not found."
            )

        validate_order_ownership(user, order)

        return order

    @staticmethod
    def get_order_by_number(user, order_number):

        try:
            order = OrderService.get_orders(
                user
            ).get(
                order_number=order_number,
            )

        except Order.DoesNotExist:
            raise ValidationError(
                "Order not found."
            )

        return order

    @staticmethod
    def get_order_items(user, order_id):

        order = OrderService.get_order(
            user,
            order_id,
        )

        return OrderItem.objects.filter(
            order=order,
            is_active=True,
            is_deleted=False,
        ).order_by(
            "created_at",
            "id",
        )

    @staticmethod
    def get_order_history(user, order_id):

        order = OrderService.get_order(
            user,
            order_id,
        )

        return OrderStatusHistory.objects.filter(
            order=order,
            is_active=True,
            is_deleted=False,
            is_customer_visible=True,
        ).order_by(
            "-created_at",
            "-id",
        )

    @staticmethod
    def get_order_summary(user, order_id):

        order = OrderService.get_order(
            user,
            order_id,
        )

        items = OrderService.get_order_items(
            user,
            order_id,
        )

        return {
            "order_id": str(order.id),
            "order_number": order.order_number,
            "status": order.status,
            "payment_status": order.payment_status,
            "payment_method": order.payment_method,
            "currency": order.currency,
            "subtotal": order.subtotal,
            "discount_amount": order.discount_amount,
            "tax_amount": order.tax_amount,
            "shipping_charge": order.shipping_charge,
            "total_amount": order.total_amount,
            "total_items": sum(
                item.quantity for item in items
            ),
            "can_cancel": order.can_cancel,
            "created_at": order.created_at,
        }

    @staticmethod
    def _record_status_history(
        order,
        previous_status,
        new_status,
        changed_by=None,
        notes="",
        is_customer_visible=True,
    ):

        return OrderStatusHistory.objects.create(
            order=order,
            previous_status=previous_status,
            new_status=new_status,
            changed_by=changed_by,
            notes=notes,
            is_customer_visible=is_customer_visible,
        )

    @staticmethod
    @transaction.atomic
    def update_order_status(
        actor,
        order_id,
        new_status,
        notes="",
    ):

        if not (
            actor
            and actor.is_authenticated
            and actor.is_active
            and actor.is_superuser
        ):
            raise ValidationError(
                "Only authorized administrators "
                "can update order status."
            )

        if not isinstance(notes, str) or len(notes) > 1000:
            raise ValidationError(
                "Invalid status notes."
            )

        try:
            order = (
                Order.objects.select_for_update()
                .get(
                    id=order_id,
                    is_active=True,
                    is_deleted=False,
                )
            )

        except (
            Order.DoesNotExist,
            ValidationError,
            ValueError,
        ):
            raise ValidationError(
                "Order not found."
            )

        previous_status = order.status

        validate_status_transition(
            previous_status,
            new_status,
        )

        # These transitions require dedicated
        # inventory and cancellation services.

        if new_status in (
            Order.OrderStatus.CONFIRMED,
            Order.OrderStatus.CANCELLED,
            Order.OrderStatus.RETURNED,
        ):
            raise ValidationError(
                "This transition requires a dedicated "
                "order processing service."
            )

        # Fulfilment status may only advance after the matching
        # shipment has reached its required stage. The order lock
        # above preserves the order -> shipment lock order used by
        # the shipping service.
        from apps.shipping.models import Shipment

        required_shipment_statuses = {
            Order.OrderStatus.PACKED: Shipment.ShipmentStatus.PACKED,
            Order.OrderStatus.SHIPPED: Shipment.ShipmentStatus.PICKED_UP,
            Order.OrderStatus.OUT_FOR_DELIVERY: (
                Shipment.ShipmentStatus.OUT_FOR_DELIVERY
            ),
            Order.OrderStatus.DELIVERED: Shipment.ShipmentStatus.DELIVERED,
        }

        required_status = required_shipment_statuses.get(new_status)
        if required_status is not None:
            shipment = Shipment.objects.select_for_update().filter(
                order=order,
                is_active=True,
                is_deleted=False,
            ).first()

            if shipment is None:
                raise ValidationError(
                    "A shipment is required for this order status transition."
                )

            if shipment.status != required_status:
                raise ValidationError(
                    "Shipment status does not permit this order status transition."
                )

        order.status = new_status

        now = timezone.now()

        if new_status == Order.OrderStatus.SHIPPED:
            order.shipped_at = now

        elif new_status == Order.OrderStatus.DELIVERED:
            order.delivered_at = now

        order.save()

        OrderService._record_status_history(
            order=order,
            previous_status=previous_status,
            new_status=new_status,
            changed_by=actor,
            notes=notes,
            is_customer_visible=False,
        )

        return order
