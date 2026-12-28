import uuid
import logging
from datetime import timedelta

import requests

from django.db.models import F, Q
from django.utils import timezone

from outflows.models import OutboxEvent
from services.notify import Notify


logger = logging.getLogger(__name__)


def process_outbox(batch_size=20):
    now = timezone.now()

    available = Q(
        lease_until__isnull=True
    ) | Q(
        lease_until__lte=now
    )

    event_ids = list(
        OutboxEvent.objects.filter(
            available,
            sent_at__isnull=True,
            next_attempt_at__lte=now,
        ).order_by('created_at')
        .values_list('id', flat=True)[:batch_size]
    )

    result = {
        'sent': 0,
        'failed': 0,
        'skipped': 0,
    }

    for event_id in event_ids:
        now = timezone.now()
        lease_token = uuid.uuid4()

        claimed = OutboxEvent.objects.filter(
            Q(lease_until__isnull=True) |
            Q(lease_until__lte=now),
            id=event_id,
            sent_at__isnull=True,
            next_attempt_at__lte=now,
        ).update(
            lease_token=lease_token,
            lease_until=now + timedelta(minutes=5),
            attempts=F('attempts') + 1,
        )

        if not claimed:
            result['skipped'] += 1
            continue

        event = OutboxEvent.objects.get(
            id=event_id,
            lease_token=lease_token,
        )

        owned = OutboxEvent.objects.filter(
            id=event_id,
            lease_token=lease_token,
            sent_at__isnull=True,
        )

        try:
            response = Notify().send_order_event(event.payload)

            if response is None:
                raise RuntimeError('Notify não configurado.')

            response.raise_for_status()
            data = response.json()

            if (
                not isinstance(data, dict)
                or data.get('status') not in ('received', 'duplicate')
                or data.get('id') != str(event.id)
            ):
                raise RuntimeError('Resposta inválida do Notify.')

        except (requests.RequestException, RuntimeError) as error:
            delay = min(
                3600,
                30 * (2 ** min(event.attempts - 1, 7))
            )

            updated = owned.update(
                next_attempt_at=timezone.now() + timedelta(seconds=delay),
                last_error=type(error).__name__,
                lease_token=None,
                lease_until=None,
            )

            logger.warning(
                'Falha no envio do evento %s: %s',
                event.id,
                type(error).__name__,
            )

            result['failed' if updated else 'skipped'] += 1

        else:
            updated = owned.update(
                sent_at=timezone.now(),
                last_error='',
                lease_token=None,
                lease_until=None,
            )

            result['sent' if updated else 'skipped'] += 1

    return result
