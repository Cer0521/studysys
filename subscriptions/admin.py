from django.contrib import admin

from .models import Subscription


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ["user", "tier", "quiz_count_this_period", "period_end"]
    list_filter = ["tier"]
    search_fields = ["user__email"]
