"""URL patterns for Hiring Conversations."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import DeveloperConversationViewSet, CompanyConversationViewSet

app_name = 'conversations'

router = DefaultRouter()
router.register('developer', DeveloperConversationViewSet, basename='developer-conversation')
router.register('company', CompanyConversationViewSet, basename='company-conversation')

urlpatterns = [
    path('', include(router.urls)),
]
