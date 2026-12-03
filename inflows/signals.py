from django.core.exceptions import ValidationError
from django.db.models import F
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from inflows.models import Inflow
from products.models import Product


@receiver(post_save, sender=Inflow)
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
        pk=instance.product_id
    ).update(
        quantity=F('quantity') + instance.quantity,
        updated_at=timezone.now()
    )

    if not updated:
        raise ValidationError(
            'Não foi possível atualizar o estoque do produto.'
        )
