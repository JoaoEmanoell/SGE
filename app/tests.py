from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken
from brands.models import Brand
from categories.models import Category
from products.models import Product


class ProductPermissionTestCase(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username='funcionario_teste',
            password='SenhaTeste123!'
        )

        cls.brand = Brand.objects.create(
            name='Marca Teste'
        )

        cls.category = Category.objects.create(
            name='Categoria Teste'
        )

        cls.product = Product.objects.create(
            title='Produto Teste',
            brand=cls.brand,
            category=cls.category,
            cost_price=Decimal('50.00'),
            selling_price=Decimal('149.00')
        )

    def setUp(self):
        refresh = RefreshToken.for_user(self.user)

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f'Bearer {refresh.access_token}'
            )
        )

        self.list_url = reverse(
            'product-create-list-api-view'
        )

        self.detail_url = reverse(
            'product-detail-api-view',
            kwargs={'pk': self.product.pk}
        )

        self.product_data = {
            'title': 'Novo Produto',
            'brand': self.brand.pk,
            'category': self.category.pk,
            'cost_price': '80.00',
            'selling_price': '150.00',
        }

    def grant_permission(self, codename):
        permission = Permission.objects.get(
            content_type__app_label='products',
            content_type__model='product',
            codename=codename
        )

        self.user.user_permissions.add(permission)

    def test_list_without_permission(self):
        response = self.client.get(self.list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_list_with_view_permission(self):
        self.grant_permission('view_product')

        response = self.client.get(self.list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_detail_without_permission(self):
        response = self.client.get(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_detail_with_view_permission(self):
        self.grant_permission('view_product')

        response = self.client.get(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data['title'],
            self.product.title
        )

    def test_create_without_add_permission(self):
        self.grant_permission('view_product')

        response = self.client.post(
            self.list_url,
            self.product_data,
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

        self.assertEqual(Product.objects.count(), 1)

    def test_create_with_add_permission(self):
        self.grant_permission('add_product')

        response = self.client.post(
            self.list_url,
            self.product_data,
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        self.assertEqual(Product.objects.count(), 2)

        product = Product.objects.get(
            title='Novo Produto'
        )

        self.assertEqual(product.quantity, 0)

    def test_patch_without_change_permission(self):
        self.grant_permission('view_product')

        response = self.client.patch(
            self.detail_url,
            {'title': 'Alteracao indevida'},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.title,
            'Produto Teste'
        )

    def test_patch_with_change_permission(self):
        self.grant_permission('change_product')

        response = self.client.patch(
            self.detail_url,
            {'title': 'Produto Atualizado'},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.title,
            'Produto Atualizado'
        )

    def test_put_without_change_permission(self):
        self.grant_permission('view_product')

        response = self.client.put(
            self.detail_url,
            self.product_data,
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.title,
            'Produto Teste'
        )

    def test_put_with_change_permission(self):
        self.grant_permission('change_product')

        response = self.client.put(
            self.detail_url,
            self.product_data,
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.title,
            'Novo Produto'
        )

    def test_delete_without_delete_permission(self):
        self.grant_permission('view_product')

        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

        self.assertTrue(
            Product.objects.filter(
                pk=self.product.pk
            ).exists()
        )

    def test_delete_with_delete_permission(self):
        self.grant_permission('delete_product')

        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT
        )

        self.assertFalse(
            Product.objects.filter(
                pk=self.product.pk
            ).exists()
        )
