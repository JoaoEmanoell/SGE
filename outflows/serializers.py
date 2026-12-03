from rest_framework import serializers
from outflows.models import Outflow


class OutflowSerializer(serializers.ModelSerializer):

    class Meta:
        model = Outflow
        fields = '__all__'

        read_only_fields = (
            'unit_cost_price',
            'unit_selling_price',
            'created_at',
            'updated_at',
        )

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                'A quantidade deve ser maior que zero.'
            )

        return value

    def validate(self, attrs):
        product = attrs.get('product')
        quantity = attrs.get('quantity')

        if product is not None and quantity is not None:
            if quantity > product.quantity:
                raise serializers.ValidationError({
                    'quantity': (
                        f'Estoque insuficiente para o produto '
                        f'{product.title}. Quantidade disponível: '
                        f'{product.quantity} unidades.'
                    )
                })

        return attrs
