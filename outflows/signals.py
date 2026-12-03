from django.core.exceptions import ValidationError
from django.db.models import F
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from outflows.models import Outflow
from products.models import Product


@receiver(post_save, sender=Outflow)
def update_product_quantity(sender, instance, created, **kwargs):
    if not created or kwargs.get('raw', False):
        return

    if instance.quantity <= 0:
        raise ValidationError(
            'A quantidade deve ser maior que zero.'
        )

    updated = Product.objects.using(
        kwargs.get('using')
    ).filter(
        pk=instance.product_id,
        quantity__gte=instance.quantity
    ).update(
        quantity=F('quantity') - instance.quantity,
        updated_at=timezone.now()
    )

    if not updated:
        raise ValidationError(
            'Quantidade insuficiente em estoque.'
        )
