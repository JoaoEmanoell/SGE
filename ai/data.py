from datetime import timedelta

from django.db.models import Q, Sum
from django.utils import timezone

from app.metrics import get_product_metrics, get_sales_metrics
from products.models import Product


def estimate_stock_coverage(quantity, sales_30_days):
    if sales_30_days <= 0:
        return None

    return round(quantity * 30 / sales_30_days, 1)


def serialize_products(products):
    result = []

    for product in products:
        result.append({
            'title': product['title'],
            'quantity': product['quantity'],
            'sales_30_days': product['sales_30_days'],
            'estimated_coverage_days': estimate_stock_coverage(
                product['quantity'],
                product['sales_30_days'],
            ),
        })

    return result


def build_analysis_data():
    start_date = timezone.now() - timedelta(days=30)

    products = Product.objects.annotate(
        sales_30_days=Sum(
            'outflows__quantity',
            filter=Q(
                outflows__created_at__gte=start_date
            ),
            default=0,
        )
    )

    fields = (
        'title',
        'quantity',
        'sales_30_days',
    )

    return {
        'currency': 'BRL',
        'inventory_metrics': get_product_metrics(),
        'historical_sales_metrics': get_sales_metrics(),
        'product_count': Product.objects.count(),
        'recent_sales_period_days': 30,

        'lowest_stock': serialize_products(
            products.order_by('quantity', 'pk')
            .values(*fields)[:10]
        ),

        'best_selling_products': serialize_products(
            products.filter(sales_30_days__gt=0)
            .order_by('-sales_30_days', 'pk')
            .values(*fields)[:5]
        ),

        'products_without_recent_sales': serialize_products(
            products.filter(
                sales_30_days=0,
                quantity__gt=0,
            )
            .order_by('-quantity', 'pk')
            .values(*fields)[:5]
        ),
    }
