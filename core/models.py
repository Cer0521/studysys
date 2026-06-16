"""
core/models.py

Foundational abstract models reused across every app.

OOP — ABSTRACTION & INHERITANCE
-------------------------------
The classes below are declared with ``class Meta: abstract = True``. Django
never creates a database table for them; they exist purely to be *inherited*.
They define a shared shape (a UUID primary key, created/updated timestamps)
without committing to any concrete table — this is ABSTRACTION.

Every concrete model in the project (Quiz, Question, FlashcardSet, ...) then
INHERITS from these bases instead of redeclaring the same fields, which is
textbook INHERITANCE used to eliminate duplication.
"""

import uuid

from django.db import models


# OOP — ABSTRACTION: an abstract identity contract. Subclasses gain a
# globally-unique, non-guessable primary key without re-implementing it.
class UUIDModel(models.Model):
    """Abstract base that gives every subclass a UUID primary key."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True  # no table is created for this class itself


# OOP — ABSTRACTION + INHERITANCE: a timestamp mixin shared by all records.
class TimeStampedModel(models.Model):
    """Abstract base adding self-managing created/updated timestamps."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


# OOP — INHERITANCE (mixin composition): the common base most domain models
# use. It combines the two abstract bases into a single reusable parent.
class BaseModel(UUIDModel, TimeStampedModel):
    """Concrete-ready abstract base: UUID id + timestamps."""

    class Meta:
        abstract = True
        ordering = ["-created_at"]
