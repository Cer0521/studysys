import asyncio
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.ai import gemini

async def test():
    try:
        print('Testing gemini...')
        res = await gemini.complete_json('Return {\"hello\": \"world\"} in JSON')
        print('Success:', res)
    except Exception as e:
        print('Failed:', repr(e))

asyncio.run(test())
