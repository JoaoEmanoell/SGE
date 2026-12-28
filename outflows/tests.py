from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError
from brands.models import Brand
from categories.models import Category
from suppliers.models import Suppliers
from products.models import Product
from inflows.models import Inflow
from outflows.models import Outflow, OutboxEvent
from django.db import IntegrityError, transaction



class OutflowTestCase(TestCase):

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

        Inflow.objects.create(
            supplier=self.supplier,
            product=self.product,
            quantity=100,
            description='Estoque inicial de teste'
        )

        self.product.refresh_from_db()

    def create_outflow(self, quantity=30):
        return Outflow.objects.create(
            product=self.product,
            quantity=quantity,
            description='Saída de teste'
        )

    def test_outflow_creates_outbox_event(self):
        outflow = self.create_outflow()

        event = OutboxEvent.objects.get()

        self.assertEqual(
            event.payload['outflow_id'],
            outflow.pk
        )
        self.assertEqual(
            event.payload['event_id'],
            str(event.id)
        )
        self.assertEqual(
            event.payload['event_type'],
            'create_outflow'
        )
        self.assertIsNone(event.sent_at)

    def test_invalid_outflow_has_no_event(self):
        with self.assertRaises(ValidationError):
            self.create_outflow(150)

        self.assertEqual(OutboxEvent.objects.count(), 0)
        self.assertEqual(Outflow.objects.count(), 0)

    def test_outbox_transaction_rollback(self):
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                self.create_outflow(30)
                raise RuntimeError('Falha simulada')

        self.product.refresh_from_db()

        self.assertEqual(self.product.quantity, 100)
        self.assertEqual(Outflow.objects.count(), 0)
        self.assertEqual(OutboxEvent.objects.count(), 0)

    def test_multiple_outflows_have_distinct_events(self):
        self.create_outflow(10)
        self.create_outflow(20)

        events = OutboxEvent.objects.all()

        self.assertEqual(events.count(), 2)
        self.assertEqual(
            len(set(events.values_list('id', flat=True))),
            2
        )

    def test_outflow_creation(self):
        outflow = self.create_outflow()

        self.assertEqual(outflow.quantity, 30)
        self.assertEqual(outflow.product, self.product)
        self.assertEqual(Outflow.objects.count(), 1)

    def test_outflow_decreases_stock(self):
        self.create_outflow()

        self.product.refresh_from_db()

        self.assertEqual(self.product.quantity, 70)

    def test_multiple_outflows(self):
        self.create_outflow(30)
        self.create_outflow(20)

        self.product.refresh_from_db()

        self.assertEqual(self.product.quantity, 50)
        self.assertEqual(Outflow.objects.count(), 2)

    def test_exact_stock_quantity(self):
        self.create_outflow(100)

        self.product.refresh_from_db()

        self.assertEqual(self.product.quantity, 0)
        self.assertEqual(Outflow.objects.count(), 1)

    def test_insufficient_stock_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.create_outflow(150)

        self.product.refresh_from_db()

        self.assertEqual(self.product.quantity, 100)
        self.assertEqual(Outflow.objects.count(), 0)

    def test_empty_stock_is_rejected(self):
        self.create_outflow(100)

        with self.assertRaises(ValidationError):
            self.create_outflow(1)

        self.product.refresh_from_db()

        self.assertEqual(self.product.quantity, 0)
        self.assertEqual(Outflow.objects.count(), 1)

    def test_zero_quantity_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.create_outflow(0)

        self.product.refresh_from_db()

        self.assertEqual(self.product.quantity, 100)
        self.assertEqual(Outflow.objects.count(), 0)

    def test_negative_quantity_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.create_outflow(-10)

        self.product.refresh_from_db()

        self.assertEqual(self.product.quantity, 100)
        self.assertEqual(Outflow.objects.count(), 0)

    def test_outflow_rollback(self):
        self.create_outflow(30)

        with self.assertRaises(ValidationError):
            self.create_outflow(80)

        self.product.refresh_from_db()

        self.assertEqual(self.product.quantity, 70)
        self.assertEqual(Outflow.objects.count(), 1)
        self.assertEqual(
            Outflow.objects.first().quantity,
            30
        )

    def test_outflow_update_is_blocked(self):
        outflow = self.create_outflow()

        outflow.quantity = 50

        with self.assertRaises(ValidationError):
            outflow.save()

        outflow.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(outflow.quantity, 30)
        self.assertEqual(self.product.quantity, 70)

    def test_outflow_delete_is_blocked(self):
        outflow = self.create_outflow()

        with self.assertRaises(ValidationError):
            outflow.delete()

        self.product.refresh_from_db()

        self.assertEqual(Outflow.objects.count(), 1)
        self.assertEqual(self.product.quantity, 70)

    def test_queryset_update_is_blocked(self):
        outflow = self.create_outflow()

        with self.assertRaises(ValidationError):
            Outflow.objects.filter(pk=outflow.pk).update(
                quantity=50
            )

        outflow.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(outflow.quantity, 30)
        self.assertEqual(self.product.quantity, 70)

    def test_queryset_delete_is_blocked(self):
        self.create_outflow()

        with self.assertRaises(ValidationError):
            Outflow.objects.all().delete()

        self.product.refresh_from_db()

        self.assertEqual(Outflow.objects.count(), 1)
        self.assertEqual(self.product.quantity, 70)

    def test_bulk_create_is_blocked(self):
        outflow = Outflow(
            product=self.product,
            quantity=30
        )

        with self.assertRaises(ValidationError):
            Outflow.objects.bulk_create([outflow])

        self.product.refresh_from_db()

        self.assertEqual(Outflow.objects.count(), 0)
        self.assertEqual(self.product.quantity, 100)

    def test_bulk_update_is_blocked(self):
        outflow = self.create_outflow()

        outflow.quantity = 50

        with self.assertRaises(ValidationError):
            Outflow.objects.bulk_update(
                [outflow],
                ['quantity']
            )

        outflow.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(outflow.quantity, 30)
        self.assertEqual(self.product.quantity, 70)

    def test_outflow_string_representation(self):
        outflow = self.create_outflow()

        self.assertEqual(
            str(outflow),
            self.product.title
        )

    def test_database_rejects_zero_quantity(self):
        outflow = self.create_outflow()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Outflow._base_manager.filter(
                    pk=outflow.pk
                ).update(quantity=0)

        outflow.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(outflow.quantity, 30)
        self.assertEqual(self.product.quantity, 70)

    def test_database_rejects_negative_quantity(self):
        outflow = self.create_outflow()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Outflow._base_manager.filter(
                    pk=outflow.pk
                ).update(quantity=-10)

        outflow.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(outflow.quantity, 30)
        self.assertEqual(self.product.quantity, 70)
