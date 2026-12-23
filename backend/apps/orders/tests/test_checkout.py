"""
BharatOne - Checkout Service Automated Tests.
"""

from decimal import Decimal
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.products.models import (
    Category,
    Brand,
    Product,
    Inventory,
)

from apps.cart.models import CartItem
from apps.cart.services import CartService

from apps.orders.models import (
    ShippingAddress,
    Order,
    OrderItem,
    OrderStatusHistory,
    InventoryReservation,
)

from apps.orders.checkout import CheckoutService


User = get_user_model()


class CheckoutServiceTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        from apps.orders.tests.shipping_fixtures import create_test_shipping_zones
        create_test_shipping_zones()

        cls.customer = User.objects.create_user(
            username="checkout_customer",
            email="checkout.customer@example.com",
            password="TestPassword123!",
        )

        cls.other_customer = User.objects.create_user(
            username="checkout_other",
            email="checkout.other@example.com",
            password="TestPassword123!",
        )

        cls.seller = User.objects.create_user(
            username="checkout_seller",
            email="checkout.seller@example.com",
            password="TestPassword123!",
        )

        cls.seller.role = "seller"
        cls.seller.save(update_fields=["role"])

        cls.category = Category.objects.create(
            name="Electronics",
            slug="checkout-electronics",
        )

        cls.brand = Brand.objects.create(
            name="Test Brand",
            slug="checkout-brand",
        )

        cls.product = Product.objects.create(
            name="Test Smartphone",
            slug="checkout-smartphone",
            sku="CHECKOUT-001",
            short_description="Test smartphone",
            description="Checkout test product",
            category=cls.category,
            brand=cls.brand,
            seller=cls.seller,
            price=Decimal("20000.00"),
            discount_price=Decimal("18000.00"),
            currency="INR",
            status=Product.Status.PUBLISHED,
        )

        cls.inventory = Inventory.objects.create(
            product=cls.product,
            quantity=100,
            reserved_quantity=0,
            low_stock_threshold=10,
            warehouse_location="Hyderabad",
        )

        cls.address = ShippingAddress.objects.create(
            user=cls.customer,
            full_name="Checkout Customer",
            phone_number="+919876543210",
            address_type="home",
            address_line_1="Test Street",
            city="Hyderabad",
            state="Telangana",
            postal_code="500001",
            country="IN",
            is_default=True,
        )

        cls.other_address = ShippingAddress.objects.create(
            user=cls.other_customer,
            full_name="Other Customer",
            phone_number="+919876543211",
            address_type="home",
            address_line_1="Other Street",
            city="Mumbai",
            state="Maharashtra",
            postal_code="400001",
            country="IN",
            is_default=True,
        )

    def setUp(self):

        self.idempotency_key = uuid4()

        CartService.add_item(
            self.customer,
            self.product.id,
            2,
        )

    def create_order(self, **kwargs):

        data = {
            "user": self.customer,
            "shipping_address_id": self.address.id,
            "idempotency_key": self.idempotency_key,
            "payment_method": "cod",
            "customer_notes": "",
        }

        data.update(kwargs)

        return CheckoutService.create_order(**data)


class CheckoutOrderCreationTests(CheckoutServiceTestCase):

    def test_successful_checkout(self):

        order = self.create_order()

        self.assertIsInstance(order, Order)

    def test_order_customer(self):

        order = self.create_order()

        self.assertEqual(
            order.user,
            self.customer,
        )

    def test_order_shipping_address(self):

        order = self.create_order()

        self.assertEqual(
            order.shipping_address,
            self.address,
        )

    def test_order_pending_status(self):

        order = self.create_order()

        self.assertEqual(
            order.status,
            Order.OrderStatus.PENDING,
        )

    def test_order_payment_status(self):

        order = self.create_order()

        self.assertEqual(
            order.payment_status,
            Order.PaymentStatus.PENDING,
        )

    def test_order_payment_method(self):

        order = self.create_order()

        self.assertEqual(
            order.payment_method,
            Order.PaymentMethod.COD,
        )

    def test_order_currency(self):

        order = self.create_order()

        self.assertEqual(order.currency, "INR")

    def test_order_customer_notes(self):

        order = self.create_order(
            customer_notes="Deliver before evening."
        )

        self.assertEqual(
            order.customer_notes,
            "Deliver before evening.",
        )

    def test_order_idempotency_key(self):

        order = self.create_order()

        self.assertEqual(
            order.idempotency_key,
            self.idempotency_key,
        )

    def test_order_address_snapshot(self):

        order = self.create_order()

        self.assertEqual(
            order.shipping_address_snapshot["city"],
            "Hyderabad",
        )

    def test_address_snapshot_preserved(self):

        order = self.create_order()

        self.address.city = "Bengaluru"
        self.address.save(update_fields=["city"])

        order.refresh_from_db()

        self.assertEqual(
            order.shipping_address_snapshot["city"],
            "Hyderabad",
        )


class CheckoutPricingTests(CheckoutServiceTestCase):

    def test_order_subtotal(self):

        order = self.create_order()

        self.assertEqual(
            order.subtotal,
            Decimal("40000.00"),
        )

    def test_order_discount(self):

        order = self.create_order()

        self.assertEqual(
            order.discount_amount,
            Decimal("4000.00"),
        )

    def test_order_tax(self):

        order = self.create_order()

        self.assertEqual(
            order.tax_amount,
            Decimal("0.00"),
        )

    def test_order_shipping_charge(self):

        order = self.create_order()

        self.assertEqual(
            order.shipping_charge,
            Decimal("0.00"),
        )

    def test_order_total_amount(self):

        order = self.create_order()

        self.assertEqual(
            order.total_amount,
            Decimal("36000.00"),
        )

    def test_order_item_quantity(self):

        order = self.create_order()

        item = OrderItem.objects.get(order=order)

        self.assertEqual(item.quantity, 2)

    def test_order_item_original_price(self):

        order = self.create_order()

        item = OrderItem.objects.get(order=order)

        self.assertEqual(
            item.original_unit_price,
            Decimal("20000.00"),
        )

    def test_order_item_selling_price(self):

        order = self.create_order()

        item = OrderItem.objects.get(order=order)

        self.assertEqual(
            item.unit_price,
            Decimal("18000.00"),
        )

    def test_order_item_total(self):

        order = self.create_order()

        item = OrderItem.objects.get(order=order)

        self.assertEqual(
            item.total_amount,
            Decimal("36000.00"),
        )

    def test_product_price_snapshot_preserved(self):

        order = self.create_order()

        self.product.price = Decimal("25000.00")
        self.product.discount_price = Decimal("22000.00")

        self.product.save(
            update_fields=["price", "discount_price"]
        )

        item = OrderItem.objects.get(order=order)

        self.assertEqual(
            item.unit_price,
            Decimal("18000.00"),
        )


class CheckoutInventoryTests(CheckoutServiceTestCase):

    def test_inventory_reservation_created(self):

        order = self.create_order()

        self.assertEqual(
            InventoryReservation.objects.filter(
                order=order
            ).count(),
            1,
        )

    def test_reserved_quantity(self):

        self.create_order()

        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.reserved_quantity,
            2,
        )

    def test_stock_not_deducted_before_confirmation(self):

        self.create_order()

        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.quantity,
            100,
        )

    def test_reservation_status(self):

        order = self.create_order()

        reservation = InventoryReservation.objects.get(
            order=order
        )

        self.assertEqual(
            reservation.status,
            InventoryReservation.ReservationStatus.RESERVED,
        )

    def test_reservation_quantity(self):

        order = self.create_order()

        reservation = InventoryReservation.objects.get(
            order=order
        )

        self.assertEqual(
            reservation.quantity,
            2,
        )

    def test_reservation_not_expired(self):

        order = self.create_order()

        reservation = InventoryReservation.objects.get(
            order=order
        )

        self.assertFalse(reservation.is_expired)


class CheckoutCartTests(CheckoutServiceTestCase):

    def test_cart_cleared_after_checkout(self):

        self.create_order()

        items = CartItem.objects.filter(
            cart__user=self.customer,
            is_active=True,
            is_deleted=False,
        )

        self.assertEqual(items.count(), 0)

    def test_cart_items_soft_deleted(self):

        self.create_order()

        items = CartItem.objects.filter(
            cart__user=self.customer,
            is_deleted=True,
        )

        self.assertEqual(items.count(), 1)

    def test_empty_cart_checkout_rejected(self):

        CartService.clear_cart(self.customer)

        with self.assertRaises(ValidationError):

            self.create_order()

    def test_initial_order_history_created(self):

        order = self.create_order()

        history = OrderStatusHistory.objects.get(
            order=order
        )

        self.assertEqual(
            history.new_status,
            Order.OrderStatus.PENDING,
        )

        self.assertTrue(
            history.is_customer_visible
        )


class CheckoutIdempotencyTests(CheckoutServiceTestCase):

    def test_duplicate_checkout_returns_same_order(self):

        first_order = self.create_order()
        second_order = self.create_order()

        self.assertEqual(
            first_order.id,
            second_order.id,
        )

    def test_duplicate_checkout_creates_one_order(self):

        self.create_order()
        self.create_order()

        self.assertEqual(
            Order.objects.filter(
                user=self.customer
            ).count(),
            1,
        )

    def test_duplicate_checkout_does_not_reserve_twice(self):

        self.create_order()
        self.create_order()

        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.reserved_quantity,
            2,
        )

    def test_duplicate_checkout_creates_one_history(self):

        order = self.create_order()

        self.create_order()

        self.assertEqual(
            OrderStatusHistory.objects.filter(
                order=order
            ).count(),
            1,
        )

    def test_same_key_different_notes_rejected(self):

        self.create_order()

        with self.assertRaises(ValidationError):

            self.create_order(
                customer_notes="Different request"
            )

    def test_same_key_different_address_rejected(self):

        self.create_order()

        with self.assertRaises(ValidationError):

            self.create_order(
                shipping_address_id=self.other_address.id
            )


class CheckoutSecurityTests(CheckoutServiceTestCase):

    def test_other_customer_address_rejected(self):

        with self.assertRaises(ValidationError):

            self.create_order(
                shipping_address_id=self.other_address.id
            )

    def test_nonexistent_address_rejected(self):

        with self.assertRaises(ValidationError):

            self.create_order(
                shipping_address_id=uuid4()
            )

    def test_deleted_address_rejected(self):

        self.address.soft_delete()

        with self.assertRaises(ValidationError):

            self.create_order()

    def test_inactive_address_rejected(self):

        self.address.deactivate()

        with self.assertRaises(ValidationError):

            self.create_order()

    def test_seller_checkout_rejected(self):

        with self.assertRaises(ValidationError):

            self.create_order(user=self.seller)

    def test_inactive_customer_rejected(self):

        self.customer.is_active = False
        self.customer.save(update_fields=["is_active"])

        with self.assertRaises(ValidationError):

            self.create_order()

    def test_unsupported_payment_rejected(self):

        with self.assertRaises(ValidationError):

            self.create_order(payment_method="upi")

    def test_invalid_idempotency_key_rejected(self):

        with self.assertRaises(ValidationError):

            self.create_order(
                idempotency_key="invalid-key"
            )

    def test_excessive_customer_notes_rejected(self):

        with self.assertRaises(ValidationError):

            self.create_order(
                customer_notes="A" * 1001
            )


class CheckoutFailureTests(CheckoutServiceTestCase):

    def test_insufficient_stock_rejected(self):

        self.inventory.quantity = 1
        self.inventory.save(update_fields=["quantity"])

        with self.assertRaises(ValidationError):

            self.create_order()

    def test_unpublished_product_rejected(self):

        self.product.status = "draft"
        self.product.save(update_fields=["status"])

        with self.assertRaises(ValidationError):

            self.create_order()

    def test_deleted_product_rejected(self):

        self.product.soft_delete()

        with self.assertRaises(ValidationError):

            self.create_order()

    def test_failed_checkout_creates_no_order(self):

        self.inventory.quantity = 1
        self.inventory.save(update_fields=["quantity"])

        with self.assertRaises(ValidationError):

            self.create_order()

        self.assertFalse(
            Order.objects.filter(
                user=self.customer
            ).exists()
        )

    def test_failed_checkout_preserves_cart(self):

        self.inventory.quantity = 1
        self.inventory.save(update_fields=["quantity"])

        with self.assertRaises(ValidationError):

            self.create_order()

        self.assertTrue(
            CartItem.objects.filter(
                cart__user=self.customer,
                is_active=True,
                is_deleted=False,
            ).exists()
        )

    def test_failed_checkout_preserves_inventory(self):

        self.inventory.quantity = 1
        self.inventory.save(update_fields=["quantity"])

        with self.assertRaises(ValidationError):

            self.create_order()

        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.reserved_quantity,
            0,
        )

    def test_failed_checkout_creates_no_reservation(self):

        self.inventory.quantity = 1
        self.inventory.save(update_fields=["quantity"])

        with self.assertRaises(ValidationError):

            self.create_order()

        self.assertEqual(
            InventoryReservation.objects.count(),
            0,
        )
