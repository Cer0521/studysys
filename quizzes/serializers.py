"""quizzes/serializers.py — Quiz aggregate (de)serialization."""

from rest_framework import serializers

from .models import Option, Question, Quiz


class OptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Option
        fields = ["id", "text", "is_correct"]


class PublicOptionSerializer(serializers.ModelSerializer):
    """Option without the `is_correct` flag — for quiz-takers."""

    class Meta:
        model = Option
        fields = ["id", "text"]


class QuestionSerializer(serializers.ModelSerializer):
    options = OptionSerializer(many=True, required=False)

    class Meta:
        model = Question
        fields = [
            "id", "type", "question_text", "correct_answer", "correct_answers",
            "points", "order_index", "options",
        ]


# Inheritance: a "safe" question serializer that strips answer keys for takers.
class PublicQuestionSerializer(QuestionSerializer):
    options = PublicOptionSerializer(many=True, required=False)

    class Meta(QuestionSerializer.Meta):
        fields = ["id", "type", "question_text", "points", "order_index", "options"]


class QuizSerializer(serializers.ModelSerializer):
    questions = QuestionSerializer(many=True, read_only=True)

    class Meta:
        model = Quiz
        fields = [
            "id", "title", "description", "subject", "difficulty", "time_limit",
            "is_published", "share_code", "created_at", "questions",
        ]
        read_only_fields = ["id", "share_code", "created_at"]


class QuizListSerializer(serializers.ModelSerializer):
    total_questions = serializers.IntegerField(read_only=True)
    attempt_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Quiz
        fields = [
            "id", "title", "description", "subject", "difficulty", "is_published",
            "time_limit", "share_code", "created_at", "total_questions", "attempt_count",
        ]


# ---- request payloads (not tied to a model) ----------------------------- #
class SectionSerializer(serializers.Serializer):
    type = serializers.CharField()
    count = serializers.IntegerField(min_value=1)


class ManualQuizSerializer(serializers.Serializer):
    title = serializers.CharField()
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    subject = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    difficulty = serializers.CharField(required=False, default="medium")
    time_limit = serializers.IntegerField(required=False, allow_null=True)
    questions = serializers.ListField(child=serializers.DictField(), required=False, default=list)


class TopicQuizSerializer(serializers.Serializer):
    title = serializers.CharField()
    topic = serializers.CharField()
    total_questions = serializers.IntegerField(min_value=1)
    sections = SectionSerializer(many=True)
    difficulty = serializers.CharField(required=False, default="medium")
    time_limit = serializers.IntegerField(required=False, allow_null=True)
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
