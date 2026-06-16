"""grading/views.py — AI essay & enumeration grading."""

from asgiref.sync import async_to_sync
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.ai import AIServiceError

from .serializers import EnumerationGradeSerializer, EssayGradeSerializer
from .services import GradingService

_grading = GradingService()


@extend_schema(tags=["Grading"], request=EssayGradeSerializer)
class GradeEssayView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = EssayGradeSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        try:
            result = async_to_sync(_grading.grade_essay)(
                question=v["question"],
                correct_answer=v.get("correct_answer") or "",
                student_answer=v["student_answer"],
                max_points=v["max_points"],
            )
        except AIServiceError as exc:
            return Response({"message": str(exc)}, status=500)
        return Response(result)


@extend_schema(tags=["Grading"], request=EnumerationGradeSerializer)
class GradeEnumerationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = EnumerationGradeSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        try:
            result = async_to_sync(_grading.grade_enumeration)(
                question=v["question"],
                correct_answers=v["correct_answers"],
                student_answers=v["student_answers"],
                max_points=v["max_points"],
            )
        except AIServiceError as exc:
            return Response({"message": str(exc)}, status=500)
        return Response(result)
