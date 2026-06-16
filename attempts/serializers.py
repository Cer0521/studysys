"""attempts/serializers.py"""

from rest_framework import serializers

from .models import QuizAttempt


class QuizAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuizAttempt
        fields = [
            "id", "quiz", "user", "guest_name", "guest_email", "is_guest",
            "is_submitted", "answers", "score", "submitted_at", "created_at",
        ]
        read_only_fields = fields


class AnswersSerializer(serializers.Serializer):
    answers = serializers.DictField()


class GuestStartSerializer(serializers.Serializer):
    quiz_id = serializers.UUIDField()
    guest_name = serializers.CharField(required=False, default="Guest")
    guest_email = serializers.EmailField(required=False, allow_null=True)
