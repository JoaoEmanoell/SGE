from decimal import Decimal

from django.test import TestCase
from django.utils import timezone
from django.utils.formats import number_format

from app import metrics
from brands.models import Brand
from categories.models import Category
from suppliers.models import Suppliers
from products.models import Product
from inflows.models import Inflow
from outflows.models import Outflow


class MetricsTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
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

    def create_outflow(self, quantity=10):
        return Outflow.objects.create(
            product=self.product,
            quantity=quantity
        )

    def money(self, value):
        return number_format(
            Decimal(value),
            decimal_pos=2,
            force_grouping=True
        )

    def update_prices(self):
        Product.objects.filter(
            pk=self.product.pk
        ).update(
            cost_price=Decimal('60.00'),
            selling_price=Decimal('200.00')
        )

    def create_legacy_outflow(self, quantity=10):
        outflow = self.create_outflow(quantity)

        Outflow._base_manager.filter(
            pk=outflow.pk
        ).update(
            unit_cost_price=None,
            unit_selling_price=None
        )

        return outflow

    def test_product_metrics(self):
        result = metrics.get_product_metrics()

        self.assertEqual(
            result['total_cost_price'],
            self.money('5000.00')
        )

        self.assertEqual(
            result['total_selling_price'],
            self.money('14900.00')
        )

        self.assertEqual(
            result['total_profit'],
            self.money('9900.00')
        )

        self.assertEqual(
            result['total_quantity'],
            100
        )

    def test_product_metrics_after_outflow(self):
        self.create_outflow(10)

        result = metrics.get_product_metrics()

        self.assertEqual(result['total_quantity'], 90)

        self.assertEqual(
            result['total_cost_price'],
            self.money('4500.00')
        )

        self.assertEqual(
            result['total_selling_price'],
            self.money('13410.00')
        )

        self.assertEqual(
            result['total_profit'],
            self.money('8910.00')
        )

    def test_sales_metrics_without_sales(self):
        result = metrics.get_sales_metrics()

        self.assertEqual(result['total_sales'], 0)
        self.assertEqual(result['total_products_sold'], 0)

        self.assertEqual(
            result['total_sales_value'],
            self.money('0.00')
        )

        self.assertTrue(
            result['financial_history_complete']
        )

    def test_sales_metrics(self):
        self.create_outflow(10)

        result = metrics.get_sales_metrics()

        self.assertEqual(result['total_sales'], 1)
        self.assertEqual(result['total_products_sold'], 10)

        self.assertEqual(
            result['total_sales_value'],
            self.money('1490.00')
        )

        self.assertEqual(
            result['total_sales_cost'],
            self.money('500.00')
        )

        self.assertEqual(
            result['total_sales_profit'],
            self.money('990.00')
        )

    def test_price_changes_preserve_financial_metrics(self):
        self.create_outflow(10)
        self.update_prices()

        result = metrics.get_sales_metrics()

        self.assertEqual(
            result['total_sales_value'],
            self.money('1490.00')
        )

        self.assertEqual(
            result['total_sales_profit'],
            self.money('990.00')
        )

    def test_sales_with_different_historical_prices(self):
        self.create_outflow(10)
        self.update_prices()
        self.create_outflow(10)

        result = metrics.get_sales_metrics()

        self.assertEqual(result['total_sales'], 2)
        self.assertEqual(result['total_products_sold'], 20)

        self.assertEqual(
            result['total_sales_value'],
            self.money('3490.00')
        )

        self.assertEqual(
            result['total_sales_cost'],
            self.money('1100.00')
        )

        self.assertEqual(
            result['total_sales_profit'],
            self.money('2390.00')
        )

    def test_legacy_sales_are_identified(self):
        self.create_legacy_outflow(10)

        result = metrics.get_sales_metrics()

        self.assertEqual(result['total_sales'], 1)
        self.assertEqual(result['total_products_sold'], 10)
        self.assertEqual(result['sales_without_snapshot'], 1)

        self.assertEqual(
            result['products_without_snapshot'],
            10
        )

        self.assertFalse(
            result['financial_history_complete']
        )

        self.assertEqual(
            result['total_sales_value'],
            self.money('0.00')
        )

    def test_mixed_legacy_and_new_sales(self):
        self.create_legacy_outflow(10)
        self.create_outflow(5)

        result = metrics.get_sales_metrics()

        self.assertEqual(result['total_sales'], 2)
        self.assertEqual(result['total_products_sold'], 15)
        self.assertEqual(result['sales_without_snapshot'], 1)

        self.assertEqual(
            result['total_sales_value'],
            self.money('745.00')
        )

        self.assertEqual(
            result['total_sales_profit'],
            self.money('495.00')
        )

        self.assertFalse(
            result['financial_history_complete']
        )

    def test_daily_sales_data(self):
        self.create_outflow(10)

        result = metrics.get_daily_sales_data()

        self.assertEqual(len(result['dates']), 7)
        self.assertEqual(len(result['values']), 7)

        self.assertEqual(
            result['dates'][-1],
            str(timezone.localdate())
        )

        self.assertEqual(
            result['values'],
            [0.0] * 6 + [1490.0]
        )

    def test_daily_sales_quantity_counts_units(self):
        self.create_outflow(10)
        self.create_outflow(5)

        result = metrics.get_daily_sales_quantity_data()

        self.assertEqual(
            result['values'],
            [0] * 6 + [15]
        )

    def test_daily_sales_identifies_incomplete_dates(self):
        self.create_legacy_outflow(10)

        result = metrics.get_daily_sales_data()

        self.assertEqual(
            result['incomplete_dates'],
            [str(timezone.localdate())]
        )

        self.assertEqual(result['values'][-1], 0.0)

    def test_old_sales_are_excluded_from_daily_charts(self):
        outflow = self.create_outflow(10)

        Outflow._base_manager.filter(
            pk=outflow.pk
        ).update(
            created_at=(
                timezone.now() - timezone.timedelta(days=8)
            )
        )

        sales = metrics.get_daily_sales_data()
        quantities = metrics.get_daily_sales_quantity_data()

        self.assertEqual(sales['values'], [0.0] * 7)
        self.assertEqual(quantities['values'], [0] * 7)

    def test_product_count_by_category(self):
        Category.objects.create(
            name='Categoria Vazia'
        )

        result = metrics.get_product_count_by_category_metric()

        self.assertEqual(result['Categoria Teste'], 1)
        self.assertEqual(result['Categoria Vazia'], 0)

    def test_product_count_by_brand(self):
        Brand.objects.create(
            name='Marca Vazia'
        )

        result = metrics.get_graphic_brand_metric()

        self.assertEqual(result['Marca Teste'], 1)
        self.assertEqual(result['Marca Vazia'], 0)

    def test_duplicate_category_names_are_grouped(self):
        category = Category.objects.create(
            name=self.category.name
        )

        Product.objects.create(
            title='Segundo Produto',
            category=category,
            brand=self.brand,
            cost_price=Decimal('20.00'),
            selling_price=Decimal('40.00')
        )

        result = metrics.get_product_count_by_category_metric()

        self.assertEqual(result[self.category.name], 2)

    def test_duplicate_brand_names_are_grouped(self):
        brand = Brand.objects.create(
            name=self.brand.name
        )

        Product.objects.create(
            title='Segundo Produto',
            category=self.category,
            brand=brand,
            cost_price=Decimal('20.00'),
            selling_price=Decimal('40.00')
        )

        result = metrics.get_graphic_brand_metric()

        self.assertEqual(result[self.brand.name], 2)

    def test_product_metrics_query_count(self):
        with self.assertNumQueries(1):
            metrics.get_product_metrics()

    def test_sales_metrics_query_count(self):
        for _ in range(10):
            self.create_outflow(1)

        with self.assertNumQueries(1):
            metrics.get_sales_metrics()

    def test_daily_sales_query_count(self):
        self.create_outflow(10)

        with self.assertNumQueries(1):
            metrics.get_daily_sales_data()

    def test_daily_quantity_query_count(self):
        self.create_outflow(10)

        with self.assertNumQueries(1):
            metrics.get_daily_sales_quantity_data()

    def test_category_metrics_query_count(self):
        for index in range(10):
            Category.objects.create(
                name=f'Categoria {index}'
            )

        with self.assertNumQueries(1):
            metrics.get_product_count_by_category_metric()

    def test_brand_metrics_query_count(self):
        for index in range(10):
            Brand.objects.create(
                name=f'Marca {index}'
            )

        with self.assertNumQueries(1):
            metrics.get_graphic_brand_metric()
