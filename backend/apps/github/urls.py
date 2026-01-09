"""
URL patterns for GitHub integration.
"""

from django.urls import path

from .views import (
    GitHubAuthView,
    GitHubCallbackView,
    GitHubDisconnectView,
    GitHubStatusView,
)

app_name = 'github'

urlpatterns = [
    path('auth/', GitHubAuthView.as_view(), name='auth'),
    path('callback/', GitHubCallbackView.as_view(), name='callback'),
    path('disconnect/', GitHubDisconnectView.as_view(), name='disconnect'),
    path('status/', GitHubStatusView.as_view(), name='status'),
]
