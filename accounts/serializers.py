"""accounts/serializers.py — auth + user representation."""

from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    """Public user shape — matches the original FastAPI `user` object."""

    name = serializers.SerializerMethodField()
    role = serializers.CharField(read_only=True)
    # AbstractUser exposes `date_joined`; surface it as `created_at` to keep the
    # original FastAPI response shape unchanged.
    created_at = serializers.DateTimeField(source="date_joined", read_only=True)

    class Meta:
        model = User
        fields = ["id", "name", "email", "role", "email_verified_at", "created_at"]

    def get_name(self, obj) -> str:
        return obj.name or (obj.profile.full_name if hasattr(obj, "profile") else "")


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField()
    email = serializers.EmailField()
    password = serializers.CharField(min_length=8, write_only=True)
    role = serializers.CharField(default="teacher", required=False)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()
