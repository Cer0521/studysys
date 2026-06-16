from django.contrib import admin

from .models import QuizAttempt


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ["__str__", "quiz", "is_guest", "is_submitted", "score", "submitted_at"]
    list_filter = ["is_guest", "is_submitted"]
    search_fields = ["quiz__title", "user__email", "guest_email"]
