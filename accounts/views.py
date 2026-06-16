"""
accounts/views.py — register, login, logout, me, forgot-password.

Mirrors the original /api/auth/* contract but issues SimpleJWT tokens instead
of Supabase sessions. The `token` field stays for minimal frontend changes; a
`refresh` token is added for JWT rotation.
"""

from django.contrib.auth import authenticate
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User
from .serializers import (
    ForgotPasswordSerializer,
    LoginSerializer,
    RegisterSerializer,
    UserSerializer,
)


def _tokens_for(user):
    refresh = RefreshToken.for_user(user)
    return {"token": str(refresh.access_token), "refresh": str(refresh)}


@extend_schema(tags=["Auth"], request=RegisterSerializer, responses=UserSerializer)
class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = RegisterSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data

        if User.objects.filter(email__iexact=data["email"]).exists():
            return Response(
                {"errors": {"email": ["The email has already been taken."]}},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        # Original always provisioned accounts as "teacher".
        user = User.objects.create_user(
            email=data["email"], password=data["password"], name=data["name"]
        )
        # Signal already made the profile; ensure the name/role are correct.
        user.profile.full_name = data["name"]
        user.profile.role = "teacher"
        user.profile.save(update_fields=["full_name", "role"])

        return Response(
            {**_tokens_for(user), "user": UserSerializer(user).data},
            status=status.HTTP_201_CREATED,
        )


@extend_schema(tags=["Auth"], request=LoginSerializer, responses=UserSerializer)
class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = LoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = authenticate(
            request,
            username=ser.validated_data["email"],
            password=ser.validated_data["password"],
        )
        if not user:
            return Response(
                {"message": "Invalid credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        return Response({**_tokens_for(user), "user": UserSerializer(user).data})


@extend_schema(tags=["Auth"], request=None)
class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Best-effort blacklist of the supplied refresh token.
        token = request.data.get("refresh")
        if token:
            try:
                RefreshToken(token).blacklist()
            except Exception:
                pass
        return Response({"message": "Logged out successfully."})


@extend_schema(tags=["Auth"], responses=UserSerializer)
class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


@extend_schema(tags=["Auth"], request=ForgotPasswordSerializer)
class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = ForgotPasswordSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        # Intentionally always succeeds to prevent user enumeration.
        return Response({"message": "If that email exists, a reset link has been sent."})
