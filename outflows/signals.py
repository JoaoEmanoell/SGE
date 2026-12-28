import uuid

from django.core.exceptions import ValidationError
from django.db.models import F
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from outflows.models import Outflow, OutboxEvent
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


@receiver(post_save, sender=Outflow)
def enqueue_outflow_event(sender, instance, created, **kwargs):
    if not created or kwargs.get('raw', False):
        return

    event_id = uuid.uuid4()

    data = {
        'event_id': str(event_id),
        'outflow_id': instance.pk,
        'event_type': 'create_outflow',
        'timestamp': timezone.now().isoformat(),
        'product': instance.product.title,
        'product_cost_price': float(instance.unit_cost_price),
        'product_selling_price': float(instance.unit_selling_price),
        'quantity': instance.quantity,
        'description': instance.description,
    }

    OutboxEvent.objects.using(
        kwargs.get('using')
    ).create(
        id=event_id,
        payload=data,
    )
