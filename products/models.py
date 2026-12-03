from django.db import models
from django.core.validators import MinValueValidator
from categories.models import Category
from brands.models import Brand


class Product(models.Model):
    title = models.CharField(max_length=500)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='products'
    )
    brand = models.ForeignKey(
        Brand,
        on_delete=models.PROTECT,
        related_name='products'
    )
    description = models.TextField(null=True, blank=True)
    serie_number = models.CharField(
        max_length=200,
        null=True,
        blank=True
    )
    cost_price = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    selling_price = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    quantity = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['title']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cost_price__gte=0),
                name='product_cost_price_non_negative'
            ),
            models.CheckConstraint(
                condition=models.Q(selling_price__gte=0),
                name='product_selling_price_non_negative'
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gte=0),
                name='product_quantity_non_negative'
            ),
        ]

    def __str__(self):
        return self.title
