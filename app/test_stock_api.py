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


class StockAPITestCase(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser(
            username='admin_estoque_teste',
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

        self.inflows_url = reverse(
            'inflow-create-list-api-view'
        )

        self.outflows_url = reverse(
            'outflow-create-list-api-view'
        )

    def create_inflow(self, quantity=100):
        return self.client.post(
            self.inflows_url,
            {
                'supplier': self.supplier.pk,
                'product': self.product.pk,
                'quantity': quantity,
                'description': 'Entrada de teste',
            },
            format='json'
        )

    def create_outflow(self, quantity=30):
        return self.client.post(
            self.outflows_url,
            {
                'product': self.product.pk,
                'quantity': quantity,
                'description': 'Saida de teste',
            },
            format='json'
        )

    def assert_stock(self, quantity):
        self.product.refresh_from_db()

        self.assertEqual(
            self.product.quantity,
            quantity
        )

    def test_inflow_list(self):
        response = self.client.get(self.inflows_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_outflow_list(self):
        response = self.client.get(self.outflows_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_create_inflow(self):
        response = self.create_inflow()

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data
        )

        self.assertEqual(Inflow.objects.count(), 1)
        self.assert_stock(100)

    def test_create_outflow(self):
        self.create_inflow()

        response = self.create_outflow()

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data
        )

        self.assertEqual(Outflow.objects.count(), 1)
        self.assert_stock(70)

    def test_zero_inflow_is_rejected(self):
        response = self.create_inflow(0)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertEqual(Inflow.objects.count(), 0)
        self.assert_stock(0)

    def test_negative_inflow_is_rejected(self):
        response = self.create_inflow(-10)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertEqual(Inflow.objects.count(), 0)
        self.assert_stock(0)

    def test_zero_outflow_is_rejected(self):
        self.create_inflow()

        response = self.create_outflow(0)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertEqual(Outflow.objects.count(), 0)
        self.assert_stock(100)

    def test_negative_outflow_is_rejected(self):
        self.create_inflow()

        response = self.create_outflow(-10)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertEqual(Outflow.objects.count(), 0)
        self.assert_stock(100)

    def test_insufficient_stock_is_rejected(self):
        self.create_inflow()
        self.create_outflow(30)

        response = self.create_outflow(80)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertEqual(Outflow.objects.count(), 1)
        self.assert_stock(70)

    def test_empty_stock_is_rejected(self):
        response = self.create_outflow(1)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertEqual(Outflow.objects.count(), 0)
        self.assert_stock(0)

    def test_exact_stock_quantity(self):
        self.create_inflow()

        response = self.create_outflow(100)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        self.assertEqual(Outflow.objects.count(), 1)
        self.assert_stock(0)

    def test_multiple_stock_movements(self):
        responses = [
            self.create_inflow(100),
            self.create_outflow(30),
            self.create_inflow(20),
            self.create_outflow(15),
        ]

        for response in responses:
            self.assertEqual(
                response.status_code,
                status.HTTP_201_CREATED,
                response.data
            )

        self.assertEqual(Inflow.objects.count(), 2)
        self.assertEqual(Outflow.objects.count(), 2)
        self.assert_stock(75)

    def test_inflow_detail(self):
        self.create_inflow()

        inflow = Inflow.objects.first()

        url = reverse(
            'inflow-detail-api-view',
            kwargs={'pk': inflow.pk}
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(response.data['quantity'], 100)

    def test_outflow_detail(self):
        self.create_inflow()
        self.create_outflow()

        outflow = Outflow.objects.first()

        url = reverse(
            'outflow-detail-api-view',
            kwargs={'pk': outflow.pk}
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(response.data['quantity'], 30)

    def test_inflow_update_is_not_allowed(self):
        self.create_inflow()

        inflow = Inflow.objects.first()

        url = reverse(
            'inflow-detail-api-view',
            kwargs={'pk': inflow.pk}
        )

        response = self.client.patch(
            url,
            {'quantity': 999},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED
        )

        inflow.refresh_from_db()

        self.assertEqual(inflow.quantity, 100)
        self.assert_stock(100)

    def test_inflow_delete_is_not_allowed(self):
        self.create_inflow()

        inflow = Inflow.objects.first()

        url = reverse(
            'inflow-detail-api-view',
            kwargs={'pk': inflow.pk}
        )

        response = self.client.delete(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED
        )

        self.assertEqual(Inflow.objects.count(), 1)
        self.assert_stock(100)

    def test_outflow_update_is_not_allowed(self):
        self.create_inflow()
        self.create_outflow()

        outflow = Outflow.objects.first()

        url = reverse(
            'outflow-detail-api-view',
            kwargs={'pk': outflow.pk}
        )

        response = self.client.patch(
            url,
            {'quantity': 999},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED
        )

        outflow.refresh_from_db()

        self.assertEqual(outflow.quantity, 30)
        self.assert_stock(70)

    def test_outflow_delete_is_not_allowed(self):
        self.create_inflow()
        self.create_outflow()

        outflow = Outflow.objects.first()

        url = reverse(
            'outflow-detail-api-view',
            kwargs={'pk': outflow.pk}
        )

        response = self.client.delete(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED
        )

        self.assertEqual(Outflow.objects.count(), 1)
        self.assert_stock(70)
