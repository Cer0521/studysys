"""Aggregated /api/* routes. Order: specific app routes, then router routes."""

from django.urls import include, path

from core.views import api_info, health

urlpatterns = [
    path("", api_info),                       # GET /api
    path("health", health),                   # GET /api/health
    path("", include("accounts.urls")),
    path("", include("subscriptions.urls")),
    path("", include("grading.urls")),
    path("", include("dashboard.urls")),
    path("", include("attempts.urls")),       # quizzes/<id>/attempt etc.
    path("", include("quizzes.urls")),
    path("", include("flashcards.urls")),
]
