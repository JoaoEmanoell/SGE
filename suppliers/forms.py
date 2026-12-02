from django import forms
from . import models


class SupplierForm(forms.ModelForm):

    class Meta:
        model = models.Suppliers
        fields = ['name', 'description']
        widgets = {
            'name': forms.TelInput({'class': 'form-control'}),
            'description': forms.Textarea({'class': 'form-control', 'rows': 3}),
        }
        labels = {
            'name': 'Nome',
            'description': 'Descrição',
        }
