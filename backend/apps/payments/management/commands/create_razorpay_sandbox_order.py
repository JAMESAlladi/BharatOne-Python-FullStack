"""Create a controlled Razorpay sandbox demonstration order."""

from decimal import Decimal
from uuid import uuid5, NAMESPACE_URL

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from apps.cart.services import CartService
from apps.products.models import Category, Product, Inventory
from apps.orders.models import Order, ShippingAddress
from apps.orders.checkout import CheckoutService
from apps.orders.validators import validate_payment_method
from apps.shipping.models import ShippingZone
from apps.payments.gateway import RazorpayGateway
from apps.payments.services import PaymentService


User = get_user_model()


class Command(BaseCommand):

    help = "Create one isolated Razorpay test order."

    def handle(self, *args, **options):

        if (
            connection.settings_dict["NAME"] != "bharatone_dev"
            or connection.settings_dict["HOST"] != "db"
        ):
            raise CommandError("Docker development database required.")

        validate_payment_method("card")
        RazorpayGateway.validate_configuration()

        checkout_key = uuid5(
            NAMESPACE_URL,
            "bharatone-razorpay-demo-001-checkout",
        )

        payment_key = uuid5(
            NAMESPACE_URL,
            "bharatone-razorpay-demo-001-payment",
        )

        with transaction.atomic():

            customer, _ = User.objects.get_or_create(
                username="razorpay_sandbox_customer",
                defaults={
                    "email": "sandbox-customer@example.com",
                    "role": "customer",
                    "password": make_password(None),
                },
            )

            order = Order.objects.filter(
                user=customer,
                idempotency_key=checkout_key,
            ).first()

            if not order:

                seller, _ = User.objects.get_or_create(
                    username="razorpay_sandbox_seller",
                    defaults={
                        "email": "sandbox-seller@example.com",
                        "role": "seller",
                        "password": make_password(None),
                    },
                )

                category, _ = Category.objects.get_or_create(
                    slug="razorpay-sandbox",
                    defaults={"name": "Sandbox Products"},
                )

                product, _ = Product.objects.get_or_create(
                    sku="RAZORPAY-DEMO-001",
                    defaults={
                        "name": "Sandbox Test Product",
                        "slug": "razorpay-sandbox-product",
                        "short_description": "Test product",
                        "description": "Simulated purchase only",
                        "category": category,
                        "seller": seller,
                        "price": Decimal("10.00"),
                        "currency": "INR",
                        "status": Product.Status.PUBLISHED,
                    },
                )

                Inventory.objects.get_or_create(
                    product=product,
                    defaults={
                        "quantity": 10,
                        "reserved_quantity": 0,
                        "low_stock_threshold": 1,
                        "warehouse_location": "Sandbox Warehouse",
                    },
                )

                ShippingZone.objects.get_or_create(
                    postal_code_prefix="500001",
                    defaults={
                        "name": "Sandbox Hyderabad Zone",
                        "code": "sandbox-hyderabad",
                        "state": "Telangana",
                        "city": "Hyderabad",
                        "country": "IN",
                        "standard_shipping_charge": Decimal("0.00"),
                        "supports_standard": True,
                    },
                )

                address, _ = ShippingAddress.objects.get_or_create(
                    user=customer,
                    postal_code="500001",
                    defaults={
                        "full_name": "Sandbox Customer",
                        "phone_number": "+919876543210",
                        "address_type": "home",
                        "address_line_1": "Sandbox Test Address",
                        "city": "Hyderabad",
                        "state": "Telangana",
                        "country": "IN",
                        "is_default": True,
                    },
                )

                CartService.add_item(customer, product.id, 1)

                order = CheckoutService.create_order(
                    user=customer,
                    shipping_address_id=address.id,
                    idempotency_key=checkout_key,
                    payment_method="card",
                    customer_notes="Razorpay sandbox demo 001",
                )

        payment = PaymentService.initialize_payment(
            user=customer,
            order_id=order.id,
            idempotency_key=payment_key,
        )

        self.stdout.write(f"BharatOne Order ID: {order.id}")
        self.stdout.write(f"Payment ID: {payment.id}")

        payment = PaymentService.create_gateway_order(
            user=customer,
            payment_id=payment.id,
        )

        self.stdout.write(f"Razorpay Order ID: {payment.gateway_order_id}")
        self.stdout.write(f"Amount: INR {payment.amount}")
        self.stdout.write(f"Amount in paise: {payment.amount_in_paise}")
        self.stdout.write(f"Payment Status: {payment.status}")
        self.stdout.write(f"Test Mode: {payment.is_test_mode}")

        self.stdout.write(
            self.style.SUCCESS("SANDBOX ORDER CREATED")
        )
