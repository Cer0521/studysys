from django.urls import path

from . import views

urlpatterns = [
    # Authenticated taking
    path("quizzes/<uuid:quiz_id>/attempt", views.StartOrResumeView.as_view()),
    path("attempts/history", views.HistoryView.as_view()),
    path("attempts/<uuid:attempt_id>/answers", views.SaveAnswersView.as_view()),
    path("attempts/<uuid:attempt_id>/submit", views.SubmitView.as_view()),
    path("attempts/<uuid:attempt_id>/result", views.ResultView.as_view()),
    # Guest taking
    path("quiz/guest/start", views.GuestStartView.as_view()),
    path("quiz/guest/attempts/<uuid:attempt_id>/answers", views.GuestSaveAnswersView.as_view()),
    path("quiz/guest/attempts/<uuid:attempt_id>/submit", views.GuestSubmitView.as_view()),
    path("quiz/guest/attempts/<uuid:attempt_id>/result", views.GuestResultView.as_view()),
]
