"""
flashcards/services.py — FlashcardGenerationService (IS-A BaseService).

OOP — ENCAPSULATION: AI call + persistence of a set and its cards hidden behind
one ``generate`` method. POLYMORPHISM: uses the shared AnthropicService.
"""

from django.db import transaction

from core.ai import gemini
from core.services import BaseService

from .models import Flashcard, FlashcardSet


class FlashcardGenerationService(BaseService):
    name = "flashcard_generation"

    async def generate(self, *, user, topic, count, subject, title):
        context = f" (Subject: {subject})" if subject else ""
        prompt = (
            f"Generate exactly {count} flashcards for studying: {topic}{context}\n"
            "Each card should have a short term/concept on the front, and the definition formatted as bullet pointers on the back.\n"
            'Return ONLY valid JSON:\n{\n  "flashcards": [\n'
            '    {"term": "...", "definition": "• point 1\\n• point 2", "hint": "optional or null"}\n'
            "  ]\n}"
        )
        ai_result = await gemini.complete_json(prompt)
        from asgiref.sync import sync_to_async
        return await sync_to_async(self._persist)(
            user=user, topic=topic, subject=subject, title=title,
            cards=ai_result.get("flashcards", []),
        )

    def _persist(self, *, user, topic, subject, title, cards):
        with transaction.atomic():
            fset = FlashcardSet.objects.create(
                user=user,
                title=title or f"Flashcards: {topic}",
                subject=subject,
                description=f"AI-generated study pointers for: {topic}",
            )
            for idx, card in enumerate(cards):
                Flashcard.objects.create(
                    flashcard_set=fset,
                    term=card.get("term", ""),
                    definition=card.get("definition", ""),
                    hint=card.get("hint"),
                    order_index=idx,
                )
        return fset
