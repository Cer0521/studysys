"""
quizzes/services.py

QuizGenerationService — AI generation + persistence of a Quiz aggregate.

OOP — INHERITANCE / ENCAPSULATION / POLYMORPHISM
------------------------------------------------
* INHERITANCE : IS-A BaseService.
* ENCAPSULATION: prompt building, AI call, and the multi-row save
                (quiz + questions + options) are private/internal; callers use
                ``generate_from_document`` / ``generate_from_topic``.
* POLYMORPHISM: both public methods funnel into ``_persist`` and call
                ``BaseAIService.complete_json`` — the concrete provider
                (Gemini vs Anthropic) is interchangeable.
"""

import json

from django.db import transaction

from core.ai import anthropic, gemini
from core.services import BaseService

from .models import Option, Question, Quiz

_SCHEMA_HINT = (
    'Return a JSON object:\n{\n  "questions": [\n    {\n'
    '      "type": "multiple_choice|true_false|short_answer|essay|enumeration",\n'
    '      "question_text": "...",\n      "correct_answer": "...",\n'
    '      "options": [{"text": "...", "is_correct": true}],\n      "points": 1\n'
    "    }\n  ]\n}\nOnly return valid JSON."
)


class QuizGenerationService(BaseService):
    name = "quiz_generation"

    # ---- public API ------------------------------------------------------ #
    async def generate_from_document(self, *, user, title, description, time_limit,
                                     total_questions, sections, mime_type, base64_data):
        """Gemini path: build a quiz from an uploaded PDF/text document."""
        sections_desc = "\n".join(
            f"- {s['count']} {s['type']} question(s)" for s in sections
        )
        prompt = (
            f"Generate exactly {total_questions} quiz questions from this document.\n"
            f"Sections required:\n{sections_desc}\n\n{_SCHEMA_HINT}"
        )
        ai_result = await gemini.complete_json(
            prompt, mime_type=mime_type, base64_data=base64_data
        )
        from asgiref.sync import sync_to_async
        return await sync_to_async(self._persist)(
            user=user, title=title, description=description,
            difficulty="medium", time_limit=time_limit, ai_result=ai_result,
        )

    async def generate_from_topic(self, *, user, title, description, difficulty,
                                  time_limit, total_questions, sections):
        """Claude path: build a quiz from a plain-text topic (no upload)."""
        sections_desc = "\n".join(
            f"- {s['count']} {s['type']} question(s)" for s in sections
        )
        prompt = (
            f"Generate exactly {total_questions} quiz questions about this topic.\n"
            f"DIFFICULTY: {difficulty}\nSECTIONS REQUIRED:\n{sections_desc}\n\n"
            f"{_SCHEMA_HINT}"
        )
        ai_result = await gemini.complete_json(prompt)
        from asgiref.sync import sync_to_async
        return await sync_to_async(self._persist)(
            user=user, title=title, description=description,
            difficulty=difficulty, time_limit=time_limit, ai_result=ai_result,
        )

    # ---- ENCAPSULATED persistence --------------------------------------- #
    def _persist(self, *, user, title, description, difficulty, time_limit, ai_result):
        with transaction.atomic():
            quiz = Quiz.objects.create(
                user=user, title=title, description=description,
                difficulty=difficulty, time_limit=time_limit, is_published=False,
            )
            for idx, q in enumerate(ai_result.get("questions", [])):
                question = Question.objects.create(
                    quiz=quiz,
                    type=q.get("type", "multiple_choice"),
                    question_text=q.get("question_text", ""),
                    correct_answer=q.get("correct_answer"),
                    points=q.get("points", 1),
                    order_index=idx,
                )
                for opt in q.get("options", []):
                    Option.objects.create(
                        question=question,
                        text=opt.get("text", ""),
                        is_correct=opt.get("is_correct", False),
                    )
        return quiz
