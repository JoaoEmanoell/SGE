from django.contrib import admin
from . import models


class InflowAdmin(admin.ModelAdmin):
    list_display = (
        'supplier',
        'product',
        'quantity',
        'created_at',
        'updated_at',
    )

    search_fields = (
        'supplier__name',
        'product__title',
    )

    list_filter = (
        'supplier',
        'product',
        'created_at',
    )

    readonly_fields = (
        'supplier',
        'product',
        'quantity',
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


admin.site.register(models.Inflow, InflowAdmin)
