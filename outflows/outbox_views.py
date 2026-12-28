from secrets import compare_digest

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from services.outbox import process_outbox


@csrf_exempt
@require_POST
def process_outbox_view(request):
    expected = settings.OUTBOX_PROCESS_TOKEN
    provided = request.headers.get('X-Outbox-Token', '')

    if not expected or not compare_digest(
        provided.encode('utf-8'),
        expected.encode('utf-8'),
    ):
        return JsonResponse(
            {'error': 'Não autorizado'},
            status=401,
        )

    result = process_outbox(batch_size=1)

    return JsonResponse(result)
