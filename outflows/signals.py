import uuid
import logging
import requests

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from outflows.models import Outflow
from products.models import Product
from services.notify import Notify


logger = logging.getLogger(__name__)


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
def send_outflow_event(sender, instance, created, **kwargs):
    print(f'SIGNAL DISPARADO: ID={instance.pk}, created={created}')

    if not created or kwargs.get('raw', False):
        return

    data = {
        'event_id': str(uuid.uuid4()),
        'outflow_id': instance.pk,
        'event_type': 'create_outflow',
        'event_type': 'create_outflow',
        'timestamp': timezone.now().isoformat(),
        'product': instance.product.title,
        'product_cost_price': float(instance.unit_cost_price),
        'product_selling_price': float(instance.unit_selling_price),
        'quantity': instance.quantity,
        'description': instance.description,
    }

    def send_event():
        print('TRANSAÇÃO CONFIRMADA')

        try:
            notify = Notify()

            print('ENVIANDO EVENTO PARA O NOTIFY')

            response = notify.send_order_event(data)

            print(f'RESPOSTA DO NOTIFY: {response}')

        except requests.RequestException:
            logger.exception('Erro ao enviar evento para o Notify.')

    transaction.on_commit(
        send_event,
        using=kwargs.get('using')
    )

