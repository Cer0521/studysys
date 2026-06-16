"""
flashcards/models.py

FlashcardSet → Flashcard (the old `flashcard_sets` / `flashcards` tables).

OOP — INHERITANCE: both inherit BaseModel for UUID id + timestamps.
"""

from django.conf import settings
from django.db import models

from core.models import BaseModel


class FlashcardSet(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="flashcard_sets"
    )
    title = models.CharField(max_length=255)
    subject = models.CharField(max_length=255, null=True, blank=True)
    description = models.TextField(null=True, blank=True)

    def __str__(self):
        return self.title

    # OOP — ENCAPSULATION: derived count exposed as a property.
    @property
    def card_count(self) -> int:
        return self.flashcards.count()


class Flashcard(BaseModel):
    flashcard_set = models.ForeignKey(
        FlashcardSet, on_delete=models.CASCADE, related_name="flashcards"
    )
    term = models.CharField(max_length=500)
    definition = models.TextField()
    hint = models.TextField(null=True, blank=True)
    order_index = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order_index"]

    def __str__(self):
        return self.term[:50]
