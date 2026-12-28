from unittest.mock import patch

from django.test import TestCase, Client, override_settings
from django.urls import reverse


@override_settings(OUTBOX_PROCESS_TOKEN='test-token')
class OutboxEndpointTests(TestCase):

    def setUp(self):
        self.url = reverse('process_outbox')
        self.client = Client(enforce_csrf_checks=True)

    @patch('outflows.outbox_views.process_outbox')
    def test_missing_token(self, process):
        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 401)
        process.assert_not_called()

    @patch('outflows.outbox_views.process_outbox')
    def test_invalid_token(self, process):
        response = self.client.post(
            self.url,
            HTTP_X_OUTBOX_TOKEN='wrong-token',
        )

        self.assertEqual(response.status_code, 401)
        process.assert_not_called()

    @patch('outflows.outbox_views.process_outbox')
    def test_valid_token(self, process):
        process.return_value = {
            'sent': 1,
            'failed': 0,
            'skipped': 0,
        }

        response = self.client.post(
            self.url,
            HTTP_X_OUTBOX_TOKEN='test-token',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['sent'], 1)
        process.assert_called_once_with(batch_size=1)

    @patch('outflows.outbox_views.process_outbox')
    def test_get_method_not_allowed(self, process):
        response = self.client.get(
            self.url,
            HTTP_X_OUTBOX_TOKEN='test-token',
        )

        self.assertEqual(response.status_code, 405)
        process.assert_not_called()

    @override_settings(OUTBOX_PROCESS_TOKEN='')
    @patch('outflows.outbox_views.process_outbox')
    def test_token_not_configured(self, process):
        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 401)
        process.assert_not_called()
