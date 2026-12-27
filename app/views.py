import json
from django.shortcuts import render
from django.contrib.auth.decorators import login_required, permission_required
from ai.models import AIResult
from . import metrics


@login_required
@permission_required(
    ('products.view_product', 'outflows.view_outflow'),
    raise_exception=True,
)
def home(request):
    product_metrics = metrics.get_product_metrics()
    sales_metrics = metrics.get_sales_metrics()
    daily_sales_data = metrics.get_daily_sales_data()
    daily_sales_quantity_data = metrics.get_daily_sales_quantity_data()
    graphic_product_category_metric = metrics.get_product_count_by_category_metric()
    graphic_product_brand_metric = metrics.get_graphic_brand_metric()
    ai_record = AIResult.objects.order_by('-pk').first()
    ai_result = ai_record.result if ai_record else None

    context = {
        'product_metrics': product_metrics,
        'sales_metrics': sales_metrics,
        'daily_sales_data': json.dumps(daily_sales_data),
        'daily_sales_quantity_data': json.dumps(daily_sales_quantity_data),
        'product_count_by_category': json.dumps(graphic_product_category_metric),
        'product_count_by_brand': json.dumps(graphic_product_brand_metric),
        'ai_result': ai_result,
    }

    return render(request, 'home.html', context)
