from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from time import sleep

from django.core.exceptions import ValidationError
from django.db import (
    OperationalError,
    close_old_connections,
    connections,
)
from django.test import TransactionTestCase

from brands.models import Brand
from categories.models import Category
from suppliers.models import Suppliers
from products.models import Product
from inflows.models import Inflow
from outflows.models import Outflow


class StockConcurrencyTestCase(TransactionTestCase):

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
            quantity=100
        )

    def execute_movement(self, operation, quantity, barrier):
        close_old_connections()

        try:
            barrier.wait(timeout=10)

            for attempt in range(10):
                try:
                    if operation == 'inflow':
                        Inflow.objects.create(
                            supplier_id=self.supplier.pk,
                            product_id=self.product.pk,
                            quantity=quantity
                        )
                    else:
                        Outflow.objects.create(
                            product_id=self.product.pk,
                            quantity=quantity
                        )

                    return 'success'

                except ValidationError:
                    return 'rejected'

                except OperationalError as error:
                    if 'locked' not in str(error).lower():
                        raise

                    if attempt == 9:
                        raise

                    sleep(0.05 * (attempt + 1))

        finally:
            connections.close_all()

    def run_concurrent_movements(self, movements):
        barrier = Barrier(len(movements))

        with ThreadPoolExecutor(
            max_workers=len(movements)
        ) as executor:
            futures = [
                executor.submit(
                    self.execute_movement,
                    operation,
                    quantity,
                    barrier
                )
                for operation, quantity in movements
            ]

            return [
                future.result(timeout=30)
                for future in futures
            ]

    def assert_stock(self, quantity):
        self.product.refresh_from_db()

        self.assertEqual(
            self.product.quantity,
            quantity
        )

    def assert_stock_consistency(self):
        total_inflows = sum(
            Inflow.objects.filter(
                product=self.product
            ).values_list('quantity', flat=True)
        )

        total_outflows = sum(
            Outflow.objects.filter(
                product=self.product
            ).values_list('quantity', flat=True)
        )

        self.assert_stock(
            total_inflows - total_outflows
        )

        self.assertGreaterEqual(
            self.product.quantity,
            0
        )

    def test_concurrent_inflows_preserve_stock(self):
        results = self.run_concurrent_movements([
            ('inflow', 50),
            ('inflow', 30),
        ])

        self.assertEqual(
            results.count('success'),
            2
        )

        self.assertEqual(Inflow.objects.count(), 3)

        self.assert_stock(180)
        self.assert_stock_consistency()

    def test_concurrent_outflows_preserve_stock(self):
        results = self.run_concurrent_movements([
            ('outflow', 30),
            ('outflow', 40),
        ])

        self.assertEqual(
            results.count('success'),
            2
        )

        self.assertEqual(Outflow.objects.count(), 2)

        self.assert_stock(30)
        self.assert_stock_consistency()

    def test_concurrent_outflows_prevent_overselling(self):
        results = self.run_concurrent_movements([
            ('outflow', 80),
            ('outflow', 80),
        ])

        self.assertEqual(
            results.count('success'),
            1
        )

        self.assertEqual(
            results.count('rejected'),
            1
        )

        self.assertEqual(Outflow.objects.count(), 1)

        self.assert_stock(20)
        self.assert_stock_consistency()

    def test_concurrent_outflows_can_empty_stock(self):
        results = self.run_concurrent_movements([
            ('outflow', 50),
            ('outflow', 50),
        ])

        self.assertEqual(
            results.count('success'),
            2
        )

        self.assertEqual(Outflow.objects.count(), 2)

        self.assert_stock(0)
        self.assert_stock_consistency()

    def test_concurrent_inflow_and_outflow(self):
        results = self.run_concurrent_movements([
            ('inflow', 50),
            ('outflow', 30),
        ])

        self.assertEqual(
            results.count('success'),
            2
        )

        self.assertEqual(Inflow.objects.count(), 2)
        self.assertEqual(Outflow.objects.count(), 1)

        self.assert_stock(120)
        self.assert_stock_consistency()

    def test_multiple_concurrent_outflows(self):
        results = self.run_concurrent_movements([
            ('outflow', 30),
            ('outflow', 30),
            ('outflow', 30),
            ('outflow', 30),
        ])

        self.assertEqual(
            results.count('success'),
            3
        )

        self.assertEqual(
            results.count('rejected'),
            1
        )

        self.assertEqual(Outflow.objects.count(), 3)

        self.assert_stock(10)
        self.assert_stock_consistency()
