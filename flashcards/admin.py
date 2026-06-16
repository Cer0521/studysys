from django.contrib import admin

from .models import Flashcard, FlashcardSet


class FlashcardInline(admin.TabularInline):
    model = Flashcard
    extra = 0


@admin.register(FlashcardSet)
class FlashcardSetAdmin(admin.ModelAdmin):
    list_display = ["title", "user", "subject", "card_count", "created_at"]
    search_fields = ["title", "user__email"]
    inlines = [FlashcardInline]
