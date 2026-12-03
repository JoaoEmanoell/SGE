from django.db import models, transaction, router
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from suppliers.models import Suppliers
from products.models import Product
from app.querysets import MovementQuerySet


class Inflow(models.Model):
    supplier = models.ForeignKey(
        Suppliers,
        on_delete=models.PROTECT,
        related_name='inflows'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='inflows'
    )
    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )
    description = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = MovementQuerySet.as_manager()

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1),
                name='inflow_quantity_positive'
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError(
                'Não é permitido alterar uma entrada de estoque.'
            )

        if self.quantity is None or self.quantity <= 0:
            raise ValidationError(
                'A quantidade deve ser maior que zero.'
            )

        using = kwargs.get('using') or router.db_for_write(
            type(self),
            instance=self
        )

        kwargs['using'] = using
        kwargs['force_insert'] = True

        with transaction.atomic(using=using):
            super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(
            'Não é permitido excluir uma entrada de estoque.'
        )

    def __str__(self):
        return str(self.product)
