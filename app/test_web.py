from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from brands.models import Brand
from categories.models import Category
from suppliers.models import Suppliers
from products.models import Product
from inflows.models import Inflow
from outflows.models import Outflow


class WebSecurityTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser(
            username='admin_web_teste',
            password='SenhaTeste123!'
        )

        cls.user = get_user_model().objects.create_user(
            username='usuario_web_teste',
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
            ('brand', cls.brand),
            ('category', cls.category),
            ('supplier', cls.supplier),
            ('product', cls.product),
            ('inflow', cls.inflow),
            ('outflow', cls.outflow),
        )

    def setUp(self):
        self.client.force_login(self.admin)

        self.product_data = {
            'title': 'Produto Atualizado',
            'brand': self.brand.pk,
            'category': self.category.pk,
            'description': 'Descricao de teste',
            'serie_number': 'TESTE001',
            'cost_price': '50.00',
            'selling_price': '149.00',
            'quantity': 999,
        }

    def grant_permission(self, model, action):
        permission = Permission.objects.get(
            content_type__app_label=model._meta.app_label,
            content_type__model=model._meta.model_name,
            codename=f'{action}_{model._meta.model_name}'
        )

        self.user.user_permissions.add(permission)

    def assert_stock(self, quantity=70):
        self.product.refresh_from_db()

        self.assertEqual(
            self.product.quantity,
            quantity
        )

    def test_dashboard_is_accessible(self):
        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)

    def test_anonymous_dashboard_is_blocked(self):
        self.client.logout()

        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 302)

    def test_dashboard_without_permission_is_blocked(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 403)

    def test_dashboard_with_permissions(self):
        self.grant_permission(Product, 'view')
        self.grant_permission(Outflow, 'view')

        self.client.force_login(self.user)

        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)

    def test_list_pages_are_accessible(self):
        for resource, obj in self.resources:
            with self.subTest(resource=resource):
                response = self.client.get(
                    reverse(f'{resource}_list')
                )

                self.assertEqual(
                    response.status_code,
                    200
                )

    def test_anonymous_list_pages_are_blocked(self):
        self.client.logout()

        for resource, obj in self.resources:
            with self.subTest(resource=resource):
                response = self.client.get(
                    reverse(f'{resource}_list')
                )

                self.assertEqual(
                    response.status_code,
                    302
                )

    def test_list_pages_without_permission(self):
        self.client.force_login(self.user)

        for resource, obj in self.resources:
            with self.subTest(resource=resource):
                response = self.client.get(
                    reverse(f'{resource}_list')
                )

                self.assertEqual(
                    response.status_code,
                    403
                )

    def test_detail_pages_are_accessible(self):
        for resource, obj in self.resources:
            with self.subTest(resource=resource):
                response = self.client.get(
                    reverse(
                        f'{resource}_detail',
                        kwargs={'pk': obj.pk}
                    )
                )

                self.assertEqual(
                    response.status_code,
                    200
                )

    def test_detail_pages_without_permission(self):
        self.client.force_login(self.user)

        for resource, obj in self.resources:
            with self.subTest(resource=resource):
                response = self.client.get(
                    reverse(
                        f'{resource}_detail',
                        kwargs={'pk': obj.pk}
                    )
                )

                self.assertEqual(
                    response.status_code,
                    403
                )

    def test_create_pages_are_accessible(self):
        for resource, obj in self.resources:
            with self.subTest(resource=resource):
                response = self.client.get(
                    reverse(f'{resource}_create')
                )

                self.assertEqual(
                    response.status_code,
                    200
                )

    def test_create_pages_without_permission(self):
        self.client.force_login(self.user)

        for resource, obj in self.resources:
            with self.subTest(resource=resource):
                response = self.client.get(
                    reverse(f'{resource}_create')
                )

                self.assertEqual(
                    response.status_code,
                    403
                )

    def test_product_creation_ignores_quantity(self):
        data = self.product_data.copy()
        data['title'] = 'Novo Produto Web'

        response = self.client.post(
            reverse('product_create'),
            data
        )

        self.assertEqual(response.status_code, 302)

        product = Product.objects.get(
            title='Novo Produto Web'
        )

        self.assertEqual(product.quantity, 0)

    def test_product_update_preserves_stock(self):
        response = self.client.post(
            reverse(
                'product_update',
                kwargs={'pk': self.product.pk}
            ),
            self.product_data
        )

        self.assertEqual(response.status_code, 302)

        self.assert_stock()

        self.assertEqual(
            self.product.title,
            'Produto Atualizado'
        )

    def test_negative_product_price_is_rejected(self):
        data = self.product_data.copy()
        data['cost_price'] = '-50.00'

        response = self.client.post(
            reverse(
                'product_update',
                kwargs={'pk': self.product.pk}
            ),
            data
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            'cost_price',
            response.context['form'].errors
        )

        self.assert_stock()

        self.assertEqual(
            self.product.cost_price,
            Decimal('50.00')
        )

    def test_invalid_product_filters_are_safe(self):
        filters = (
            {'category': 'invalido'},
            {'brand': 'invalido'},
            {'category': '999999999999999999999'},
            {'brand': '999999999999999999999'},
        )

        for data in filters:
            with self.subTest(data=data):
                response = self.client.get(
                    reverse('product_list'),
                    data
                )

                self.assertEqual(
                    response.status_code,
                    200
                )

                self.assertEqual(
                    len(response.context['object_list']),
                    0
                )

    def test_product_title_filter(self):
        response = self.client.get(
            reverse('product_list'),
            {'title': 'Produto Teste'}
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            self.product,
            response.context['object_list']
        )

        response = self.client.get(
            reverse('product_list'),
            {'title': 'Produto Inexistente'}
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            len(response.context['object_list']),
            0
        )

    def test_inflow_creation_increases_stock(self):
        response = self.client.post(
            reverse('inflow_create'),
            {
                'supplier': self.supplier.pk,
                'product': self.product.pk,
                'quantity': 20,
                'description': 'Entrada de teste',
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertEqual(Inflow.objects.count(), 2)

        self.assert_stock(90)

    def test_outflow_creation_decreases_stock(self):
        response = self.client.post(
            reverse('outflow_create'),
            {
                'product': self.product.pk,
                'quantity': 20,
                'description': 'Saida de teste',
            }
        )

        self.assertRedirects(
            response,
            reverse('outflow_list'),
            fetch_redirect_response=False
        )

        self.assertEqual(Outflow.objects.count(), 2)

        self.assert_stock(50)

    def test_invalid_inflow_quantities_are_rejected(self):
        for quantity in (0, -10):
            with self.subTest(quantity=quantity):
                response = self.client.post(
                    reverse('inflow_create'),
                    {
                        'supplier': self.supplier.pk,
                        'product': self.product.pk,
                        'quantity': quantity,
                    }
                )

                self.assertEqual(
                    response.status_code,
                    200
                )

                self.assertIn(
                    'quantity',
                    response.context['form'].errors
                )

                self.assertEqual(
                    Inflow.objects.count(),
                    1
                )

                self.assert_stock()

    def test_invalid_outflow_quantities_are_rejected(self):
        for quantity in (0, -10, 71):
            with self.subTest(quantity=quantity):
                response = self.client.post(
                    reverse('outflow_create'),
                    {
                        'product': self.product.pk,
                        'quantity': quantity,
                    }
                )

                self.assertEqual(
                    response.status_code,
                    200
                )

                self.assertIn(
                    'quantity',
                    response.context['form'].errors
                )

                self.assertEqual(
                    Outflow.objects.count(),
                    1
                )

                self.assert_stock()

    def test_linked_objects_cannot_be_deleted(self):
        resources = (
            ('brand', self.brand),
            ('category', self.category),
            ('supplier', self.supplier),
            ('product', self.product),
        )

        for resource, obj in resources:
            with self.subTest(resource=resource):
                response = self.client.post(
                    reverse(
                        f'{resource}_delete',
                        kwargs={'pk': obj.pk}
                    )
                )

                self.assertRedirects(
                    response,
                    reverse(f'{resource}_list'),
                    fetch_redirect_response=False
                )

                self.assertTrue(
                    type(obj).objects.filter(
                        pk=obj.pk
                    ).exists()
                )

        self.assert_stock()

        self.assertEqual(Inflow.objects.count(), 1)
        self.assertEqual(Outflow.objects.count(), 1)

    def test_missing_objects_return_404(self):
        for resource, obj in self.resources:
            with self.subTest(resource=resource):
                response = self.client.get(
                    reverse(
                        f'{resource}_detail',
                        kwargs={'pk': 999999}
                    )
                )

                self.assertEqual(
                    response.status_code,
                    404
                )

    def test_unauthorized_movement_posts_are_blocked(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse('inflow_create'),
            {
                'supplier': self.supplier.pk,
                'product': self.product.pk,
                'quantity': 100,
            }
        )

        self.assertEqual(response.status_code, 403)

        response = self.client.post(
            reverse('outflow_create'),
            {
                'product': self.product.pk,
                'quantity': 10,
            }
        )

        self.assertEqual(response.status_code, 403)

        self.assertEqual(Inflow.objects.count(), 1)
        self.assertEqual(Outflow.objects.count(), 1)

        self.assert_stock()

    def test_user_with_view_permission_can_list_products(self):
        self.grant_permission(Product, 'view')

        self.client.force_login(self.user)

        response = self.client.get(
            reverse('product_list')
        )

        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            reverse('product_create')
        )

        self.assertEqual(response.status_code, 403)
