"""grading/serializers.py"""

from rest_framework import serializers


class EssayGradeSerializer(serializers.Serializer):
    question = serializers.CharField()
    correct_answer = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    student_answer = serializers.CharField()
    max_points = serializers.FloatField(default=1.0)


class EnumerationGradeSerializer(serializers.Serializer):
    question = serializers.CharField()
    correct_answers = serializers.ListField(child=serializers.CharField(), default=list)
    student_answers = serializers.ListField(child=serializers.CharField())
    max_points = serializers.FloatField(default=1.0)
