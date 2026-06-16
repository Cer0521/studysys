from django.urls import path

from . import views

urlpatterns = [
    path("subscription", views.SubscriptionView.as_view()),
    path("subscription/upgrade", views.UpgradeView.as_view()),
    path("subscription/referral", views.ReferralView.as_view()),
    path("subscription/referral-stats", views.ReferralStatsView.as_view()),
    path("subscription/limits", views.LimitsView.as_view()),
]
