from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from brands.models import Brand
from categories.models import Category
from suppliers.models import Suppliers
from products.models import Product
from inflows.models import Inflow
from outflows.models import Outflow


class PriceSnapshotTestCase(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser(
            username='admin_snapshot_teste',
            password='SenhaTeste123!'
        )

        cls.brand = Brand.objects.create(
            name='Marca Teste'
        )

        cls.category = Category.objects.create(
            name='Categoria Teste'
        )

        cls.supplier = Suppliers.objects.create(
            name='Fornecedor Teste'
        )

        cls.product = Product.objects.create(
            title='Produto Teste',
            brand=cls.brand,
            category=cls.category,
            cost_price=Decimal('50.00'),
            selling_price=Decimal('149.00')
        )

        Inflow.objects.create(
            supplier=cls.supplier,
            product=cls.product,
            quantity=100
        )

    def setUp(self):
        refresh = RefreshToken.for_user(self.user)

        self.client.credentials(
            HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}'
        )

        self.list_url = reverse(
            'outflow-create-list-api-view'
        )

    def create_outflow(self, quantity=10, **kwargs):
        return Outflow.objects.create(
            product=self.product,
            quantity=quantity,
            **kwargs
        )

    def update_product_prices(self):
        Product.objects.filter(
            pk=self.product.pk
        ).update(
            cost_price=Decimal('60.00'),
            selling_price=Decimal('200.00')
        )

    def assert_prices(self, outflow, cost, selling):
        outflow.refresh_from_db()

        self.assertEqual(
            outflow.unit_cost_price,
            Decimal(cost)
        )

        self.assertEqual(
            outflow.unit_selling_price,
            Decimal(selling)
        )

    def assert_stock(self, quantity):
        self.product.refresh_from_db()

        self.assertEqual(
            self.product.quantity,
            quantity
        )

    def test_outflow_captures_current_prices(self):
        outflow = self.create_outflow()

        self.assert_prices(
            outflow,
            '50.00',
            '149.00'
        )

        self.assert_stock(90)

    def test_price_changes_preserve_history(self):
        outflow = self.create_outflow()

        self.update_product_prices()

        self.assert_prices(
            outflow,
            '50.00',
            '149.00'
        )

        self.assert_stock(90)

    def test_new_outflow_captures_updated_prices(self):
        first_outflow = self.create_outflow()

        self.update_product_prices()

        second_outflow = self.create_outflow()

        self.assert_prices(
            first_outflow,
            '50.00',
            '149.00'
        )

        self.assert_prices(
            second_outflow,
            '60.00',
            '200.00'
        )

        self.assert_stock(80)

    def test_stale_product_uses_database_prices(self):
        self.update_product_prices()

        self.assertEqual(
            self.product.selling_price,
            Decimal('149.00')
        )

        outflow = self.create_outflow()

        self.assert_prices(
            outflow,
            '60.00',
            '200.00'
        )

    def test_manual_snapshot_values_are_ignored(self):
        outflow = self.create_outflow(
            unit_cost_price=Decimal('1.00'),
            unit_selling_price=Decimal('9999.00')
        )

        self.assert_prices(
            outflow,
            '50.00',
            '149.00'
        )

    def test_api_captures_prices(self):
        response = self.client.post(
            self.list_url,
            {
                'product': self.product.pk,
                'quantity': 10,
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data
        )

        self.assertEqual(
            response.data['unit_cost_price'],
            '50.00'
        )

        self.assertEqual(
            response.data['unit_selling_price'],
            '149.00'
        )

        self.assert_stock(90)

    def test_api_ignores_manipulated_prices(self):
        response = self.client.post(
            self.list_url,
            {
                'product': self.product.pk,
                'quantity': 10,
                'unit_cost_price': '1.00',
                'unit_selling_price': '9999.00',
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data
        )

        outflow = Outflow.objects.get(
            pk=response.data['id']
        )

        self.assert_prices(
            outflow,
            '50.00',
            '149.00'
        )

        self.assert_stock(90)

    def test_snapshot_update_is_blocked(self):
        outflow = self.create_outflow()

        outflow.unit_cost_price = Decimal('1.00')
        outflow.unit_selling_price = Decimal('9999.00')

        with self.assertRaises(ValidationError):
            outflow.save()

        self.assert_prices(
            outflow,
            '50.00',
            '149.00'
        )

        self.assert_stock(90)

    def test_queryset_snapshot_update_is_blocked(self):
        outflow = self.create_outflow()

        with self.assertRaises(ValidationError):
            Outflow.objects.filter(
                pk=outflow.pk
            ).update(
                unit_selling_price=Decimal('9999.00')
            )

        self.assert_prices(
            outflow,
            '50.00',
            '149.00'
        )

    def test_database_rejects_negative_cost_price(self):
        outflow = self.create_outflow()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Outflow._base_manager.filter(
                    pk=outflow.pk
                ).update(
                    unit_cost_price=Decimal('-1.00')
                )

        self.assert_prices(
            outflow,
            '50.00',
            '149.00'
        )

    def test_database_rejects_negative_selling_price(self):
        outflow = self.create_outflow()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Outflow._base_manager.filter(
                    pk=outflow.pk
                ).update(
                    unit_selling_price=Decimal('-1.00')
                )

        self.assert_prices(
            outflow,
            '50.00',
            '149.00'
        )

    def test_database_rejects_partial_snapshot(self):
        outflow = self.create_outflow()

        for field in (
            'unit_cost_price',
            'unit_selling_price',
        ):
            with self.subTest(field=field):
                with self.assertRaises(IntegrityError):
                    with transaction.atomic():
                        Outflow._base_manager.filter(
                            pk=outflow.pk
                        ).update(**{field: None})

                self.assert_prices(
                    outflow,
                    '50.00',
                    '149.00'
                )

    def test_legacy_snapshot_allows_null_prices(self):
        outflow = self.create_outflow()

        Outflow._base_manager.filter(
            pk=outflow.pk
        ).update(
            unit_cost_price=None,
            unit_selling_price=None
        )

        outflow.refresh_from_db()

        self.assertIsNone(outflow.unit_cost_price)
        self.assertIsNone(outflow.unit_selling_price)

        self.assert_stock(90)

    def test_insufficient_stock_rolls_back_snapshot(self):
        with self.assertRaises(ValidationError):
            self.create_outflow(quantity=150)

        self.assertEqual(
            Outflow.objects.count(),
            0
        )

        self.assert_stock(100)

    def test_zero_prices_are_preserved(self):
        Product.objects.filter(
            pk=self.product.pk
        ).update(
            cost_price=Decimal('0.00'),
            selling_price=Decimal('0.00')
        )

        outflow = self.create_outflow()

        self.assert_prices(
            outflow,
            '0.00',
            '0.00'
        )

        self.assert_stock(90)
