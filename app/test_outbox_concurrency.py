import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import Mock, patch

from django.db import close_old_connections, connections
from django.test import TransactionTestCase

from outflows.models import OutboxEvent
from services.outbox import process_outbox


class OutboxConcurrencyTestCase(TransactionTestCase):

    def setUp(self):
        event_id = uuid.uuid4()

        self.event = OutboxEvent.objects.create(
            id=event_id,
            payload={
                'event_id': str(event_id),
                'event_type': 'create_outflow',
                'quantity': 1,
            }
        )

    def run_processor(self):
        close_old_connections()

        try:
            return process_outbox()
        finally:
            connections.close_all()

    def test_concurrent_processors(self):
        sending = Event()
        release = Event()

        def fake_send(payload):
            sending.set()

            if not release.wait(timeout=15):
                raise RuntimeError('Tempo de teste excedido.')

            response = Mock()
            response.json.return_value = {
                'id': payload['event_id'],
                'status': 'received',
            }

            return response

        with patch(
            'services.outbox.Notify.send_order_event',
            side_effect=fake_send,
        ) as send:

            with ThreadPoolExecutor(max_workers=2) as executor:
                first = executor.submit(self.run_processor)

                try:
                    self.assertTrue(sending.wait(timeout=10))

                    second = executor.submit(self.run_processor)

                    result = second.result(timeout=10)

                    self.assertEqual(result['sent'], 0)
                    self.assertEqual(result['failed'], 0)

                finally:
                    release.set()

                self.assertEqual(
                    first.result(timeout=10)['sent'],
                    1
                )

            self.assertEqual(send.call_count, 1)

        self.event.refresh_from_db()

        self.assertEqual(self.event.attempts, 1)
        self.assertIsNotNone(self.event.sent_at)
