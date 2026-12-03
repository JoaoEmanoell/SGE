from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken
from brands.models import Brand
from categories.models import Category
from suppliers.models import Suppliers
from products.models import Product
from inflows.models import Inflow
from outflows.models import Outflow


class ModulePermissionTestCase(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username='operador_teste',
            password='SenhaTeste123!'
        )

        cls.brand = Brand.objects.create(
            name='Marca Teste'
        )

        cls.category = Category.objects.create(
            name='Categoria Teste'
        )

        cls.supplier = Suppliers.objects.create(
            name='Fornecedor Teste'
        )

        cls.product = Product.objects.create(
            title='Produto Teste',
            brand=cls.brand,
            category=cls.category,
            cost_price=Decimal('50.00'),
            selling_price=Decimal('149.00')
        )

        cls.inflow = Inflow.objects.create(
            supplier=cls.supplier,
            product=cls.product,
            quantity=100
        )

        cls.outflow = Outflow.objects.create(
            product=cls.product,
            quantity=30
        )

        cls.resources = (
            (Brand, 'brand'),
            (Category, 'category'),
            (Suppliers, 'supplier'),
            (Inflow, 'inflow'),
            (Outflow, 'outflow'),
        )

        cls.catalog_resources = (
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

    def get_permission(self, model, action):
        content_type = ContentType.objects.get_for_model(
            model
        )

        return Permission.objects.get(
            content_type=content_type,
            codename=f'{action}_{model._meta.model_name}'
        )

    def grant_permission(self, model, action):
        permission = self.get_permission(model, action)

        self.user.user_permissions.add(permission)

    def get_list_url(self, resource):
        return reverse(
            f'{resource}-create-list-api-view'
        )

    def get_detail_url(self, resource, pk):
        return reverse(
            f'{resource}-detail-api-view',
            kwargs={'pk': pk}
        )

    def get_payload(self, model):
        if model == Inflow:
            return {
                'supplier': self.supplier.pk,
                'product': self.product.pk,
                'quantity': 10,
            }

        if model == Outflow:
            return {
                'product': self.product.pk,
                'quantity': 10,
            }

        return {
            'name': 'Novo Registro',
            'description': 'Descricao de teste',
        }

    def test_list_without_permission(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                response = self.client.get(
                    self.get_list_url(resource)
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN
                )

    def test_list_with_permission(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                self.grant_permission(model, 'view')

                response = self.client.get(
                    self.get_list_url(resource)
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK
                )

    def test_detail_without_permission(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                obj = model.objects.first()

                response = self.client.get(
                    self.get_detail_url(resource, obj.pk)
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN
                )

    def test_detail_with_permission(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                self.grant_permission(model, 'view')

                obj = model.objects.first()

                response = self.client.get(
                    self.get_detail_url(resource, obj.pk)
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK
                )

    def test_create_without_permission(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                initial_count = model.objects.count()

                response = self.client.post(
                    self.get_list_url(resource),
                    self.get_payload(model),
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN
                )

                self.assertEqual(
                    model.objects.count(),
                    initial_count
                )

        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 70)

    def test_create_with_permission(self):
        for model, resource in self.resources:
            with self.subTest(resource=resource):
                self.grant_permission(model, 'add')

                initial_count = model.objects.count()

                response = self.client.post(
                    self.get_list_url(resource),
                    self.get_payload(model),
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_201_CREATED,
                    response.data
                )

                self.assertEqual(
                    model.objects.count(),
                    initial_count + 1
                )

                if model == Inflow:
                    self.product.refresh_from_db()
                    self.assertEqual(
                        self.product.quantity, 80
                    )

                if model == Outflow:
                    self.product.refresh_from_db()
                    self.assertEqual(
                        self.product.quantity, 70
                    )

    def test_patch_without_permission(self):
        for model, resource in self.catalog_resources:
            with self.subTest(resource=resource):
                obj = model.objects.first()
                original_name = obj.name

                response = self.client.patch(
                    self.get_detail_url(resource, obj.pk),
                    {'name': 'Nome Alterado'},
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN
                )

                obj.refresh_from_db()
                self.assertEqual(obj.name, original_name)

    def test_patch_with_permission(self):
        for model, resource in self.catalog_resources:
            with self.subTest(resource=resource):
                self.grant_permission(model, 'change')

                obj = model.objects.first()

                response = self.client.patch(
                    self.get_detail_url(resource, obj.pk),
                    {'name': 'Nome Alterado'},
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK
                )

                obj.refresh_from_db()
                self.assertEqual(obj.name, 'Nome Alterado')

    def test_put_without_permission(self):
        for model, resource in self.catalog_resources:
            with self.subTest(resource=resource):
                obj = model.objects.first()
                original_name = obj.name

                response = self.client.put(
                    self.get_detail_url(resource, obj.pk),
                    self.get_payload(model),
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN
                )

                obj.refresh_from_db()
                self.assertEqual(obj.name, original_name)

    def test_put_with_permission(self):
        for model, resource in self.catalog_resources:
            with self.subTest(resource=resource):
                self.grant_permission(model, 'change')

                obj = model.objects.first()

                response = self.client.put(
                    self.get_detail_url(resource, obj.pk),
                    self.get_payload(model),
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK
                )

                obj.refresh_from_db()
                self.assertEqual(obj.name, 'Novo Registro')

    def test_delete_without_permission(self):
        for model, resource in self.catalog_resources:
            with self.subTest(resource=resource):
                obj = model.objects.create(
                    name='Registro Sem Vinculo'
                )

                response = self.client.delete(
                    self.get_detail_url(resource, obj.pk)
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN
                )

                self.assertTrue(
                    model.objects.filter(pk=obj.pk).exists()
                )

    def test_delete_with_permission(self):
        for model, resource in self.catalog_resources:
            with self.subTest(resource=resource):
                self.grant_permission(model, 'delete')

                obj = model.objects.create(
                    name='Registro Sem Vinculo'
                )

                response = self.client.delete(
                    self.get_detail_url(resource, obj.pk)
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_204_NO_CONTENT
                )

                self.assertFalse(
                    model.objects.filter(pk=obj.pk).exists()
                )

    def test_group_view_permissions(self):
        group = Group.objects.create(
            name='Consultores'
        )

        for model, resource in self.resources:
            group.permissions.add(
                self.get_permission(model, 'view')
            )

        self.user.groups.add(group)

        for model, resource in self.resources:
            with self.subTest(resource=resource):
                response = self.client.get(
                    self.get_list_url(resource)
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK
                )

    def test_group_view_does_not_allow_creation(self):
        group = Group.objects.create(
            name='Somente Consulta'
        )

        for model, resource in self.resources:
            group.permissions.add(
                self.get_permission(model, 'view')
            )

        self.user.groups.add(group)

        for model, resource in self.resources:
            with self.subTest(resource=resource):
                response = self.client.post(
                    self.get_list_url(resource),
                    self.get_payload(model),
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN
                )

        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 70)

    def test_removed_group_revokes_access(self):
        group = Group.objects.create(
            name='Grupo Temporario'
        )

        group.permissions.add(
            self.get_permission(Brand, 'view')
        )

        self.user.groups.add(group)

        url = self.get_list_url('brand')

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.user.groups.remove(group)

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_permission_does_not_leak_between_modules(self):
        self.grant_permission(Brand, 'view')

        for model, resource in self.resources:
            with self.subTest(resource=resource):
                response = self.client.get(
                    self.get_list_url(resource)
                )

                expected_status = (
                    status.HTTP_200_OK
                    if model == Brand
                    else status.HTTP_403_FORBIDDEN
                )

                self.assertEqual(
                    response.status_code,
                    expected_status
                )

    def test_movements_remain_immutable_with_permissions(self):
        resources = (
            (Inflow, 'inflow', self.inflow),
            (Outflow, 'outflow', self.outflow),
        )

        for model, resource, obj in resources:
            with self.subTest(resource=resource):
                self.grant_permission(model, 'change')
                self.grant_permission(model, 'delete')

                url = self.get_detail_url(resource, obj.pk)

                response = self.client.patch(
                    url,
                    {'quantity': 999},
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_405_METHOD_NOT_ALLOWED
                )

                response = self.client.delete(url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_405_METHOD_NOT_ALLOWED
                )

        self.inflow.refresh_from_db()
        self.outflow.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(self.inflow.quantity, 100)
        self.assertEqual(self.outflow.quantity, 30)
        self.assertEqual(self.product.quantity, 70)
