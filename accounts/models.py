"""
accounts/models.py

User + Profile models.

OOP — INHERITANCE & ENCAPSULATION
---------------------------------
* INHERITANCE : ``User`` IS-A Django ``AbstractUser`` (and uses UUIDModel),
                inheriting password hashing, sessions, permissions, etc.
                ``UserManager`` IS-A ``BaseUserManager``.
* ENCAPSULATION: account-creation rules live inside ``UserManager`` methods,
                not scattered across views. Profile-bootstrapping logic is
                encapsulated in a post_save signal handler.
"""

import secrets
import uuid

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models

from core.models import TimeStampedModel


# OOP — INHERITANCE + ENCAPSULATION: custom manager hides the details of how a
# user/superuser is built (email normalisation, password hashing).
class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra):
        if not email:
            raise ValueError("An email address is required.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra)
        user.set_password(password)  # encapsulated hashing
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        return self._create_user(email, password, **extra)


# OOP — INHERITANCE: extends AbstractUser; we swap username→email and add fields.
class User(AbstractUser):
    """Custom user keyed by UUID and authenticated via email."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = None  # we authenticate by email instead
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=255, blank=True)
    email_verified_at = models.DateTimeField(null=True, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []  # email + password only

    objects = UserManager()

    def __str__(self):
        return self.email

    # OOP — ENCAPSULATION/POLYMORPHISM friendly accessor: callers read
    # `user.role` without knowing it actually lives on the related Profile.
    @property
    def role(self) -> str:
        profile = getattr(self, "profile", None)
        return profile.role if profile else "teacher"


class Profile(TimeStampedModel):
    """Extended user data: role + referral graph (the old `profiles` table)."""

    ROLE_CHOICES = [("teacher", "Teacher"), ("student", "Student")]

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, primary_key=True, related_name="profile"
    )
    full_name = models.CharField(max_length=255, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="teacher")
    referral_code = models.CharField(max_length=12, unique=True, blank=True)
    referred_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="referrals",
    )

    def __str__(self):
        return f"Profile<{self.user.email}>"

    # OOP — ENCAPSULATION: referral-code generation is a private detail of the
    # model, not the caller's concern.
    def save(self, *args, **kwargs):
        if not self.referral_code:
            self.referral_code = secrets.token_hex(4).upper()
        super().save(*args, **kwargs)
