"""
flashcards/views.py — AI-generated and manual flashcard sets.

FlashcardSetViewSet INHERITS core.views.OwnedModelViewSet (owner scoping) and
overrides response envelopes (POLYMORPHISM). AI generation is delegated to
FlashcardGenerationService.
"""

from asgiref.sync import async_to_sync
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from core.ai import AIServiceError
from core.permissions import IsVerified
from core.views import OwnedModelViewSet

from .models import Flashcard, FlashcardSet
from .serializers import (
    CreateFlashcardSetSerializer,
    FlashcardSetSerializer,
    GenerateFlashcardsSerializer,
)
from .services import FlashcardGenerationService

_generation = FlashcardGenerationService()


@extend_schema(tags=["Flashcards"])
class FlashcardSetViewSet(OwnedModelViewSet):
    queryset = FlashcardSet.objects.all()
    serializer_class = FlashcardSetSerializer
    permission_classes = [IsVerified]

    def list(self, request, *args, **kwargs):
        sets = self.get_queryset()
        return Response({"flashcard_sets": FlashcardSetSerializer(sets, many=True).data})

    def retrieve(self, request, *args, **kwargs):
        fset = self.get_object()
        return Response({"flashcard_set": FlashcardSetSerializer(fset).data})

    def destroy(self, request, *args, **kwargs):
        self.get_object().delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    # POST /flashcard-sets  — manual creation
    def create(self, request, *args, **kwargs):
        ser = CreateFlashcardSetSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        fset = FlashcardSet.objects.create(
            user=request.user, title=v["title"],
            subject=v.get("subject"), description=v.get("description"),
        )
        for idx, card in enumerate(v.get("flashcards", [])):
            Flashcard.objects.create(
                flashcard_set=fset, term=card["term"], definition=card["definition"],
                hint=card.get("hint"),
                order_index=card.get("order_index") if card.get("order_index") is not None else idx,
            )
        return Response(
            {"flashcard_set": FlashcardSetSerializer(fset).data},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["post"])
    def generate(self, request):
        ser = GenerateFlashcardsSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        try:
            fset = async_to_sync(_generation.generate)(
                user=request.user, topic=v["topic"], count=v["count"],
                subject=v.get("subject"), title=v.get("title"),
            )
        except AIServiceError as exc:
            return Response({"message": str(exc)}, status=500)
        data = FlashcardSetSerializer(fset).data
        return Response(
            {"flashcard_set": data, "message": f"Generated {fset.card_count} flashcards successfully."},
            status=status.HTTP_201_CREATED,
        )
