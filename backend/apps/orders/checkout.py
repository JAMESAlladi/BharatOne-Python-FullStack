"""
Transactional checkout service for BharatOne.
"""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.cart.models import Cart
from apps.products.models import Product
from apps.integrations.shipping import ShippingIntegrationService

from .models import Order, OrderItem

from .services import (
    ShippingAddressService,
    OrderService,
)

from .validators import (
    validate_customer,
    validate_checkout,
    validate_idempotency_key,
    validate_order_amounts,
)


User = get_user_model()


class CheckoutService:
    """
    Convert customer shopping carts into orders.
    """

    @staticmethod
    def calculate_shipping_charge(
        subtotal,
        shipping_address_snapshot,
        payment_method="cod",
    ):
        """
        Calculate standard shipping using the
        customer's validated shipping address.
        """

        return ShippingIntegrationService.calculate_checkout_shipping(
            shipping_address_snapshot=shipping_address_snapshot,
            subtotal=subtotal,
            payment_method=payment_method,
            shipping_type="standard",
        )

    @staticmethod
    def calculate_tax_amount(subtotal):
        """
        Temporary development tax policy.
        """

        return Decimal("0.00")

    @staticmethod
    def create_product_snapshot(product):

        return {
            "product_id": str(product.id),
            "name": product.name,
            "slug": product.slug,
            "sku": product.sku,
            "category": product.category.name,
            "brand": (
                product.brand.name
                if product.brand
                else None
            ),
            "seller_id": str(product.seller_id),
            "currency": product.currency,
            "original_price": str(product.price),
            "selling_price": str(product.selling_price),
        }

    @staticmethod
    def calculate_order_amounts(
        items,
        shipping_address_snapshot,
        payment_method="cod",
    ):

        subtotal = Decimal("0.00")
        discount_amount = Decimal("0.00")

        for item in items:

            original_price = item.product.price
            selling_price = item.product.selling_price

            subtotal += (
                original_price * item.quantity
            )

            discount_amount += (
                (original_price - selling_price)
                * item.quantity
            )

        discounted_subtotal = (
            subtotal - discount_amount
        )

        tax_amount = (
            CheckoutService.calculate_tax_amount(
                discounted_subtotal
            )
        )

        shipping_charge = (
            CheckoutService.calculate_shipping_charge(
                subtotal=discounted_subtotal,
                shipping_address_snapshot=shipping_address_snapshot,
                payment_method=payment_method,
            )
        )

        total_amount = (
            subtotal
            - discount_amount
            + tax_amount
            + shipping_charge
        )

        validate_order_amounts(
            subtotal=subtotal,
            discount_amount=discount_amount,
            tax_amount=tax_amount,
            shipping_charge=shipping_charge,
            total_amount=total_amount,
        )

        return {
            "subtotal": subtotal,
            "discount_amount": discount_amount,
            "tax_amount": tax_amount,
            "shipping_charge": shipping_charge,
            "total_amount": total_amount,
        }

    @staticmethod
    @transaction.atomic
    def create_order(
        user,
        shipping_address_id,
        idempotency_key,
        payment_method="cod",
        customer_notes="",
    ):
        """
        Create an order from the customer's cart.

        Inventory reservation must succeed before
        the transaction can be committed.
        """

        validate_customer(user)

        checkout_key = validate_idempotency_key(
            idempotency_key
        )

        user = User.objects.select_for_update().get(
            pk=user.pk
        )

        validate_customer(user)

        # Return an existing order for repeated requests.

        existing_order = Order.objects.filter(
            user=user,
            idempotency_key=checkout_key,
        ).first()

        if existing_order:

            if (
                str(existing_order.shipping_address_id)
                != str(shipping_address_id)
                or existing_order.payment_method
                != payment_method
                or existing_order.customer_notes
                != customer_notes
            ):
                raise ValidationError(
                    "This checkout key was already used "
                    "with different checkout details."
                )

            return existing_order

        shipping_address = (
            ShippingAddressService.get_address(
                user=user,
                address_id=shipping_address_id,
            )
        )

        try:
            cart = Cart.objects.select_for_update().get(
                user=user,
                is_active=True,
                is_deleted=False,
            )

        except Cart.DoesNotExist:
            raise ValidationError(
                "Shopping cart not found."
            )

        # Lock product records in a consistent order.

        product_ids = list(
            cart.items.filter(
                is_active=True,
                is_deleted=False,
            ).values_list(
                "product_id",
                flat=True,
            )
        )

        list(
            Product.objects.select_for_update()
            .filter(id__in=product_ids)
            .order_by("id")
        )

        checkout_data = validate_checkout(
            user=user,
            cart=cart,
            shipping_address=shipping_address,
            payment_method=payment_method,
            idempotency_key=checkout_key,
            customer_notes=customer_notes,
        )

        items = checkout_data["items"]

        address_snapshot = (
            ShippingAddressService.create_address_snapshot(
                user,
                shipping_address,
            )
        )

        amounts = (
            CheckoutService.calculate_order_amounts(
                items=items,
                shipping_address_snapshot=address_snapshot,
                payment_method=payment_method,
            )
        )

        order = Order.objects.create(
            user=user,
            shipping_address=shipping_address,
            shipping_address_snapshot=address_snapshot,
            idempotency_key=checkout_key,
            status=Order.OrderStatus.PENDING,
            payment_status=Order.PaymentStatus.PENDING,
            payment_method=payment_method,
            currency=cart.currency,
            customer_notes=customer_notes,
            **amounts,
        )

        for cart_item in items:

            product = cart_item.product

            OrderItem.objects.create(
                order=order,
                product=product,
                seller=product.seller,
                product_name=product.name,
                product_slug=product.slug,
                product_sku=product.sku,
                product_snapshot=(
                    CheckoutService
                    .create_product_snapshot(product)
                ),
                quantity=cart_item.quantity,
                original_unit_price=product.price,
                unit_price=product.selling_price,
            )

        # Import here to avoid circular imports.
        # This service will be created in Step 6.12.

        from .inventory import InventoryReservationService

        InventoryReservationService.reserve_order(
            order
        )

        OrderService._record_status_history(
            order=order,
            previous_status="",
            new_status=Order.OrderStatus.PENDING,
            changed_by=user,
            notes="Order successfully created.",
            is_customer_visible=True,
        )

        # Clear the cart only after successful reservation.

        cart.items.filter(
            is_active=True,
            is_deleted=False,
        ).update(
            is_deleted=True,
            deleted_at=timezone.now(),
            updated_at=timezone.now(),
        )

        return order
