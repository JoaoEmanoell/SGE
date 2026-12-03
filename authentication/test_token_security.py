from datetime import timedelta
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken


class TokenSecurityTestCase(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser(
            username='seguranca_jwt_teste',
            password='SenhaTeste123!'
        )

    def setUp(self):
        self.refresh = RefreshToken.for_user(self.user)
        self.access = self.refresh.access_token

        self.products_url = reverse(
            'product-create-list-api-view'
        )

        self.refresh_url = reverse(
            'token_refresh'
        )

        self.verify_url = reverse(
            'token_verify'
        )

    def authenticate(self, token):
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Bearer {token}'
        )

    def expire_token(self, token):
        token.set_exp(
            from_time=timezone.now() - timedelta(days=1),
            lifetime=timedelta(seconds=1)
        )

        return str(token)

    def test_expired_access_token_is_rejected(self):
        token = self.expire_token(self.access)

        self.authenticate(token)

        response = self.client.get(self.products_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_expired_refresh_token_is_rejected(self):
        token = self.expire_token(self.refresh)

        response = self.client.post(
            self.refresh_url,
            {'refresh': token},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_expired_token_verification_is_rejected(self):
        token = self.expire_token(self.access)

        response = self.client.post(
            self.verify_url,
            {'token': token},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_refresh_token_cannot_access_api(self):
        self.authenticate(str(self.refresh))

        response = self.client.get(self.products_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_access_token_cannot_refresh(self):
        response = self.client.post(
            self.refresh_url,
            {'refresh': str(self.access)},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_tampered_token_is_rejected(self):
        header, payload, signature = str(
            self.access
        ).split('.')

        replacement = (
            'A' if signature[0] != 'A' else 'B'
        )

        signature = replacement + signature[1:]

        token = f'{header}.{payload}.{signature}'

        self.authenticate(token)

        response = self.client.get(self.products_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_deactivated_user_token_is_rejected(self):
        self.authenticate(str(self.access))

        self.user.is_active = False
        self.user.save(update_fields=['is_active'])

        response = self.client.get(self.products_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_deleted_user_token_is_rejected(self):
        self.authenticate(str(self.access))

        self.user.delete()

        response = self.client.get(self.products_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_refreshed_access_token_can_access_api(self):
        response = self.client.post(
            self.refresh_url,
            {'refresh': str(self.refresh)},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data
        )

        self.assertIn('access', response.data)

        self.authenticate(response.data['access'])

        response = self.client.get(self.products_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_future_token_is_rejected(self):
        future_time = timezone.now() + timedelta(hours=1)

        self.access['nbf'] = int(
            future_time.timestamp()
        )

        self.authenticate(str(self.access))

        response = self.client.get(self.products_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )
