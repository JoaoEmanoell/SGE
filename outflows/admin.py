from django.contrib import admin
from . import models


class OutflowAdmin(admin.ModelAdmin):

    list_display = (
        'product',
        'quantity',
        'unit_cost_price',
        'unit_selling_price',
        'created_at',
        'updated_at',
    )

    search_fields = (
        'product__title',
    )

    list_filter = (
        'product',
        'created_at',
    )

    readonly_fields = (
        'product',
        'quantity',
        'unit_cost_price',
        'unit_selling_price',
        'description',
        'created_at',
        'updated_at',
    )

    ordering = ('-created_at',)

    list_per_page = 20

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register(models.Outflow, OutflowAdmin)
