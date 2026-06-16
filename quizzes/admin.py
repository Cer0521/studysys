from django.contrib import admin

from .models import Option, Question, Quiz


class OptionInline(admin.TabularInline):
    model = Option
    extra = 0


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 0
    show_change_link = True


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ["title", "user", "difficulty", "is_published", "share_code", "created_at"]
    list_filter = ["is_published", "difficulty"]
    search_fields = ["title", "share_code", "user__email"]
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ["question_text", "quiz", "type", "points", "order_index"]
    list_filter = ["type"]
    inlines = [OptionInline]
