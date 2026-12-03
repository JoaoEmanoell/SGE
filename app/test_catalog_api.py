from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken
from brands.models import Brand
from categories.models import Category
from suppliers.models import Suppliers


class CatalogAPITestCase(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser(
            username='admin_catalogo_teste',
            password='SenhaTeste123!'
        )

        cls.resources = (
            (Brand, 'brand'),
            (Category, 'category'),
            (Suppliers, 'supplier'),
        )

    def setUp(self):
        refresh = RefreshToken.for_user(self.user)

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f'Bearer {refresh.access_token}'
            )
        )

    def get_list_url(self, resource):
        return reverse(
            f'{resource}-create-list-api-view'
        )

    def get_detail_url(self, resource, pk):
        return reverse(
            f'{resource}-detail-api-view',
            kwargs={'pk': pk}
        )

    def create_object(self, model):
        return model.objects.create(
            name='Registro Teste',
            description='Descricao de teste'
        )

    def test_list_objects(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                self.create_object(model)

                response = self.client.get(
                    self.get_list_url(resource)
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK
                )

    def test_create_objects(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                response = self.client.post(
                    self.get_list_url(resource),
                    {
                        'name': 'Novo Registro',
                        'description': 'Nova descricao',
                    },
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_201_CREATED,
                    response.data
                )

                obj = model.objects.get(
                    name='Novo Registro'
                )

                self.assertEqual(
                    obj.description,
                    'Nova descricao'
                )

    def test_create_without_name_is_rejected(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                response = self.client.post(
                    self.get_list_url(resource),
                    {'description': 'Sem nome'},
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST
                )

                self.assertEqual(model.objects.count(), 0)

    def test_create_with_empty_name_is_rejected(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                response = self.client.post(
                    self.get_list_url(resource),
                    {'name': ''},
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST
                )

                self.assertEqual(model.objects.count(), 0)

    def test_create_without_description(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                response = self.client.post(
                    self.get_list_url(resource),
                    {'name': 'Registro Sem Descricao'},
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_201_CREATED,
                    response.data
                )

                self.assertEqual(model.objects.count(), 1)

    def test_create_with_long_name_is_rejected(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                response = self.client.post(
                    self.get_list_url(resource),
                    {'name': 'A' * 501},
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST
                )

                self.assertEqual(model.objects.count(), 0)

    def test_retrieve_objects(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                obj = self.create_object(model)

                response = self.client.get(
                    self.get_detail_url(resource, obj.pk)
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK
                )

                self.assertEqual(
                    response.data['name'],
                    obj.name
                )

                self.assertEqual(
                    response.data['description'],
                    obj.description
                )

    def test_retrieve_nonexistent_objects(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                response = self.client.get(
                    self.get_detail_url(resource, 999999)
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_404_NOT_FOUND
                )

    def test_partial_update_objects(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                obj = self.create_object(model)

                response = self.client.patch(
                    self.get_detail_url(resource, obj.pk),
                    {'name': 'Registro Atualizado'},
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK
                )

                obj.refresh_from_db()

                self.assertEqual(
                    obj.name,
                    'Registro Atualizado'
                )

                self.assertEqual(
                    obj.description,
                    'Descricao de teste'
                )

    def test_full_update_objects(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                obj = self.create_object(model)

                response = self.client.put(
                    self.get_detail_url(resource, obj.pk),
                    {
                        'name': 'Nome Atualizado',
                        'description': 'Descricao Atualizada',
                    },
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK
                )

                obj.refresh_from_db()

                self.assertEqual(
                    obj.name,
                    'Nome Atualizado'
                )

                self.assertEqual(
                    obj.description,
                    'Descricao Atualizada'
                )

    def test_invalid_update_preserves_objects(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                obj = self.create_object(model)

                response = self.client.patch(
                    self.get_detail_url(resource, obj.pk),
                    {'name': ''},
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST
                )

                obj.refresh_from_db()

                self.assertEqual(
                    obj.name,
                    'Registro Teste'
                )

                self.assertEqual(
                    obj.description,
                    'Descricao de teste'
                )

    def test_update_nonexistent_objects(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                response = self.client.patch(
                    self.get_detail_url(resource, 999999),
                    {'name': 'Novo Nome'},
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_404_NOT_FOUND
                )
