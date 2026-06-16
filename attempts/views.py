"""
attempts/views.py — guest & authenticated quiz taking, scoring, history.

Uses ScoringService (which dispatches to polymorphic graders) so the view never
contains an if/elif ladder on question type.
"""

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsVerified
from quizzes.models import Quiz
from quizzes.serializers import PublicQuestionSerializer, QuizSerializer

from .models import QuizAttempt
from .serializers import AnswersSerializer, GuestStartSerializer, QuizAttemptSerializer
from .services import ScoringService

_scoring = ScoringService()


def _public_questions(quiz):
    return PublicQuestionSerializer(quiz.questions.all(), many=True).data


# ── Authenticated ─────────────────────────────────────────────────────────────
@extend_schema(tags=["Attempts"], responses=QuizAttemptSerializer)
class StartOrResumeView(APIView):
    permission_classes = [IsVerified]

    def get(self, request, quiz_id):
        quiz = Quiz.objects.filter(id=quiz_id, is_published=True).first()
        if not quiz:
            return Response({"message": "Quiz not found."}, status=404)
        attempt = (
            QuizAttempt.objects.filter(
                quiz=quiz, user=request.user, is_submitted=False
            ).order_by("-created_at").first()
        )
        if not attempt:
            attempt = QuizAttempt.objects.create(
                quiz=quiz, user=request.user, is_guest=False, answers={}
            )
        return Response(
            {
                "attempt": QuizAttemptSerializer(attempt).data,
                "quiz": QuizSerializer(quiz).data,
                "questions": _public_questions(quiz),
            }
        )


@extend_schema(tags=["Attempts"], request=AnswersSerializer)
class SaveAnswersView(APIView):
    permission_classes = [IsVerified]

    def put(self, request, attempt_id):
        attempt = QuizAttempt.objects.filter(id=attempt_id, user=request.user).first()
        if not attempt:
            return Response({"message": "Not found."}, status=404)
        ser = AnswersSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        attempt.answers = ser.validated_data["answers"]
        attempt.save(update_fields=["answers", "updated_at"])
        return Response({"message": "Answers saved."})


@extend_schema(tags=["Attempts"], request=AnswersSerializer)
class SubmitView(APIView):
    permission_classes = [IsVerified]

    def post(self, request, attempt_id):
        attempt = QuizAttempt.objects.filter(id=attempt_id, user=request.user).first()
        if not attempt:
            return Response({"message": "Not found."}, status=404)
        ser = AnswersSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        answers = ser.validated_data["answers"]
        score = _scoring.score(attempt.quiz, answers)
        attempt.mark_submitted(answers, score)
        return Response({"message": "Submitted.", "score": score})


@extend_schema(tags=["Attempts"], responses=QuizAttemptSerializer)
class HistoryView(APIView):
    permission_classes = [IsVerified]

    def get(self, request):
        attempts = (
            QuizAttempt.objects.filter(user=request.user, is_submitted=True)
            .select_related("quiz")
            .order_by("-submitted_at")
        )
        data = []
        for a in attempts:
            row = QuizAttemptSerializer(a).data
            row["quiz"] = {"title": a.quiz.title, "subject": a.quiz.subject}
            data.append(row)
        return Response({"attempts": data})


@extend_schema(tags=["Attempts"], responses=QuizAttemptSerializer)
class ResultView(APIView):
    permission_classes = [IsVerified]

    def get(self, request, attempt_id):
        attempt = QuizAttempt.objects.filter(id=attempt_id, user=request.user).first()
        if not attempt:
            return Response({"message": "Not found."}, status=404)
        return Response({"attempt": QuizAttemptSerializer(attempt).data})


# ── Guest (no auth) ─────────────────────────────────────────────────────────
@extend_schema(tags=["Attempts"], request=GuestStartSerializer)
class GuestStartView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = GuestStartSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        quiz = Quiz.objects.filter(id=v["quiz_id"], is_published=True).first()
        if not quiz:
            return Response({"message": "Quiz not found."}, status=404)
        attempt = QuizAttempt.objects.create(
            quiz=quiz, guest_name=v.get("guest_name", "Guest"),
            guest_email=v.get("guest_email"), is_guest=True, answers={},
        )
        return Response(
            {
                "attempt": QuizAttemptSerializer(attempt).data,
                "quiz": QuizSerializer(quiz).data,
                "questions": _public_questions(quiz),
            },
            status=status.HTTP_201_CREATED,
        )


@extend_schema(tags=["Attempts"], request=AnswersSerializer)
class GuestSaveAnswersView(APIView):
    permission_classes = [AllowAny]

    def put(self, request, attempt_id):
        attempt = QuizAttempt.objects.filter(id=attempt_id, is_guest=True).first()
        if not attempt:
            return Response({"message": "Attempt not found."}, status=404)
        ser = AnswersSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        attempt.answers = ser.validated_data["answers"]
        attempt.save(update_fields=["answers", "updated_at"])
        return Response({"message": "Answers saved."})


@extend_schema(tags=["Attempts"], request=AnswersSerializer)
class GuestSubmitView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, attempt_id):
        attempt = QuizAttempt.objects.filter(id=attempt_id, is_guest=True).first()
        if not attempt:
            return Response({"message": "Attempt not found."}, status=404)
        ser = AnswersSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        answers = ser.validated_data["answers"]
        score = _scoring.score(attempt.quiz, answers)
        attempt.mark_submitted(answers, score)
        return Response({"message": "Submitted.", "score": score})


@extend_schema(tags=["Attempts"], responses=QuizAttemptSerializer)
class GuestResultView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, attempt_id):
        attempt = QuizAttempt.objects.filter(id=attempt_id, is_guest=True).first()
        if not attempt:
            return Response({"message": "Not found."}, status=404)
        return Response({"attempt": QuizAttemptSerializer(attempt).data})
