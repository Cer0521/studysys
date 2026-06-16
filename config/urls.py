"""
config/urls.py — project URL root.

Mounts the admin panel, the /api/* tree, JWT token endpoints, and the
Swagger / ReDoc OpenAPI documentation.
"""

from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from core.views import api_info

urlpatterns = [
    path("", TemplateView.as_view(template_name="index.html"), name="frontend"),
    path("api-info", api_info),
    path("admin/", admin.site.urls),
    path("api/", include("config.api_urls")),
    # JWT helpers (refresh/obtain) in addition to the /api/auth/* contract.
    path("api/token", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh", TokenRefreshView.as_view(), name="token_refresh"),
    # OpenAPI schema + interactive docs.
    path("api/schema", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
