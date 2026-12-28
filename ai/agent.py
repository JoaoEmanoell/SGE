import json

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from openai import OpenAI

from ai import prompts, models
from ai.data import build_analysis_data


class SGEAgent:

    def __init__(self):
        self.__client = OpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL or None,
            timeout=60,
        )

    def __get_data(self):
        return json.dumps(
            build_analysis_data(),
            cls=DjangoJSONEncoder,
            ensure_ascii=False,
        )

    def invoke(self):
        response = self.__client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {
                    'role': 'system',
                    'content': prompts.SYSTEM_PROMPT,
                },
                {
                    'role': 'user',
                    'content': prompts.USER_PROMPT.replace(
                        '{{data}}',
                        self.__get_data(),
                    ),
                },
            ],
        )

        result = response.choices[0].message.content
        models.AIResult.objects.create(result=result)
