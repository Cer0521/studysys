"""
quizzes/views.py

QuizViewSet — owner-scoped CRUD + AI generation + question mgmt + analytics.

OOP — INHERITANCE & POLYMORPHISM
--------------------------------
``QuizViewSet`` INHERITS ``core.views.OwnedModelViewSet`` (which already scopes
queries to the current user). It OVERRIDES list/retrieve/create-style handlers
to preserve the original ``{"quiz": ...}`` response envelopes — overriding a
parent method is polymorphism. AI generation is delegated to a SERVICE object,
keeping the view thin.
"""

import base64
import json

from asgiref.sync import async_to_sync
from django.db.models import Count
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsTeacher, IsVerified
from core.views import OwnedModelViewSet

from .models import Option, Question, Quiz
from .serializers import (
    ManualQuizSerializer,
    PublicQuestionSerializer,
    QuestionSerializer,
    QuizListSerializer,
    QuizSerializer,
    TopicQuizSerializer,
)
from .services import QuizGenerationService

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB
_generation = QuizGenerationService()


@extend_schema(tags=["Quizzes"])
class QuizViewSet(OwnedModelViewSet):
    queryset = Quiz.objects.all()
    serializer_class = QuizSerializer

    # Teacher role required for writes; verified user may read.
    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsVerified()]
        return [IsTeacher()]

    # ---- list: wrap + annotate counts (POLYMORPHIC override) ------------- #
    def list(self, request, *args, **kwargs):
        qs = self.get_queryset().annotate(
            total_questions=Count("questions", distinct=True),
            attempt_count=Count("attempts", distinct=True),
        )
        data = QuizListSerializer(qs, many=True).data
        return Response({"quizzes": data})

    def retrieve(self, request, *args, **kwargs):
        quiz = self.get_object()
        return Response({"quiz": QuizSerializer(quiz).data})

    def partial_update(self, request, *args, **kwargs):
        quiz = self.get_object()
        ser = QuizSerializer(quiz, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response({"quiz": ser.data})

    def destroy(self, request, *args, **kwargs):
        self.get_object().delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    # ---- AI generation from an uploaded document (Gemini) ---------------- #
    @action(detail=False, methods=["post"], parser_classes=[MultiPartParser, FormParser])
    def generate(self, request):
        title = request.data.get("title")
        document = request.FILES.get("document")
        if not title or not document:
            raise ValidationError({"errors": {"document": ["title and document are required."]}})
        if document.content_type not in ("application/pdf", "text/plain"):
            raise ValidationError({"errors": {"document": ["Document must be a PDF or text file."]}})

        file_bytes = document.read()
        if len(file_bytes) > MAX_FILE_SIZE:
            raise ValidationError({"errors": {"document": ["Document must be smaller than 5 MB."]}})

        total_questions = int(request.data.get("total_questions", 0))
        try:
            sections = json.loads(request.data.get("sections", "[]"))
        except json.JSONDecodeError:
            raise ValidationError({"errors": {"sections": ["Invalid sections format."]}})

        self._check_section_total(sections, total_questions)
        self._enforce_quiz_limit(request.user)

        from core.ai import AIServiceError
        try:
            quiz = async_to_sync(_generation.generate_from_document)(
                user=request.user,
                title=title,
                description=request.data.get("description"),
                time_limit=request.data.get("time_limit") or None,
                total_questions=total_questions,
                sections=sections,
                mime_type=document.content_type,
                base64_data=base64.b64encode(file_bytes).decode(),
            )
        except AIServiceError as exc:
            return Response({"message": str(exc)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        request.user.subscription.increment_usage()
        return Response(
            {"quiz": QuizSerializer(quiz).data, "message": "Quiz generated successfully."},
            status=status.HTTP_201_CREATED,
        )

    # ---- AI generation from a topic (Claude) ----------------------------- #
    @action(detail=False, methods=["post"], url_path="generate-topic")
    def generate_topic(self, request):
        ser = TopicQuizSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        self._check_section_total(v["sections"], v["total_questions"])
        self._enforce_quiz_limit(request.user)

        from core.ai import AIServiceError
        try:
            quiz = async_to_sync(_generation.generate_from_topic)(
                user=request.user,
                title=v["title"],
                description=v.get("description"),
                difficulty=v.get("difficulty", "medium"),
                time_limit=v.get("time_limit"),
                total_questions=v["total_questions"],
                sections=v["sections"],
            )
        except AIServiceError as exc:
            return Response({"message": str(exc)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        request.user.subscription.increment_usage()
        return Response(
            {"quiz": QuizSerializer(quiz).data, "message": "Quiz generated successfully."},
            status=status.HTTP_201_CREATED,
        )

    # ---- manual creation ------------------------------------------------- #
    @action(detail=False, methods=["post"])
    def manual(self, request):
        ser = ManualQuizSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        quiz = Quiz.objects.create(
            user=request.user,
            title=v["title"],
            description=v.get("description"),
            subject=v.get("subject"),
            difficulty=v.get("difficulty", "medium"),
            time_limit=v.get("time_limit"),
        )
        for idx, q in enumerate(v.get("questions", [])):
            self._create_question(quiz, q, default_order=idx)
        return Response({"quiz": QuizSerializer(quiz).data}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        quiz = self.get_object()
        quiz.is_published = True
        quiz.save(update_fields=["is_published", "updated_at"])
        return Response({"quiz": QuizSerializer(quiz).data})

    @action(detail=True, methods=["get"])
    def analytics(self, request, pk=None):
        quiz = self.get_object()
        scores = list(
            quiz.attempts.filter(is_submitted=True).values_list("score", flat=True)
        )
        scores = [s or 0 for s in scores]
        avg = round(sum(scores) / len(scores), 1) if scores else 0
        return Response(
            {"total_attempts": len(scores), "average_score": avg, "scores": scores}
        )

    # ---- nested question management ------------------------------------- #
    @action(detail=True, methods=["post"], url_path="questions")
    def add_question(self, request, pk=None):
        quiz = self.get_object()
        question = self._create_question(quiz, request.data, default_order=0)
        return Response(
            {"question": QuestionSerializer(question).data},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["put", "delete"], url_path=r"questions/(?P<question_id>[^/.]+)")
    def modify_question(self, request, pk=None, question_id=None):
        quiz = self.get_object()
        question = quiz.questions.filter(id=question_id).first()
        if not question:
            return Response({"message": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        if request.method == "DELETE":
            question.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        data = request.data
        for field in ("type", "question_text", "correct_answer", "points", "order_index"):
            if data.get(field) is not None:
                setattr(question, field, data[field])
        if data.get("correct_answers") is not None:
            question.correct_answers = data["correct_answers"]
        question.save()
        if data.get("options") is not None:
            question.options.all().delete()
            for opt in data["options"]:
                Option.objects.create(
                    question=question,
                    text=opt.get("text", ""),
                    is_correct=opt.get("is_correct", False),
                )
        return Response({"question": QuestionSerializer(question).data})

    # ---- ENCAPSULATED private helpers ----------------------------------- #
    @staticmethod
    def _check_section_total(sections, total_questions):
        total = sum(int(s["count"]) for s in sections)
        if total != int(total_questions):
            raise ValidationError(
                {"errors": {"sections": [
                    f"Sections total ({total}) must equal Total Questions ({total_questions})."
                ]}}
            )

    @staticmethod
    def _enforce_quiz_limit(user):
        sub = getattr(user, "subscription", None)
        if sub and not sub.can_create_quiz():
            raise ValidationError(
                {"message": "Free tier limit reached. Upgrade to Premium for unlimited quizzes.",
                 "code": "SUBSCRIPTION_LIMIT"}
            )

    @staticmethod
    def _create_question(quiz, q, default_order=0):
        question = Question.objects.create(
            quiz=quiz,
            type=q.get("type", "multiple_choice"),
            question_text=q.get("question_text", ""),
            correct_answer=q.get("correct_answer"),
            correct_answers=q.get("correct_answers"),
            points=q.get("points", 1),
            order_index=q.get("order_index", default_order),
        )
        for opt in q.get("options", []) or []:
            Option.objects.create(
                question=question,
                text=opt.get("text", ""),
                is_correct=opt.get("is_correct", False),
            )
        return question


@extend_schema(tags=["Quizzes"])
class PublicQuizByShareCodeView(APIView):
    """GET /api/quiz/share/{code} — published quiz with answers stripped."""

    permission_classes = [AllowAny]

    def get(self, request, code):
        quiz = Quiz.objects.filter(share_code=code, is_published=True).first()
        if not quiz:
            return Response({"message": "Quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        data = QuizSerializer(quiz).data
        data["questions"] = PublicQuestionSerializer(
            quiz.questions.all(), many=True
        ).data
        return Response({"quiz": data})
