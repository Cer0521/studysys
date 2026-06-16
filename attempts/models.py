"""
attempts/models.py

QuizAttempt — both authenticated and guest attempts (the old `quiz_attempts`).

OOP — INHERITANCE: inherits BaseModel. ENCAPSULATION: the `mark_submitted`
helper bundles the "save answers + score + timestamp + flag" transition.
"""

from django.conf import settings
from django.db import models
from django.utils import timezone

from core.models import BaseModel
from quizzes.models import Quiz


class QuizAttempt(BaseModel):
    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="attempts"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="attempts",
        null=True,
        blank=True,
    )
    guest_name = models.CharField(max_length=255, null=True, blank=True)
    guest_email = models.EmailField(null=True, blank=True)
    is_guest = models.BooleanField(default=False)
    is_submitted = models.BooleanField(default=False)
    answers = models.JSONField(default=dict, blank=True)
    score = models.FloatField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        who = self.user.email if self.user else (self.guest_name or "guest")
        return f"Attempt<{who} · {self.quiz.title}>"

    # OOP — ENCAPSULATION: the submission state transition lives on the model.
    def mark_submitted(self, answers: dict, score: float) -> None:
        self.answers = answers
        self.score = score
        self.is_submitted = True
        self.submitted_at = timezone.now()
        self.save(
            update_fields=["answers", "score", "is_submitted", "submitted_at", "updated_at"]
        )
