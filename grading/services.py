"""
grading/services.py — GradingService (IS-A BaseService).

OOP — ENCAPSULATION of the essay/enumeration grading prompts + AI calls.
POLYMORPHISM: delegates to the shared GeminiService via its common interface.
"""

import json

from core.ai import gemini
from core.services import BaseService


class GradingService(BaseService):
    name = "grading"

    async def grade_essay(self, *, question, correct_answer, student_answer, max_points):
        prompt = (
            "You are an expert educator grading a student essay.\n\n"
            f"QUESTION:\n{question}\n\n"
            f"GRADING CRITERIA:\n{correct_answer or 'Judge accuracy, completeness, clarity.'}\n\n"
            f"STUDENT ANSWER:\n{student_answer}\n\nMAXIMUM POINTS: {max_points}\n\n"
            'Return JSON: {"score": <0..max>, "feedback": "<text>"}'
        )
        return await gemini.complete_json(prompt, temperature=0.3)

    async def grade_enumeration(self, *, question, correct_answers, student_answers, max_points):
        prompt = (
            "You are an expert educator grading an enumeration answer.\n\n"
            f"QUESTION:\n{question}\n\n"
            f"CORRECT ANSWERS:\n{json.dumps(correct_answers)}\n\n"
            f"STUDENT ANSWERS:\n{json.dumps(student_answers)}\n\n"
            f"MAXIMUM POINTS: {max_points}\nAward partial credit per correct item.\n"
            'Return JSON: {"score": <0..max>, "feedback": "<text>", "matched": <int>}'
        )
        return await gemini.complete_json(prompt, temperature=0.2)
