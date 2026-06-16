from django.urls import path

from . import views

urlpatterns = [
    path("grading/grade-essay", views.GradeEssayView.as_view()),
    path("grading/grade-enumeration", views.GradeEnumerationView.as_view()),
]
