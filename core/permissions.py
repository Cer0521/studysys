"""
core/permissions.py

Reusable DRF permission classes.

OOP — INHERITANCE & POLYMORPHISM
--------------------------------
Each permission subclasses DRF's ``BasePermission`` and OVERRIDES
``has_permission`` / ``has_object_permission``. DRF calls these methods
polymorphically without knowing which concrete rule is attached to a view.
"""

import os

from rest_framework.permissions import BasePermission, SAFE_METHODS


# OOP — POLYMORPHISM: overrides has_object_permission; DRF invokes it generically.
class IsOwner(BasePermission):
    """Object-level rule: only the record's owner may access it.

    Mirrors the original FastAPI `quiz.user_id != current_user.id -> 403` checks.
    """

    owner_field = "user"

    def has_object_permission(self, request, view, obj):
        owner = getattr(obj, self.owner_field, None)
        return owner == request.user


class IsTeacher(BasePermission):
    """Role rule: restricts access to users whose profile role is 'teacher'."""

    message = "Access denied. Teacher role required."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        profile = getattr(user, "profile", None)
        return bool(profile and profile.role == "teacher")


class IsVerified(BasePermission):
    """Rejects unverified e-mails only when REQUIRE_EMAIL_VERIFICATION=true."""

    message = "Your email address is not verified."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        enforce = os.getenv("REQUIRE_EMAIL_VERIFICATION", "false").lower() == "true"
        if enforce and not user.email_verified_at:
            return False
        return True


class ReadOnlyOrOwner(IsOwner):
    """Allow safe (GET/HEAD/OPTIONS) requests to anyone, writes to the owner.

    OOP — INHERITANCE: extends IsOwner, reusing its owner check.
    """

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return super().has_object_permission(request, view, obj)
