"""subscriptions/serializers.py"""

from rest_framework import serializers

from .models import Subscription


class SubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subscription
        fields = [
            "user", "tier", "quiz_count_this_period",
            "period_start", "period_end", "created_at",
        ]
        read_only_fields = fields


class UpgradeSerializer(serializers.Serializer):
    plan = serializers.CharField(required=False, default="premium")
    payment_token = serializers.CharField(required=False, allow_blank=True, default="")


class ReferralSerializer(serializers.Serializer):
    code = serializers.CharField()
