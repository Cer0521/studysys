"""
accounts/signals.py

OOP — ENCAPSULATION: the rule "every new user automatically gets a Profile and
a free Subscription" is encapsulated in one signal handler, so no view ever
has to remember to create those rows. (Uses apps.get_model to avoid a circular
import with the subscriptions app.)
"""

from django.apps import apps
from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def bootstrap_user(sender, instance, created, **kwargs):
    if not created:
        return
    Profile = apps.get_model("accounts", "Profile")
    Subscription = apps.get_model("subscriptions", "Subscription")
    Profile.objects.get_or_create(
        user=instance, defaults={"full_name": instance.name}
    )
    Subscription.objects.get_or_create(user=instance)
