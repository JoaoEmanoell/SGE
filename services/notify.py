from decouple import config
import requests


class Notify:

    def __init__(self):
        self.__base_url = config('WEBHOOK_URL', default='')

    def send_order_event(self, data):
        if not self.__base_url:
            return

        response = requests.post(
            url=f'{self.__base_url}/api/v1/webhooks/order',
            json=data,
            timeout=10,
        )

        response.raise_for_status()

        print(f'URL FINAL: {response.url}')
        print(f'RETORNO: {response.text}')
        
        return response