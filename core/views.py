"""
core/views.py

Shared base views + the health-check endpoint.

OOP — ABSTRACTION, INHERITANCE & POLYMORPHISM
---------------------------------------------
``OwnedModelViewSet`` is an abstract-by-convention base that every owner-scoped
resource (quizzes, flashcard sets, attempts) inherits. It encapsulates the
"only return / attach the current user's rows" rule once. Subclasses override
``get_queryset``/``perform_create`` polymorphically as needed.
"""

from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response


# OOP — INHERITANCE base: concrete viewsets subclass this instead of repeating
# the owner-scoping logic. Marked abstract by setting no queryset/serializer.
class OwnedModelViewSet(viewsets.ModelViewSet):
    """Base viewset that scopes every query to ``request.user`` and stamps
    the owner on create. ENCAPSULATES ownership handling in one place."""

    owner_field = "user"
    permission_classes = [IsAuthenticated]

    # OOP — POLYMORPHISM: overrides DRF's get_queryset; the router calls it
    # generically but each subclass returns its own model's rows.
    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(**{self.owner_field: self.request.user})

    def perform_create(self, serializer):
        serializer.save(**{self.owner_field: self.request.user})


@extend_schema(tags=["Health"], summary="Service health check")
@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    """Liveness probe — mirrors the original GET /api/health."""
    return Response({"status": "ok"})


@extend_schema(tags=["Root"], summary="API service info")
@api_view(["GET"])
@permission_classes([AllowAny])
def api_info(request):
    """Machine-readable service info (the original JSON root payload)."""
    return Response(
        {
            "name": "StudyTime API",
            "version": "1.0.0",
            "status": "running",
            "docs": "/api/docs",
            "health": "/api/health",
        }
    )
