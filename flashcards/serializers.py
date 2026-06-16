"""flashcards/serializers.py"""

from rest_framework import serializers

from .models import Flashcard, FlashcardSet


class FlashcardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Flashcard
        fields = ["id", "term", "definition", "hint", "order_index"]


class FlashcardSetSerializer(serializers.ModelSerializer):
    flashcards = FlashcardSerializer(many=True, read_only=True)
    card_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = FlashcardSet
        fields = [
            "id", "title", "subject", "description", "created_at",
            "card_count", "flashcards",
        ]


class GenerateFlashcardsSerializer(serializers.Serializer):
    topic = serializers.CharField()
    count = serializers.IntegerField(min_value=1, max_value=50, default=10)
    subject = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    title = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class CreateFlashcardSetSerializer(serializers.Serializer):
    title = serializers.CharField()
    subject = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    flashcards = FlashcardSerializer(many=True, required=False, default=list)
