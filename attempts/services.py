"""
attempts/services.py

ScoringService — turns a set of submitted answers into a percentage score.

OOP — INHERITANCE, ENCAPSULATION & POLYMORPHISM
-----------------------------------------------
* INHERITANCE : ScoringService IS-A core.services.BaseService.
* ENCAPSULATION: the whole scoring algorithm is hidden behind one public
                method, ``score(quiz, answers)``.
* POLYMORPHISM: it delegates each question to ``grader_for(question).grade(...)``
                — the grader subclass decides how to score, not this service.
"""

from core.services import BaseService
from quizzes.models import Question

from .graders import grader_for


class ScoringService(BaseService):
    name = "scoring"

    def score(self, quiz, answers: dict) -> float:
        """Return a 0–100 percentage for the given answers on a quiz."""
        questions = list(
            Question.objects.filter(quiz=quiz).prefetch_related("options")
        )
        # Only auto-gradable questions count toward the denominator so that
        # ungraded essays/enumerations don't deflate the displayed score.
        gradeable = [q for q in questions if q.is_auto_gradable]
        total_points = sum(q.points for q in gradeable)
        if total_points <= 0:
            return 0.0

        earned = 0.0
        for q in questions:
            answer = answers.get(str(q.id))
            if answer is None:
                continue
            # POLYMORPHIC dispatch — no if/elif ladder on question type.
            earned += grader_for(q).grade(q, answer)

        return round((earned / total_points) * 100, 1)
