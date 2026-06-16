import asyncio
import os
import django
import base64

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from asgiref.sync import sync_to_async
from accounts.models import User
from quizzes.services import QuizGenerationService

async def test():
    user = await sync_to_async(User.objects.first)()
    if not user:
        return
    service = QuizGenerationService()
    print('Testing document generation...')
    try:
        b64 = base64.b64encode(b"This is a document about World War 2 causes.").decode()
        quiz = await service.generate_from_document(
            user=user,
            title='WW2 Quiz',
            description='Test doc',
            time_limit=10,
            total_questions=2,
            sections=[{'count': 2, 'type': 'multiple_choice'}],
            mime_type='text/plain',
            base64_data=b64
        )
        print('Quiz generated:', quiz.title)
    except Exception as e:
        import traceback
        traceback.print_exc()

asyncio.run(test())
