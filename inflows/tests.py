from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError
from brands.models import Brand
from categories.models import Category
from suppliers.models import Suppliers
from products.models import Product
from inflows.models import Inflow
from django.db import IntegrityError, transaction


class InflowTestCase(TestCase):

    def setUp(self):
        self.brand = Brand.objects.create(
            name='Marca Teste'
        )

        self.category = Category.objects.create(
            name='Categoria Teste'
        )

        self.supplier = Suppliers.objects.create(
            name='Fornecedor Teste'
        )

        self.product = Product.objects.create(
            title='Produto Teste',
            brand=self.brand,
            category=self.category,
            cost_price=Decimal('50.00'),
            selling_price=Decimal('149.00')
        )

    def create_inflow(self, quantity=100):
        return Inflow.objects.create(
            supplier=self.supplier,
            product=self.product,
            quantity=quantity,
            description='Entrada de teste'
        )

    def test_inflow_creation(self):
        inflow = self.create_inflow()

        self.assertEqual(inflow.quantity, 100)
        self.assertEqual(inflow.product, self.product)
        self.assertEqual(inflow.supplier, self.supplier)
        self.assertEqual(Inflow.objects.count(), 1)

    def test_inflow_increases_stock(self):
        self.create_inflow()

        self.product.refresh_from_db()

        self.assertEqual(self.product.quantity, 100)

    def test_multiple_inflows(self):
        self.create_inflow(100)
        self.create_inflow(50)

        self.product.refresh_from_db()

        self.assertEqual(self.product.quantity, 150)
        self.assertEqual(Inflow.objects.count(), 2)

    def test_zero_quantity_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.create_inflow(0)

        self.product.refresh_from_db()

        self.assertEqual(self.product.quantity, 0)
        self.assertEqual(Inflow.objects.count(), 0)

    def test_negative_quantity_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.create_inflow(-10)

        self.product.refresh_from_db()

        self.assertEqual(self.product.quantity, 0)
        self.assertEqual(Inflow.objects.count(), 0)

    def test_inflow_update_is_blocked(self):
        inflow = self.create_inflow()

        inflow.quantity = 200

        with self.assertRaises(ValidationError):
            inflow.save()

        inflow.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(inflow.quantity, 100)
        self.assertEqual(self.product.quantity, 100)

    def test_inflow_delete_is_blocked(self):
        inflow = self.create_inflow()

        with self.assertRaises(ValidationError):
            inflow.delete()

        self.product.refresh_from_db()

        self.assertEqual(Inflow.objects.count(), 1)
        self.assertEqual(self.product.quantity, 100)

    def test_queryset_update_is_blocked(self):
        inflow = self.create_inflow()

        with self.assertRaises(ValidationError):
            Inflow.objects.filter(pk=inflow.pk).update(
                quantity=200
            )

        inflow.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(inflow.quantity, 100)
        self.assertEqual(self.product.quantity, 100)

    def test_queryset_delete_is_blocked(self):
        self.create_inflow()

        with self.assertRaises(ValidationError):
            Inflow.objects.all().delete()

        self.product.refresh_from_db()

        self.assertEqual(Inflow.objects.count(), 1)
        self.assertEqual(self.product.quantity, 100)

    def test_bulk_create_is_blocked(self):
        inflow = Inflow(
            supplier=self.supplier,
            product=self.product,
            quantity=100
        )

        with self.assertRaises(ValidationError):
            Inflow.objects.bulk_create([inflow])

        self.product.refresh_from_db()

        self.assertEqual(Inflow.objects.count(), 0)
        self.assertEqual(self.product.quantity, 0)

    def test_bulk_update_is_blocked(self):
        inflow = self.create_inflow()

        inflow.quantity = 200

        with self.assertRaises(ValidationError):
            Inflow.objects.bulk_update(
                [inflow],
                ['quantity']
            )

        inflow.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(inflow.quantity, 100)
        self.assertEqual(self.product.quantity, 100)

    def test_inflow_string_representation(self):
        inflow = self.create_inflow()

        self.assertEqual(
            str(inflow),
            self.product.title
        )

    def test_database_rejects_zero_quantity(self):
        inflow = self.create_inflow()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Inflow._base_manager.filter(
                    pk=inflow.pk
                ).update(quantity=0)

        inflow.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(inflow.quantity, 100)
        self.assertEqual(self.product.quantity, 100)

    def test_database_rejects_negative_quantity(self):
        inflow = self.create_inflow()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Inflow._base_manager.filter(
                    pk=inflow.pk
                ).update(quantity=-10)

        inflow.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(inflow.quantity, 100)
        self.assertEqual(self.product.quantity, 100)
