import uuid

from django.utils import timezone
from django.db import models, transaction, router
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from products.models import Product
from app.querysets import MovementQuerySet


class Outflow(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='outflows'
    )

    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    unit_cost_price = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        validators=[MinValueValidator(0)]
    )

    unit_selling_price = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        validators=[MinValueValidator(0)]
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
                name='outflow_quantity_positive'
            ),
            models.CheckConstraint(
                condition=models.Q(
                    unit_cost_price__isnull=True
                ) | models.Q(
                    unit_cost_price__gte=0
                ),
                name='outflow_cost_price_non_negative'
            ),
            models.CheckConstraint(
                condition=models.Q(
                    unit_selling_price__isnull=True
                ) | models.Q(
                    unit_selling_price__gte=0
                ),
                name='outflow_selling_price_non_negative'
            ),
            models.CheckConstraint(
                condition=models.Q(
                    unit_cost_price__isnull=True,
                    unit_selling_price__isnull=True
                ) | models.Q(
                    unit_cost_price__isnull=False,
                    unit_selling_price__isnull=False
                ),
                name='outflow_prices_consistent'
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError(
                'Não é permitido alterar uma saída de estoque.'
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
            product = Product.objects.using(
                using
            ).select_for_update().get(
                pk=self.product_id
            )

            self.unit_cost_price = product.cost_price
            self.unit_selling_price = product.selling_price

            super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(
            'Não é permitido excluir uma saída de estoque.'
        )

    def __str__(self):
        return str(self.product)
class OutboxEvent(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    payload = models.JSONField()
    attempts = models.PositiveIntegerField(default=0)
    next_attempt_at = models.DateTimeField(default=timezone.now)

    sent_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True, default='')

    lease_token = models.UUIDField(null=True, blank=True)
    lease_until = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        indexes = [
            models.Index(
                fields=['sent_at', 'next_attempt_at'],
                name='outbox_pending_idx',
            ),
        ]

    def __str__(self):
        return str(self.id)
