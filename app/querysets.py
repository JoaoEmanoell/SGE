from django.core.exceptions import ValidationError
from django.db import models


class MovementQuerySet(models.QuerySet):

    def update(self, **kwargs):
        raise ValidationError(
            'Não é permitido alterar movimentações de estoque.'
        )

    def delete(self):
        raise ValidationError(
            'Não é permitido excluir movimentações de estoque.'
        )

    def bulk_create(self, *args, **kwargs):
        raise ValidationError(
            'Não é permitido criar movimentações de estoque em massa.'
        )

    def bulk_update(self, *args, **kwargs):
        raise ValidationError(
            'Não é permitido atualizar movimentações de estoque em massa.'
        )
