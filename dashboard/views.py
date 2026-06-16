"""dashboard/views.py — aggregated teacher statistics."""

from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from attempts.models import QuizAttempt
from core.permissions import IsTeacher
from quizzes.models import Quiz
from subscriptions.serializers import SubscriptionSerializer


@extend_schema(tags=["Dashboard"])
class StatsView(APIView):
    permission_classes = [IsTeacher]

    def get(self, request):
        quizzes = Quiz.objects.filter(user=request.user)
        total_quizzes = quizzes.count()
        attempts = QuizAttempt.objects.filter(
            quiz__in=quizzes, is_submitted=True
        )
        total_attempts = attempts.count()
        scores = [a or 0 for a in attempts.values_list("score", flat=True)]
        avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
        sub = getattr(request.user, "subscription", None)
        return Response(
            {
                "total_quizzes": total_quizzes,
                "total_attempts": total_attempts,
                "average_score": avg_score,
                "subscription": SubscriptionSerializer(sub).data if sub else
                {"tier": "free", "quiz_count_this_period": 0},
            }
        )
