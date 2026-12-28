import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from ai.agent import SGEAgent


logger = logging.getLogger(__name__)


@login_required
@require_POST
def generate_analysis(request):
    if not request.user.is_superuser:
        raise PermissionDenied

    try:
        SGEAgent().invoke()
        messages.success(request, 'Análise gerada com sucesso!')
    except Exception:
        logger.exception('Erro ao gerar análise do SGE Agent')
        messages.error(request, 'Não foi possível gerar a análise.')

    return redirect('home')
