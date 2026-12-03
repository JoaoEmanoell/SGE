from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError
from brands.models import Brand
from categories.models import Category
from products.models import Product
from suppliers.models import Suppliers
from inflows.models import Inflow
from outflows.models import Outflow
from products.serializers import ProductSerializer
from django.db import IntegrityError, transaction


class ProductTestCase(TestCase):

    def setUp(self):
        self.brand = Brand.objects.create(
            name='Marca Teste'
        )

        self.category = Category.objects.create(
            name='Categoria Teste'
        )

        self.product = Product.objects.create(
            title='Produto Teste',
            brand=self.brand,
            category=self.category,
            description='Produto para testes automatizados',
            serie_number='TESTE001',
            cost_price=Decimal('50.00'),
            selling_price=Decimal('149.00')
        )

    def test_product_creation(self):
        self.assertEqual(
            self.product.title,
            'Produto Teste'
        )

    def test_initial_stock_is_zero(self):
        self.assertEqual(self.product.quantity, 0)

    def test_product_cost_price(self):
        self.assertEqual(
            self.product.cost_price,
            Decimal('50.00')
        )

    def test_product_selling_price(self):
        self.assertEqual(
            self.product.selling_price,
            Decimal('149.00')
        )

    def test_negative_cost_price(self):
        self.product.cost_price = Decimal('-10.00')

        with self.assertRaises(ValidationError):
            self.product.full_clean()

    def test_negative_selling_price(self):
        self.product.selling_price = Decimal('-10.00')

        with self.assertRaises(ValidationError):
            self.product.full_clean()

    def test_negative_stock(self):
        self.product.quantity = -10

        with self.assertRaises(ValidationError):
            self.product.full_clean()

    def test_product_string_representation(self):
        self.assertEqual(
            str(self.product),
            'Produto Teste'
        )

    def test_serializer_quantity_is_read_only(self):
        serializer = ProductSerializer(
            instance=self.product,
            data={'quantity': 999},
            partial=True
        )

        self.assertTrue(serializer.is_valid())
        serializer.save()

        self.product.refresh_from_db()

        self.assertEqual(self.product.quantity, 0)

    def test_serializer_creation_ignores_quantity(self):
        serializer = ProductSerializer(
            data={
                'title': 'Novo Produto',
                'brand': self.brand.pk,
                'category': self.category.pk,
                'cost_price': '50.00',
                'selling_price': '149.00',
                'quantity': 999,
            }
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors
        )

        product = serializer.save()
        product.refresh_from_db()

        self.assertEqual(product.quantity, 0)

    def test_serializer_preserves_updated_stock(self):
        supplier = Suppliers.objects.create(
            name='Fornecedor Teste'
        )

        Inflow.objects.create(
            supplier=supplier,
            product=self.product,
            quantity=100
        )

        stale_product = Product.objects.get(
            pk=self.product.pk
        )

        Outflow.objects.create(
            product=self.product,
            quantity=30
        )

        self.assertEqual(stale_product.quantity, 100)

        serializer = ProductSerializer(
            instance=stale_product,
            data={'title': 'Produto Atualizado'},
            partial=True
        )

        self.assertTrue(serializer.is_valid())
        serializer.save()

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.title,
            'Produto Atualizado'
        )
        self.assertEqual(self.product.quantity, 70)

    def test_update_fields_preserves_stock(self):
        supplier = Suppliers.objects.create(
            name='Fornecedor Teste'
        )

        stale_product = Product.objects.get(
            pk=self.product.pk
        )

        Inflow.objects.create(
            supplier=supplier,
            product=self.product,
            quantity=100
        )

        stale_product.title = 'Produto Atualizado'
        stale_product.save(
            update_fields=['title', 'updated_at']
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.title,
            'Produto Atualizado'
        )
        self.assertEqual(self.product.quantity, 100)

    def test_database_rejects_negative_cost_price(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Product.objects.filter(
                    pk=self.product.pk
                ).update(
                    cost_price=Decimal('-10.00')
                )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.cost_price,
            Decimal('50.00')
        )

    def test_database_rejects_negative_selling_price(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Product.objects.filter(
                    pk=self.product.pk
                ).update(
                    selling_price=Decimal('-10.00')
                )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.selling_price,
            Decimal('149.00')
        )

    def test_database_rejects_negative_stock(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Product.objects.filter(
                    pk=self.product.pk
                ).update(
                    quantity=-10
                )

        self.product.refresh_from_db()

        self.assertEqual(self.product.quantity, 0)
