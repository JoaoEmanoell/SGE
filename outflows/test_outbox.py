import uuid
from datetime import timedelta
from unittest.mock import patch, Mock

import requests

from django.test import TestCase
from django.utils import timezone

from outflows.models import OutboxEvent
from services.outbox import process_outbox


class OutboxTests(TestCase):

    def setUp(self):
        event_id = uuid.uuid4()

        self.event = OutboxEvent.objects.create(
            id=event_id,
            payload={
                'event_id': str(event_id),
                'event_type': 'create_outflow',
                'product': 'Produto teste',
                'quantity': 1,
            }
        )

    @patch('services.outbox.Notify.send_order_event')
    def test_successful_delivery(self, send):
        send.return_value = Mock()
        send.return_value.json.return_value = {
            'id': str(self.event.id),
            'status': 'received',
        }

        result = process_outbox()
        self.event.refresh_from_db()

        self.assertEqual(result['sent'], 1)
        self.assertIsNotNone(self.event.sent_at)
        self.assertEqual(self.event.attempts, 1)

    @patch('services.outbox.Notify.send_order_event')
    def test_failed_delivery(self, send):
        send.side_effect = requests.Timeout()

        result = process_outbox()
        self.event.refresh_from_db()

        self.assertEqual(result['failed'], 1)
        self.assertIsNone(self.event.sent_at)
        self.assertEqual(self.event.attempts, 1)
        self.assertGreater(
            self.event.next_attempt_at,
            timezone.now()
        )

    @patch('services.outbox.Notify.send_order_event')
    def test_retry_delivery(self, send):
        send.side_effect = requests.Timeout()
        process_outbox()

        OutboxEvent.objects.filter(id=self.event.id).update(
            next_attempt_at=timezone.now()
        )

        send.side_effect = None
        send.return_value = Mock()
        send.return_value.json.return_value = {
            'id': str(self.event.id),
            'status': 'duplicate',
        }

        result = process_outbox()
        self.event.refresh_from_db()

        self.assertEqual(result['sent'], 1)
        self.assertEqual(self.event.attempts, 2)
        self.assertIsNotNone(self.event.sent_at)

    @patch('services.outbox.Notify.send_order_event')
    def test_skip_locked_event(self, send):
        self.event.lease_token = uuid.uuid4()
        self.event.lease_until = (
            timezone.now() + timedelta(minutes=2)
        )
        self.event.save()

        process_outbox()

        send.assert_not_called()

    @patch('services.outbox.Notify.send_order_event')
    def test_skip_delivered_event(self, send):
        self.event.sent_at = timezone.now()
        self.event.save()

        process_outbox()

        send.assert_not_called()

    @patch('services.outbox.Notify.send_order_event')
    def test_notify_not_configured(self, send):
        send.return_value = None

        result = process_outbox()
        self.event.refresh_from_db()

        self.assertEqual(result['failed'], 1)
        self.assertIsNone(self.event.sent_at)
