import os
import django
import json

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import Client
from accounts.models import User
from rest_framework_simplejwt.tokens import RefreshToken
import io

def test():
    user = User.objects.first()
    if not user:
        return
    
    refresh = RefreshToken.for_user(user)
    token = str(refresh.access_token)
    
    client = Client()
    
    print('Testing /api/quizzes/generate...')
    
    file_content = b'This is a fake document for World War 2.'
    fake_file = io.BytesIO(file_content)
    fake_file.name = 'ww2.txt'
    
    response = client.post('/api/quizzes/generate', {
        'title': 'Test',
        'total_questions': '2',
        'document': fake_file,
        'sections': json.dumps([{'count': '2', 'type': 'multiple_choice'}])
    }, HTTP_AUTHORIZATION=f'Bearer {token}')
    
    print('Status:', response.status_code)
    try:
        print('Response:', response.json())
    except:
        print('Raw Response:', response.content)

test()
