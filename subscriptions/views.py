"""subscriptions/views.py — tiers, upgrade, referrals, limits."""

from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Profile, User

from .models import Subscription
from .serializers import ReferralSerializer, SubscriptionSerializer, UpgradeSerializer


@extend_schema(tags=["Subscription"])
class SubscriptionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sub = Subscription.objects.filter(user=request.user).first()
        if not sub:
            return Response({"message": "Subscription not found."}, status=404)
        return Response({"subscription": SubscriptionSerializer(sub).data})


@extend_schema(tags=["Subscription"], request=UpgradeSerializer)
class UpgradeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        UpgradeSerializer(data=request.data).is_valid(raise_exception=True)
        sub = request.user.subscription
        sub.upgrade()  # ENCAPSULATED business rule on the model
        return Response(
            {"subscription": SubscriptionSerializer(sub).data, "message": "Upgraded to Premium."}
        )


@extend_schema(tags=["Subscription"], request=ReferralSerializer)
class ReferralView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = ReferralSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        referrer = Profile.objects.filter(referral_code=ser.validated_data["code"]).first()
        if not referrer:
            return Response({"message": "Invalid referral code."}, status=404)
        return Response({"message": "Referral applied successfully."})


@extend_schema(tags=["Subscription"])
class ReferralStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # `referrals` = profiles whose `referred_by` points at this user.
        count = request.user.referrals.count()
        return Response({"referral_count": count})


@extend_schema(tags=["Subscription"])
class LimitsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sub = request.user.subscription
        return Response(
            {
                "tier": sub.tier,
                "used": sub.quiz_count_this_period,
                "limit": sub.quiz_limit,
                "can_create": sub.can_create_quiz(),
            }
        )
