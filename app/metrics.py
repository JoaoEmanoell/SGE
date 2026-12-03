from decimal import Decimal

from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from django.utils.formats import number_format

from brands.models import Brand
from categories.models import Category
from products.models import Product
from outflows.models import Outflow


def format_money(value):
    return number_format(
        value,
        decimal_pos=2,
        force_grouping=True
    )


def get_product_metrics():
    products = Product.objects.values_list(
        'cost_price',
        'selling_price',
        'quantity'
    )

    total_cost_price = Decimal('0.00')
    total_selling_price = Decimal('0.00')
    total_quantity = 0

    for cost_price, selling_price, quantity in products.iterator():
        total_cost_price += cost_price * quantity
        total_selling_price += selling_price * quantity
        total_quantity += quantity

    total_profit = total_selling_price - total_cost_price

    return dict(
        total_cost_price=format_money(total_cost_price),
        total_selling_price=format_money(total_selling_price),
        total_quantity=total_quantity,
        total_profit=format_money(total_profit),
    )


def get_sales_metrics():
    outflows = Outflow.objects.values_list(
        'quantity',
        'unit_cost_price',
        'unit_selling_price'
    )

    total_sales = 0
    total_products_sold = 0
    total_sales_value = Decimal('0.00')
    total_sales_cost = Decimal('0.00')
    sales_without_snapshot = 0
    products_without_snapshot = 0

    for quantity, cost_price, selling_price in outflows.iterator():
        total_sales += 1
        total_products_sold += quantity

        if cost_price is None or selling_price is None:
            sales_without_snapshot += 1
            products_without_snapshot += quantity
            continue

        total_sales_value += selling_price * quantity
        total_sales_cost += cost_price * quantity

    total_sales_profit = total_sales_value - total_sales_cost

    return dict(
        total_sales=total_sales,
        total_products_sold=total_products_sold,
        total_sales_value=format_money(total_sales_value),
        total_sales_cost=format_money(total_sales_cost),
        total_sales_profit=format_money(total_sales_profit),
        sales_without_snapshot=sales_without_snapshot,
        products_without_snapshot=products_without_snapshot,
        financial_history_complete=sales_without_snapshot == 0,
    )


def get_last_seven_days():
    today = timezone.localdate()

    return [
        today - timezone.timedelta(days=i)
        for i in range(6, -1, -1)
    ]


def get_daily_sales_data():
    dates = get_last_seven_days()

    outflows = Outflow.objects.filter(
        created_at__date__range=(dates[0], dates[-1])
    ).annotate(
        sale_date=TruncDate('created_at')
    ).values_list(
        'sale_date',
        'quantity',
        'unit_selling_price',
        'unit_cost_price'
    )

    totals = {
        date: Decimal('0.00')
        for date in dates
    }

    incomplete_dates = set()

    for date, quantity, selling_price, cost_price in outflows.iterator():
        if selling_price is None or cost_price is None:
            incomplete_dates.add(date)
            continue

        totals[date] += selling_price * quantity

    return dict(
        dates=[str(date) for date in dates],
        values=[float(totals[date]) for date in dates],
        incomplete_dates=[
            str(date)
            for date in dates
            if date in incomplete_dates
        ],
    )


def get_daily_sales_quantity_data():
    dates = get_last_seven_days()

    sales = Outflow.objects.filter(
        created_at__date__range=(dates[0], dates[-1])
    ).order_by().annotate(
        sale_date=TruncDate('created_at')
    ).values(
        'sale_date'
    ).annotate(
        total_quantity=Sum('quantity')
    )

    totals = {
        sale['sale_date']: sale['total_quantity']
        for sale in sales
    }

    return dict(
        dates=[str(date) for date in dates],
        values=[
            totals.get(date, 0)
            for date in dates
        ],
    )


def get_product_count_by_category_metric():
    categories = Category.objects.order_by().values(
        'name'
    ).annotate(
        total_products=Count('products')
    ).order_by('name')

    return {
        category['name']: category['total_products']
        for category in categories
    }


def get_graphic_brand_metric():
    brands = Brand.objects.order_by().values(
        'name'
    ).annotate(
        total_products=Count('products')
    ).order_by('name')

    return {
        brand['name']: brand['total_products']
        for brand in brands
    }
