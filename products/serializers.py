from rest_framework import serializers
from products.models import Product


class ProductSerializer(serializers.ModelSerializer):

    class Meta:
        model = Product
        fields = '__all__'
        read_only_fields = (
            'quantity',
            'created_at',
            'updated_at',
        )

    def update(self, instance, validated_data):
        allowed_fields = (
            'title',
            'category',
            'brand',
            'description',
            'serie_number',
            'cost_price',
            'selling_price',
        )

        update_fields = []

        for field, value in validated_data.items():
            if field in allowed_fields:
                setattr(instance, field, value)
                update_fields.append(field)

        if update_fields:
            update_fields.append('updated_at')
            instance.save(update_fields=update_fields)

        instance.refresh_from_db()

        return instance
