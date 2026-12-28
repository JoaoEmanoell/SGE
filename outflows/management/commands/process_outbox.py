from django.core.management.base import BaseCommand, CommandError
from services.outbox import process_outbox


class Command(BaseCommand):
    help = 'Processa eventos pendentes do Transactional Outbox.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--batch-size',
            type=int,
            default=20,
        )

    def handle(self, *args, **options):
        batch_size = options['batch_size']

        if not 1 <= batch_size <= 100:
            raise CommandError(
                'O batch-size deve estar entre 1 e 100.'
            )

        result = process_outbox(batch_size=batch_size)

        self.stdout.write(
            self.style.SUCCESS(
                f"Enviados: {result['sent']} | "
                f"Falhas: {result['failed']} | "
                f"Ignorados: {result['skipped']}"
            )
        )
