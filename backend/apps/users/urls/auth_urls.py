"""
Authentication URL patterns.
"""

from django.urls import path
from rest_framework_simplejwt.views import TokenVerifyView

from ..views import (
    ChangePasswordView,
    CurrentUserView,
    DeleteAccountView,
    LoginView,
    LogoutView,
    RegisterView,
    TokenRefreshAPIView,
)

app_name = 'auth'

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('refresh/', TokenRefreshAPIView.as_view(), name='token-refresh'),
    path('verify/', TokenVerifyView.as_view(), name='token-verify'),
    path('me/', CurrentUserView.as_view(), name='current-user'),
    path('change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('delete-account/', DeleteAccountView.as_view(), name='delete-account'),
]
