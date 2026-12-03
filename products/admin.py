from django.contrib import admin
from . import models


class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'serie_number',
        'category',
        'brand',
        'cost_price',
        'selling_price',
        'quantity',
    )

    search_fields = (
        'title',
        'serie_number',
    )

    list_filter = (
        'category',
        'brand',
    )

    readonly_fields = (
        'quantity',
        'created_at',
        'updated_at',
    )

    list_per_page = 20

    def save_model(self, request, obj, form, change):
        if change:
            update_fields = [
                field
                for field in form.changed_data
                if field != 'quantity'
            ]

            if update_fields:
                update_fields.append('updated_at')
                obj.save(update_fields=update_fields)
        else:
            obj.quantity = 0
            super().save_model(request, obj, form, change)


admin.site.register(models.Product, ProductAdmin)
