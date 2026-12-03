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


class ProductAPITestCase(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser(
            username='admin_produtos_teste',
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

    def create_product(self, **kwargs):
        data = self.product_data.copy()
        data.update(kwargs)

        return self.client.post(
            self.list_url,
            data,
            format='json'
        )

    def assert_stock(self, quantity):
        self.product.refresh_from_db()
        self.assertEqual(
            self.product.quantity,
            quantity
        )

    def create_stock(self):
        Inflow.objects.create(
            supplier=self.supplier,
            product=self.product,
            quantity=100
        )

        Outflow.objects.create(
            product=self.product,
            quantity=30
        )

        self.assert_stock(70)

    def test_create_valid_product(self):
        response = self.create_product()

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data
        )

        product = Product.objects.get(
            title='Novo Produto'
        )

        self.assertEqual(product.quantity, 0)
        self.assertEqual(
            product.cost_price,
            Decimal('80.00')
        )
        self.assertEqual(
            product.selling_price,
            Decimal('150.00')
        )

    def test_create_without_required_fields(self):
        fields = (
            'title',
            'brand',
            'category',
            'cost_price',
            'selling_price',
        )

        for field in fields:
            with self.subTest(field=field):
                data = self.product_data.copy()
                data.pop(field)

                response = self.client.post(
                    self.list_url,
                    data,
                    format='json'
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST
                )

                self.assertIn(field, response.data)
                self.assertEqual(Product.objects.count(), 1)

    def test_empty_title_is_rejected(self):
        response = self.create_product(title='')

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertEqual(Product.objects.count(), 1)

    def test_long_title_is_rejected(self):
        response = self.create_product(
            title='A' * 501
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertEqual(Product.objects.count(), 1)

    def test_negative_cost_price_is_rejected(self):
        response = self.create_product(
            cost_price='-10.00'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertEqual(Product.objects.count(), 1)

    def test_negative_selling_price_is_rejected(self):
        response = self.create_product(
            selling_price='-10.00'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertEqual(Product.objects.count(), 1)

    def test_invalid_decimal_prices_are_rejected(self):
        fields = (
            'cost_price',
            'selling_price',
        )

        for field in fields:
            with self.subTest(field=field):
                response = self.create_product(
                    **{field: 'valor_invalido'}
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST
                )

                self.assertEqual(Product.objects.count(), 1)

    def test_excess_decimal_places_are_rejected(self):
        fields = (
            'cost_price',
            'selling_price',
        )

        for field in fields:
            with self.subTest(field=field):
                response = self.create_product(
                    **{field: '10.999'}
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST
                )

                self.assertEqual(Product.objects.count(), 1)

    def test_nonexistent_brand_is_rejected(self):
        response = self.create_product(
            brand=999999
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertEqual(Product.objects.count(), 1)

    def test_nonexistent_category_is_rejected(self):
        response = self.create_product(
            category=999999
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertEqual(Product.objects.count(), 1)

    def test_create_product_ignores_quantity(self):
        response = self.create_product(
            quantity=999
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data
        )

        product = Product.objects.get(
            title='Novo Produto'
        )

        self.assertEqual(product.quantity, 0)

    def test_patch_cannot_change_stock(self):
        self.create_stock()

        response = self.client.patch(
            self.detail_url,
            {
                'title': 'Produto Atualizado',
                'quantity': 999,
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assert_stock(70)

        self.assertEqual(
            self.product.title,
            'Produto Atualizado'
        )

    def test_put_cannot_change_stock(self):
        self.create_stock()

        data = self.product_data.copy()
        data['quantity'] = 999

        response = self.client.put(
            self.detail_url,
            data,
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assert_stock(70)

        self.assertEqual(
            self.product.title,
            'Novo Produto'
        )

    def test_invalid_update_preserves_product(self):
        self.create_stock()

        response = self.client.patch(
            self.detail_url,
            {
                'title': 'Alteracao Invalida',
                'cost_price': '-50.00',
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assert_stock(70)

        self.assertEqual(
            self.product.title,
            'Produto Teste'
        )

        self.assertEqual(
            self.product.cost_price,
            Decimal('50.00')
        )

    def test_retrieve_nonexistent_product(self):
        url = reverse(
            'product-detail-api-view',
            kwargs={'pk': 999999}
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND
        )
