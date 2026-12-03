from decimal import Decimal
from django.contrib.auth import get_user_model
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


class DeleteAPITestCase(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser(
            username='admin_delete_teste',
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

    def setUp(self):
        refresh = RefreshToken.for_user(self.user)

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f'Bearer {refresh.access_token}'
            )
        )

    def delete_object(self, url_name, pk):
        url = reverse(
            url_name,
            kwargs={'pk': pk}
        )

        return self.client.delete(url)

    def create_inflow(self):
        return Inflow.objects.create(
            supplier=self.supplier,
            product=self.product,
            quantity=100
        )

    def test_delete_unlinked_brand(self):
        brand = Brand.objects.create(
            name='Marca Sem Vinculo'
        )

        response = self.delete_object(
            'brand-detail-api-view',
            brand.pk
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT
        )

        self.assertFalse(
            Brand.objects.filter(pk=brand.pk).exists()
        )

    def test_delete_linked_brand_is_blocked(self):
        response = self.delete_object(
            'brand-detail-api-view',
            self.brand.pk
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT
        )

        self.assertTrue(
            Brand.objects.filter(
                pk=self.brand.pk
            ).exists()
        )

        self.assertTrue(
            Product.objects.filter(
                pk=self.product.pk
            ).exists()
        )

    def test_delete_unlinked_category(self):
        category = Category.objects.create(
            name='Categoria Sem Vinculo'
        )

        response = self.delete_object(
            'category-detail-api-view',
            category.pk
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT
        )

        self.assertFalse(
            Category.objects.filter(
                pk=category.pk
            ).exists()
        )

    def test_delete_linked_category_is_blocked(self):
        response = self.delete_object(
            'category-detail-api-view',
            self.category.pk
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT
        )

        self.assertTrue(
            Category.objects.filter(
                pk=self.category.pk
            ).exists()
        )

        self.assertTrue(
            Product.objects.filter(
                pk=self.product.pk
            ).exists()
        )

    def test_delete_unlinked_supplier(self):
        response = self.delete_object(
            'supplier-detail-api-view',
            self.supplier.pk
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT
        )

        self.assertFalse(
            Suppliers.objects.filter(
                pk=self.supplier.pk
            ).exists()
        )

    def test_delete_linked_supplier_is_blocked(self):
        inflow = self.create_inflow()

        response = self.delete_object(
            'supplier-detail-api-view',
            self.supplier.pk
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT
        )

        self.assertTrue(
            Suppliers.objects.filter(
                pk=self.supplier.pk
            ).exists()
        )

        self.assertTrue(
            Inflow.objects.filter(
                pk=inflow.pk
            ).exists()
        )

        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 100)

    def test_delete_unlinked_product(self):
        response = self.delete_object(
            'product-detail-api-view',
            self.product.pk
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT
        )

        self.assertFalse(
            Product.objects.filter(
                pk=self.product.pk
            ).exists()
        )

    def test_delete_product_with_inflow_is_blocked(self):
        inflow = self.create_inflow()

        response = self.delete_object(
            'product-detail-api-view',
            self.product.pk
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT
        )

        self.assertTrue(
            Inflow.objects.filter(
                pk=inflow.pk
            ).exists()
        )

        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 100)

    def test_delete_product_with_movements_is_blocked(self):
        inflow = self.create_inflow()

        outflow = Outflow.objects.create(
            product=self.product,
            quantity=30
        )

        response = self.delete_object(
            'product-detail-api-view',
            self.product.pk
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT
        )

        self.assertTrue(
            Inflow.objects.filter(
                pk=inflow.pk
            ).exists()
        )

        self.assertTrue(
            Outflow.objects.filter(
                pk=outflow.pk
            ).exists()
        )

        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 70)

    def test_delete_nonexistent_objects(self):
        urls = (
            'brand-detail-api-view',
            'category-detail-api-view',
            'supplier-detail-api-view',
            'product-detail-api-view',
        )

        for url_name in urls:
            with self.subTest(url_name=url_name):
                response = self.delete_object(
                    url_name,
                    999999
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_404_NOT_FOUND
                )
