"""
subscriptions/models.py

Subscription model + usage rules.

OOP — ENCAPSULATION
-------------------
Tier limits, the "can this user create another quiz?" rule, usage counting and
upgrading are all implemented as METHODS ON THE MODEL. Callers (views, services)
ask the object questions — ``sub.can_create_quiz()`` — instead of poking at raw
fields. The business rules are encapsulated with the data they govern.
"""

from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from core.models import TimeStampedModel


class Subscription(TimeStampedModel):
    """A user's plan + current-period usage (the old `subscriptions` table)."""

    TIER_FREE = "free"
    TIER_PREMIUM = "premium"
    TIER_CHOICES = [(TIER_FREE, "Free"), (TIER_PREMIUM, "Premium")]

    FREE_QUIZ_LIMIT = 5  # encapsulated constant — single source of truth

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="subscription",
    )
    tier = models.CharField(max_length=20, choices=TIER_CHOICES, default=TIER_FREE)
    quiz_count_this_period = models.PositiveIntegerField(default=0)
    period_start = models.DateTimeField(default=timezone.now)
    period_end = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.email} ({self.tier})"

    # ---- ENCAPSULATED business rules ------------------------------------- #
    @property
    def quiz_limit(self):
        """None means unlimited (premium)."""
        return self.FREE_QUIZ_LIMIT if self.tier == self.TIER_FREE else None

    def can_create_quiz(self) -> bool:
        limit = self.quiz_limit
        return limit is None or self.quiz_count_this_period < limit

    def increment_usage(self) -> None:
        """Count one more generated quiz toward the period (free tier only)."""
        if self.tier == self.TIER_FREE:
            self.quiz_count_this_period += 1
            self.save(update_fields=["quiz_count_this_period", "updated_at"])

    def upgrade(self) -> None:
        """Move the user onto the premium tier for a fresh 30-day period."""
        now = timezone.now()
        self.tier = self.TIER_PREMIUM
        self.period_start = now
        self.period_end = now + timedelta(days=30)
        self.save(update_fields=["tier", "period_start", "period_end", "updated_at"])
