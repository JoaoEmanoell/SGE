import json
import re

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from openai import OpenAI

from ai import prompts, models
from ai.data import build_analysis_data


def normalize_analysis(result):
    if not result or not result.strip():
        raise ValueError('A IA retornou uma análise vazia.')

    result = re.sub(
        r'\*\*([^*\n]+)\*\*',
        r'\1',
        result,
    )

    result = re.sub(
        r'\*([^*\n]+)\*',
        r'\1',
        result,
    )

    result = re.sub(
        r'^#{1,6}\s+',
        '',
        result,
        flags=re.MULTILINE,
    )

    return result.strip()


def build_financial_summary(data):
    inventory = data['inventory_metrics']
    sales = data['historical_sales_metrics']

    lines = [
        'Resumo financeiro:',
        '',
        'Estoque atual:',
        f"Unidades: {inventory['total_quantity']}",
        f"Custo: R$ {inventory['total_cost_price']}",
        f"Valor potencial de venda: R$ {inventory['total_selling_price']}",
        f"Lucro bruto potencial: R$ {inventory['total_profit']}",
        '',
        'Histórico de vendas:',
        f"Saídas registradas: {sales['total_sales']}",
        f"Unidades vendidas: {sales['total_products_sold']}",
        f"Faturamento conhecido: R$ {sales['total_sales_value']}",
        f"Custo conhecido: R$ {sales['total_sales_cost']}",
        f"Lucro bruto conhecido: R$ {sales['total_sales_profit']}",
    ]

    if not sales['financial_history_complete']:
        lines.extend([
            f"Unidades sem registro de preços: "
            f"{sales['products_without_snapshot']}",
            '',
            'Atenção: histórico financeiro incompleto.',
            f"Saídas sem registro de preços: "
            f"{sales['sales_without_snapshot']}",
        ])

    return '\n'.join(lines)


class SGEAgent:

    def __init__(self):
        self.__client = OpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL or None,
            timeout=60,
        )

    def invoke(self):
        data = build_analysis_data()

        analysis_data = json.dumps(
            data,
            cls=DjangoJSONEncoder,
            ensure_ascii=False,
        )

        response = self.__client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {
                    'role': 'system',
                    'content': prompts.SYSTEM_PROMPT,
                },
                {
                    'role': 'user',
                    'content': prompts.USER_PROMPT.replace(
                        '{{data}}',
                        analysis_data,
                    ),
                },
            ],
        )

        analysis = normalize_analysis(
            response.choices[0].message.content
        )

        summary = build_financial_summary(data)

        result = f'{analysis}\n\n{summary}'

        models.AIResult.objects.create(result=result)
