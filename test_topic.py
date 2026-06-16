import asyncio
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from quizzes.services import QuizGenerationService
from accounts.models import User

from asgiref.sync import sync_to_async

async def test():
    user = await sync_to_async(User.objects.first)()
    if not user:
        print('No user')
        return
    service = QuizGenerationService()
    print('Testing topic generation...')
    try:
        quiz = await service.generate_from_topic(
            user=user,
            title='Test',
            description='Test topic',
            difficulty='easy',
            time_limit=10,
            total_questions=2,
            sections=[{'count': 2, 'type': 'multiple_choice'}]
        )
        print('Quiz generated:', quiz.title)
    except Exception as e:
        print('Error:', repr(e))

asyncio.run(test())
