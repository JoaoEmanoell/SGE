from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken


class AuthenticationTestCase(APITestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='usuario_teste',
            password='SenhaTeste123!'
        )

        self.token_url = reverse('token_obtain_pair')
        self.refresh_url = reverse('token_refresh')
        self.verify_url = reverse('token_verify')

        self.products_url = reverse(
            'product-create-list-api-view'
        )

    def test_valid_credentials_generate_tokens(self):
        response = self.client.post(
            self.token_url,
            {
                'username': 'usuario_teste',
                'password': 'SenhaTeste123!',
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_invalid_password_is_rejected(self):
        response = self.client.post(
            self.token_url,
            {
                'username': 'usuario_teste',
                'password': 'senha_incorreta',
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_nonexistent_user_is_rejected(self):
        response = self.client.post(
            self.token_url,
            {
                'username': 'usuario_inexistente',
                'password': 'SenhaTeste123!',
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_missing_credentials_are_rejected(self):
        response = self.client.post(
            self.token_url,
            {},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_inactive_user_is_rejected(self):
        self.user.is_active = False
        self.user.save(update_fields=['is_active'])

        response = self.client.post(
            self.token_url,
            {
                'username': 'usuario_teste',
                'password': 'SenhaTeste123!',
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_valid_refresh_token(self):
        refresh = RefreshToken.for_user(self.user)

        response = self.client.post(
            self.refresh_url,
            {'refresh': str(refresh)},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertIn('access', response.data)

    def test_invalid_refresh_token(self):
        response = self.client.post(
            self.refresh_url,
            {'refresh': 'token_invalido'},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_valid_access_token_verification(self):
        refresh = RefreshToken.for_user(self.user)

        response = self.client.post(
            self.verify_url,
            {'token': str(refresh.access_token)},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_invalid_access_token_verification(self):
        response = self.client.post(
            self.verify_url,
            {'token': 'token_invalido'},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_api_access_without_token(self):
        response = self.client.get(
            self.products_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_api_access_with_invalid_token(self):
        self.client.credentials(
            HTTP_AUTHORIZATION='Bearer token_invalido'
        )

        response = self.client.get(
            self.products_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_authenticated_user_without_permission(self):
        refresh = RefreshToken.for_user(self.user)

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f'Bearer {refresh.access_token}'
            )
        )

        response = self.client.get(
            self.products_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_superuser_can_access_api(self):
        admin_user = get_user_model().objects.create_superuser(
            username='admin_teste',
            password='SenhaAdmin123!'
        )

        refresh = RefreshToken.for_user(admin_user)

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f'Bearer {refresh.access_token}'
            )
        )

        response = self.client.get(
            self.products_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )
