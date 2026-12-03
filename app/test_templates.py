import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.formats import number_format

from brands.models import Brand
from categories.models import Category
from suppliers.models import Suppliers
from products.models import Product
from inflows.models import Inflow
from outflows.models import Outflow


class TemplateTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser(
            username='admin_template_teste',
            password='SenhaTeste123!'
        )

        cls.user = get_user_model().objects.create_user(
            username='usuario_template_teste',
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
        self.client.force_login(self.admin)

        self.home_url = reverse('home')
        self.list_url = reverse('outflow_list')

        self.language = translation.override('pt-br')
        self.language.__enter__()

        self.addCleanup(
            self.language.__exit__,
            None,
            None,
            None
        )

    def create_outflow(self, quantity=10):
        return Outflow.objects.create(
            product=self.product,
            quantity=quantity,
            description='Movimentação de teste'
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

    def detail_url(self, outflow):
        return reverse(
            'outflow_detail',
            kwargs={'pk': outflow.pk}
        )

    def money(self, value):
        return number_format(
            Decimal(value),
            decimal_pos=2,
            force_grouping=True
        )

    def grant_view_permission(self, model):
        permission = Permission.objects.get(
            content_type__app_label=model._meta.app_label,
            content_type__model=model._meta.model_name,
            codename=f'view_{model._meta.model_name}'
        )

        self.user.user_permissions.add(permission)

    def test_dashboard_renders_stock_metrics(self):
        response = self.client.get(self.home_url)

        self.assertContains(
            response,
            'Unidades em Estoque'
        )

        self.assertContains(
            response,
            'Custo Atual do Estoque'
        )

        self.assertContains(
            response,
            'Valor Potencial de Venda'
        )

        self.assertContains(
            response,
            'Lucro Bruto Potencial'
        )

        self.assertTemplateUsed(
            response,
            'components/_product_metrics.html'
        )

    def test_dashboard_renders_sales_metrics(self):
        self.create_outflow()

        response = self.client.get(self.home_url)

        self.assertContains(response, 'Total de Saídas')
        self.assertContains(response, 'Unidades Vendidas')
        self.assertContains(response, 'Faturamento Conhecido')
        self.assertContains(response, 'Lucro Bruto Conhecido')

        self.assertTemplateUsed(
            response,
            'components/_sales_metrics.html'
        )

    def test_dashboard_renders_all_charts(self):
        response = self.client.get(self.home_url)

        chart_ids = (
            'salesChart',
            'dailySalesChart',
            'productByCategoryChart',
            'productByBrandChart',
        )

        for chart_id in chart_ids:
            with self.subTest(chart=chart_id):
                self.assertContains(
                    response,
                    f'id="{chart_id}"'
                )

    def test_dashboard_warns_about_legacy_sales(self):
        self.create_legacy_outflow()

        response = self.client.get(self.home_url)

        self.assertContains(
            response,
            'Histórico financeiro incompleto'
        )

        self.assertEqual(
            response.context['sales_metrics'][
                'sales_without_snapshot'
            ],
            1
        )

        self.assertEqual(
            response.context['sales_metrics'][
                'products_without_snapshot'
            ],
            10
        )

    def test_dashboard_without_legacy_warning(self):
        self.create_outflow()

        response = self.client.get(self.home_url)

        self.assertNotContains(
            response,
            'class="alert alert-warning mt-4"'
        )

        self.assertTrue(
            response.context['sales_metrics'][
                'financial_history_complete'
            ]
        )

    def test_dashboard_chart_identifies_incomplete_dates(self):
        self.create_legacy_outflow()

        response = self.client.get(self.home_url)

        chart_data = json.loads(
            response.context['daily_sales_data']
        )

        self.assertEqual(
            chart_data['incomplete_dates'],
            [str(timezone.localdate())]
        )

    def test_dashboard_displays_known_sales_values(self):
        self.create_outflow(10)

        response = self.client.get(self.home_url)

        self.assertContains(
            response,
            f'R$ {self.money("1490.00")}'
        )

        self.assertContains(
            response,
            f'R$ {self.money("990.00")}'
        )

    def test_outflow_list_displays_historical_prices(self):
        self.create_outflow()

        response = self.client.get(self.list_url)

        self.assertContains(
            response,
            'Custo Unitário Histórico'
        )

        self.assertContains(
            response,
            'Venda Unitária Histórica'
        )

        self.assertContains(response, 'R$ 50,00')
        self.assertContains(response, 'R$ 149,00')

        self.assertNotContains(
            response,
            'Não registrado'
        )

    def test_outflow_list_identifies_legacy_prices(self):
        self.create_legacy_outflow()

        response = self.client.get(self.list_url)

        self.assertContains(
            response,
            'Não registrado',
            count=2
        )

        self.assertContains(
            response,
            'Histórico financeiro incompleto'
        )

    def test_outflow_detail_displays_historical_prices(self):
        outflow = self.create_outflow()

        Product.objects.filter(
            pk=self.product.pk
        ).update(
            cost_price=Decimal('60.00'),
            selling_price=Decimal('200.00')
        )

        response = self.client.get(
            self.detail_url(outflow)
        )

        self.assertContains(response, 'Histórico de Preços')
        self.assertContains(response, 'R$ 50,00')
        self.assertContains(response, 'R$ 149,00')

        self.assertNotContains(response, 'R$ 60,00')
        self.assertNotContains(response, 'R$ 200,00')

    def test_outflow_detail_identifies_legacy_prices(self):
        outflow = self.create_legacy_outflow()

        response = self.client.get(
            self.detail_url(outflow)
        )

        self.assertContains(
            response,
            'Esta movimentação não possui preços históricos'
        )

        self.assertNotContains(
            response,
            'R$ 149,00'
        )

    def test_zero_prices_are_not_treated_as_missing(self):
        Product.objects.filter(
            pk=self.product.pk
        ).update(
            cost_price=Decimal('0.00'),
            selling_price=Decimal('0.00')
        )

        outflow = self.create_outflow()

        response = self.client.get(
            self.detail_url(outflow)
        )

        self.assertContains(
            response,
            'R$ 0,00',
            count=2
        )

        self.assertNotContains(
            response,
            'Esta movimentação não possui preços históricos'
        )

        response = self.client.get(self.list_url)

        self.assertNotContains(
            response,
            'Não registrado'
        )

    def test_outflow_list_without_results(self):
        response = self.client.get(
            self.list_url,
            {'product': 'Produto Inexistente'}
        )

        self.assertContains(
            response,
            'Nenhuma saída encontrada.'
        )

    def test_authorized_user_can_view_dashboard_metrics(self):
        self.grant_view_permission(Product)
        self.grant_view_permission(Outflow)

        self.client.force_login(self.user)

        response = self.client.get(self.home_url)

        self.assertContains(
            response,
            'Unidades em Estoque'
        )

        self.assertContains(
            response,
            'Faturamento Conhecido'
        )

        self.assertContains(
            response,
            'id="productByCategoryChart"'
        )

        self.assertContains(
            response,
            'id="productByBrandChart"'
        )

    def test_view_only_user_cannot_see_create_button(self):
        self.grant_view_permission(Outflow)

        self.client.force_login(self.user)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)

        self.assertNotContains(
            response,
            f'href="{reverse("outflow_create")}"'
        )

        response = self.client.get(
            reverse('outflow_create')
        )

        self.assertEqual(response.status_code, 403)
