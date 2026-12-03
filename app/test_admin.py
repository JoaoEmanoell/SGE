from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from brands.models import Brand
from categories.models import Category
from suppliers.models import Suppliers
from products.models import Product
from inflows.models import Inflow
from outflows.models import Outflow


class AdminSecurityTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser(
            username='admin_painel_teste',
            password='SenhaTeste123!'
        )

        cls.common_user = get_user_model().objects.create_user(
            username='usuario_comum_teste',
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

    def setUp(self):
        self.client.force_login(self.user)

        self.product_data = {
            'title': 'Produto Atualizado',
            'brand': self.brand.pk,
            'category': self.category.pk,
            'description': 'Descricao de teste',
            'serie_number': 'TESTE001',
            'cost_price': '50.00',
            'selling_price': '149.00',
            'quantity': 999,
            '_save': 'Salvar',
        }

    def get_admin_url(self, model, action, obj=None):
        app_label = model._meta.app_label
        model_name = model._meta.model_name

        url_name = (
            f'admin:{app_label}_{model_name}_{action}'
        )

        if obj is not None:
            return reverse(
                url_name,
                args=[obj.pk]
            )

        return reverse(url_name)

    def assert_stock(self, quantity=70):
        self.product.refresh_from_db()

        self.assertEqual(
            self.product.quantity,
            quantity
        )

    def assert_movements_preserved(self):
        self.inflow.refresh_from_db()
        self.outflow.refresh_from_db()

        self.assertEqual(self.inflow.quantity, 100)
        self.assertEqual(self.outflow.quantity, 30)
        self.assertEqual(Inflow.objects.count(), 1)
        self.assertEqual(Outflow.objects.count(), 1)

        self.assert_stock()

    def test_superuser_can_access_admin(self):
        response = self.client.get(
            reverse('admin:index')
        )

        self.assertEqual(response.status_code, 200)

    def test_anonymous_user_cannot_access_admin(self):
        self.client.logout()

        response = self.client.get(
            reverse('admin:index')
        )

        self.assertEqual(response.status_code, 302)

        self.assertIn(
            reverse('admin:login'),
            response.url
        )

    def test_common_user_cannot_access_admin(self):
        self.client.force_login(self.common_user)

        response = self.client.get(
            reverse('admin:index')
        )

        self.assertEqual(response.status_code, 302)

        self.assertIn(
            reverse('admin:login'),
            response.url
        )

    def test_product_list_is_accessible(self):
        response = self.client.get(
            self.get_admin_url(Product, 'changelist')
        )

        self.assertEqual(response.status_code, 200)

    def test_product_quantity_is_read_only(self):
        response = self.client.get(
            self.get_admin_url(
                Product,
                'change',
                self.product
            )
        )

        self.assertEqual(response.status_code, 200)

        admin_form = response.context['adminform']

        self.assertIn(
            'quantity',
            admin_form.readonly_fields
        )

        self.assertNotIn(
            'quantity',
            admin_form.form.fields
        )

    def test_product_creation_ignores_quantity(self):
        data = self.product_data.copy()
        data['title'] = 'Novo Produto Admin'

        response = self.client.post(
            self.get_admin_url(Product, 'add'),
            data
        )

        self.assertEqual(response.status_code, 302)

        product = Product.objects.get(
            title='Novo Produto Admin'
        )

        self.assertEqual(product.quantity, 0)

    def test_product_update_preserves_stock(self):
        response = self.client.post(
            self.get_admin_url(
                Product,
                'change',
                self.product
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
            self.get_admin_url(
                Product,
                'change',
                self.product
            ),
            data
        )

        self.assertEqual(response.status_code, 200)

        form = response.context['adminform'].form

        self.assertIn('cost_price', form.errors)

        self.assert_stock()

        self.assertEqual(
            self.product.cost_price,
            Decimal('50.00')
        )

        self.assertEqual(
            self.product.title,
            'Produto Teste'
        )

    def test_linked_product_deletion_is_blocked(self):
        response = self.client.post(
            self.get_admin_url(
                Product,
                'delete',
                self.product
            ),
            {'post': 'yes'}
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            Product.objects.filter(
                pk=self.product.pk
            ).exists()
        )

        self.assert_movements_preserved()

    def test_movement_lists_are_accessible(self):
        for model in (Inflow, Outflow):
            with self.subTest(model=model):
                response = self.client.get(
                    self.get_admin_url(
                        model,
                        'changelist'
                    )
                )

                self.assertEqual(
                    response.status_code,
                    200
                )

    def test_movement_details_are_accessible(self):
        resources = (
            (Inflow, self.inflow),
            (Outflow, self.outflow),
        )

        for model, obj in resources:
            with self.subTest(model=model):
                response = self.client.get(
                    self.get_admin_url(
                        model,
                        'change',
                        obj
                    )
                )

                self.assertEqual(
                    response.status_code,
                    200
                )

                self.assertFalse(
                    response.context[
                        'has_change_permission'
                    ]
                )

    def test_movement_creation_pages_are_blocked(self):
        for model in (Inflow, Outflow):
            with self.subTest(model=model):
                response = self.client.get(
                    self.get_admin_url(model, 'add')
                )

                self.assertEqual(
                    response.status_code,
                    403
                )

    def test_movement_creation_posts_are_blocked(self):
        resources = (
            (
                Inflow,
                {
                    'supplier': self.supplier.pk,
                    'product': self.product.pk,
                    'quantity': 100,
                }
            ),
            (
                Outflow,
                {
                    'product': self.product.pk,
                    'quantity': 10,
                }
            ),
        )

        for model, data in resources:
            with self.subTest(model=model):
                response = self.client.post(
                    self.get_admin_url(model, 'add'),
                    data
                )

                self.assertEqual(
                    response.status_code,
                    403
                )

        self.assert_movements_preserved()

    def test_movement_updates_are_blocked(self):
        resources = (
            (Inflow, self.inflow),
            (Outflow, self.outflow),
        )

        for model, obj in resources:
            with self.subTest(model=model):
                response = self.client.post(
                    self.get_admin_url(
                        model,
                        'change',
                        obj
                    ),
                    {'quantity': 999}
                )

                self.assertEqual(
                    response.status_code,
                    403
                )

        self.assert_movements_preserved()

    def test_movement_deletion_pages_are_blocked(self):
        resources = (
            (Inflow, self.inflow),
            (Outflow, self.outflow),
        )

        for model, obj in resources:
            with self.subTest(model=model):
                response = self.client.get(
                    self.get_admin_url(
                        model,
                        'delete',
                        obj
                    )
                )

                self.assertEqual(
                    response.status_code,
                    403
                )

    def test_movement_deletion_posts_are_blocked(self):
        resources = (
            (Inflow, self.inflow),
            (Outflow, self.outflow),
        )

        for model, obj in resources:
            with self.subTest(model=model):
                response = self.client.post(
                    self.get_admin_url(
                        model,
                        'delete',
                        obj
                    ),
                    {'post': 'yes'}
                )

                self.assertEqual(
                    response.status_code,
                    403
                )

        self.assert_movements_preserved()

    def test_movement_bulk_delete_is_unavailable(self):
        for model in (Inflow, Outflow):
            with self.subTest(model=model):
                response = self.client.get(
                    self.get_admin_url(
                        model,
                        'changelist'
                    )
                )

                changelist = response.context['cl']

                actions = (
                    changelist.model_admin.get_actions(
                        response.wsgi_request
                    )
                )

                self.assertNotIn(
                    'delete_selected',
                    actions
                )

        self.assert_movements_preserved()
