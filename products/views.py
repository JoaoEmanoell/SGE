from rest_framework import generics, status
from rest_framework.response import Response
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db.models.deletion import ProtectedError
from django.http import HttpResponseRedirect
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, DetailView, UpdateView, DeleteView
from . import models, forms, serializers
from app import metrics
from categories.models import Category
from brands.models import Brand


class ProductListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = models.Product
    template_name = 'product_list.html'
    context_object_name = 'products'
    paginate_by = 10
    permission_required = 'products.view_product'

    def get_queryset(self):
        queryset = super().get_queryset().select_related(
            'category',
            'brand'
        )

        title = self.request.GET.get('title')
        serie_number = self.request.GET.get('serie_number')
        category = self.request.GET.get('category')
        brand = self.request.GET.get('brand')

        max_id = 9223372036854775807

        if title:
            queryset = queryset.filter(
                title__icontains=title
            )

        if serie_number:
            queryset = queryset.filter(
                serie_number__icontains=serie_number
            )

        if category:
            try:
                category_id = int(category)
            except (ValueError, OverflowError):
                return queryset.none()

            if not 1 <= category_id <= max_id:
                return queryset.none()

            queryset = queryset.filter(
                category_id=category_id
            )

        if brand:
            try:
                brand_id = int(brand)
            except (ValueError, OverflowError):
                return queryset.none()

            if not 1 <= brand_id <= max_id:
                return queryset.none()

            queryset = queryset.filter(
                brand_id=brand_id
            )

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['product_metrics'] = metrics.get_product_metrics()
        context['categories'] = Category.objects.all()
        context['brands'] = Brand.objects.all()
        return context


class ProductCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = models.Product
    template_name = 'product_create.html'
    form_class = forms.ProductForm
    success_url = reverse_lazy('product_list')
    permission_required = 'products.add_product'


class ProductDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = models.Product
    template_name = 'product_detail.html'
    permission_required = 'products.view_product'


class ProductUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = models.Product
    template_name = 'product_update.html'
    form_class = forms.ProductForm
    success_url = reverse_lazy('product_list')
    permission_required = 'products.change_product'

    def form_valid(self, form):
        self.object = form.save(commit=False)

        allowed_fields = (
            'title',
            'category',
            'brand',
            'description',
            'serie_number',
            'cost_price',
            'selling_price',
        )

        update_fields = [
            field
            for field in form.changed_data
            if field in allowed_fields
        ]

        if update_fields:
            update_fields.append('updated_at')
            self.object.save(update_fields=update_fields)

        return HttpResponseRedirect(self.get_success_url())


class ProductDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = models.Product
    template_name = 'product_delete.html'
    success_url = reverse_lazy('product_list')
    permission_required = 'products.delete_product'

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
            messages.success(
                self.request,
                'Produto excluído com sucesso.'
            )
            return response

        except ProtectedError:
            messages.error(
                self.request,
                'Não é possível excluir este produto, '
                'pois existem movimentações de estoque vinculadas a ele.'
            )
            return redirect('product_list')


class ProductCreateListAPIView(generics.ListCreateAPIView):
    queryset = models.Product.objects.select_related(
        'category',
        'brand'
    )
    serializer_class = serializers.ProductSerializer


class ProductRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = models.Product.objects.select_related(
        'category',
        'brand'
    )
    serializer_class = serializers.ProductSerializer

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)

        except ProtectedError:
            return Response(
                {
                    'detail': (
                        'Não é possível excluir este produto, '
                        'pois existem movimentações de estoque '
                        'vinculadas a ele.'
                    )
                },
                status=status.HTTP_409_CONFLICT
            )
