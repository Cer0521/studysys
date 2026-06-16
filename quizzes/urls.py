from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter(trailing_slash=False)
router.register("quizzes", views.QuizViewSet, basename="quiz")

urlpatterns = [
    path("quiz/share/<str:code>", views.PublicQuizByShareCodeView.as_view()),
] + router.urls
