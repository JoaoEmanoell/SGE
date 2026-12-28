from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase, override_settings

from ai.agent import (
    SGEAgent,
    normalize_analysis,
    build_financial_summary,
)

from django.template.loader import render_to_string
from ai.data import build_analysis_data, estimate_stock_coverage
from ai.models import AIResult
from brands.models import Brand
from categories.models import Category
from products.models import Product


class AIAnalysisTests(TestCase):

    def test_analysis_escapes_html(self):
        result = render_to_string(
            'components/_ai_result.html',
            {
                'ai_result': '<script>alert(1)</script>',
            },
        )

        self.assertNotIn('<script>', result)
        self.assertIn('&lt;script&gt;', result)

    def test_normalize_markdown(self):
        result = normalize_analysis(
            '**Alertas**\n*Produto Teste*'
        )

        self.assertEqual(result, 'Alertas\nProduto Teste')

    def test_reject_empty_analysis(self):
        with self.assertRaises(ValueError):
            normalize_analysis('')

    def test_financial_summary(self):
        data = build_analysis_data()
        result = build_financial_summary(data)

        self.assertIn('Lucro bruto potencial:', result)
        self.assertIn('Lucro bruto conhecido:', result)

    def test_incomplete_financial_history(self):
        data = build_analysis_data()

        data['historical_sales_metrics'][
            'financial_history_complete'
        ] = False

        result = build_financial_summary(data)

        self.assertIn(
            'histórico financeiro incompleto',
            result,
        )

    def test_stock_coverage_estimation(self):
        self.assertEqual(
            estimate_stock_coverage(10, 30),
            10.0,
        )

    def test_stock_coverage_without_sales(self):
        self.assertIsNone(
            estimate_stock_coverage(10, 0)
        )

    def test_stock_coverage_without_stock(self):
        self.assertEqual(
            estimate_stock_coverage(0, 30),
            0.0,
        )

    def setUp(self):
        brand = Brand.objects.create(name='Marca Teste')
        category = Category.objects.create(
            name='Categoria Teste'
        )

        self.product = Product.objects.create(
            title='Produto Teste',
            brand=brand,
            category=category,
            cost_price=Decimal('50.00'),
            selling_price=Decimal('100.00'),
        )

    def test_analysis_contains_inventory_metrics(self):
        data = build_analysis_data()

        self.assertEqual(data['product_count'], 1)
        self.assertIn('inventory_metrics', data)
        self.assertIn('historical_sales_metrics', data)

    def test_analysis_excludes_unnecessary_fields(self):
        data = build_analysis_data()
        product = data['lowest_stock'][0]

        self.assertEqual(
            set(product.keys()),
            {
                'title',
                'quantity',
                'sales_30_days',
                'estimated_coverage_days',
            }
        )

    @override_settings(
        OPENAI_API_KEY='test-key',
        OPENAI_BASE_URL='https://api.groq.com/openai/v1',
        OPENAI_MODEL='openai/gpt-oss-20b',
        SGE_TUNNEL_TOKEN='test-tunnel-token',
    )
    @patch('ai.agent.OpenAI')
    def test_agent_saves_analysis(self, client):
        completion = (
            client.return_value
            .chat.completions.create.return_value
        )

        completion.choices[0].message.content = (
            'Análise de teste.'
        )

        SGEAgent().invoke()

        client.assert_called_once_with(
            api_key='test-key',
            base_url='https://api.groq.com/openai/v1',
            timeout=60,
        )

        result = AIResult.objects.get().result

        self.assertIn('Análise de teste.', result)
        self.assertIn('Resumo financeiro:', result)
        self.assertIn('Lucro bruto potencial:', result)
        self.assertIn('Lucro bruto conhecido:', result)
