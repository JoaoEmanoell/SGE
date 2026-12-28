import logging
import requests

from decouple import config


logger = logging.getLogger(__name__)


class Notify:

    def __init__(self):
        self.__base_url = config('WEBHOOK_URL', default='')
        self.__token = config('WEBHOOK_TOKEN', default='')

    def send_order_event(self, data):
        if not self.__base_url:
            return

        if not self.__token:
            logger.warning('WEBHOOK_TOKEN não configurado.')
            return

        response = requests.post(
            url=f'{self.__base_url.rstrip("/")}/api/v1/webhooks/order',
            json=data,
            headers={
                'X-Webhook-Token': self.__token,
            },
            timeout=(5, 90),
        )

        response.raise_for_status()

        return response
