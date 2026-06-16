import asyncio
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from asgiref.sync import sync_to_async
from accounts.models import User
from flashcards.services import FlashcardGenerationService

async def test():
    print('GEMINI_API_KEY:', os.environ.get('GEMINI_API_KEY'))
    user = await sync_to_async(User.objects.first)()
    if not user:
        print('No user')
        return
    service = FlashcardGenerationService()
    print('Testing flashcard generation...')
    try:
        fset = await service.generate(
            user=user,
            topic='Causes of WW2',
            count=5,
            subject='',
            title='WW2'
        )
        print('Flashcards generated:', fset.title)
    except Exception as e:
        import traceback
        traceback.print_exc()

asyncio.run(test())
