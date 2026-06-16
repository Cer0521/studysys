"""
quizzes/models.py

Quiz aggregate: Quiz → Question → Option.

OOP — INHERITANCE & ENCAPSULATION
---------------------------------
All three models INHERIT from ``core.models.BaseModel`` (UUID id + timestamps).
Share-code generation and the auto-gradable check are ENCAPSULATED as model
helpers rather than living in the views (as they did in the FastAPI version).
"""

import uuid

from django.conf import settings
from django.db import models

from core.models import BaseModel


class Quiz(BaseModel):
    DIFFICULTY_CHOICES = [
        ("easy", "Easy"),
        ("medium", "Medium"),
        ("hard", "Hard"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="quizzes"
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    subject = models.CharField(max_length=255, blank=True, null=True)
    difficulty = models.CharField(max_length=20, default="medium")
    time_limit = models.PositiveIntegerField(null=True, blank=True)
    is_published = models.BooleanField(default=False)
    share_code = models.CharField(max_length=12, unique=True, blank=True)

    class Meta(BaseModel.Meta):
        verbose_name_plural = "quizzes"

    def __str__(self):
        return self.title

    # OOP — ENCAPSULATION: how a share code is produced is the model's secret.
    @staticmethod
    def generate_share_code() -> str:
        return uuid.uuid4().hex[:8].upper()

    def save(self, *args, **kwargs):
        if not self.share_code:
            self.share_code = self.generate_share_code()
        super().save(*args, **kwargs)


class Question(BaseModel):
    TYPE_CHOICES = [
        ("multiple_choice", "Multiple Choice"),
        ("true_false", "True / False"),
        ("short_answer", "Short Answer"),
        ("essay", "Essay"),
        ("enumeration", "Enumeration"),
    ]
    # Objective types the system can auto-score; essay/enumeration need AI.
    AUTO_GRADABLE = {"multiple_choice", "true_false", "short_answer"}

    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="questions"
    )
    type = models.CharField(max_length=30, choices=TYPE_CHOICES, default="multiple_choice")
    question_text = models.TextField()
    correct_answer = models.TextField(null=True, blank=True)
    correct_answers = models.JSONField(null=True, blank=True)  # for enumeration
    points = models.FloatField(default=1.0)
    order_index = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order_index"]

    def __str__(self):
        return self.question_text[:50]

    # OOP — ENCAPSULATION: the auto-gradable rule belongs with the question.
    @property
    def is_auto_gradable(self) -> bool:
        return self.type in self.AUTO_GRADABLE


class Option(BaseModel):
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name="options"
    )
    text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return self.text[:50]
