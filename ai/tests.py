from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase, override_settings

from ai.agent import SGEAgent
from ai.data import build_analysis_data
from ai.models import AIResult
from brands.models import Brand
from categories.models import Category
from products.models import Product


class AIAnalysisTests(TestCase):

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
            {'title', 'quantity', 'sales_30_days'}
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

        self.assertEqual(
            AIResult.objects.get().result,
            'Análise de teste.'
        )
