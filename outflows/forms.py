from django import forms
from django.core.exceptions import ValidationError
from . import models


class OutflowForm(forms.ModelForm):

    class Meta:
        model = models.Outflow
        fields = ['product', 'quantity', 'description']
        widgets = {
            'product': forms.Select({
                'class': 'form-select'
            }),
            'quantity': forms.NumberInput({
                'class': 'form-control',
                'min': '1',
                'step': '1'
            }),
            'description': forms.Textarea({
                'class': 'form-control',
                'rows': 3
            }),
        }
        labels = {
            'product': 'Produto',
            'quantity': 'Quantidade',
            'description': 'Descrição',
        }

    def clean_quantity(self):
        quantity = self.cleaned_data.get('quantity')
        product = self.cleaned_data.get('product')

        if quantity is None or quantity <= 0:
            raise ValidationError(
                'A quantidade deve ser maior que zero.'
            )

        if product is None:
            return quantity

        if quantity > product.quantity:
            raise ValidationError(
                f'Estoque insuficiente para o produto {product.title}. '
                f'Quantidade disponível: {product.quantity} unidades.'
            )

        return quantity
