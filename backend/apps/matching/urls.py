"""URL patterns for Matching app."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import DeveloperMatchViewSet, CompanyMatchViewSet

app_name = 'matching'

router = DefaultRouter()
router.register('developer', DeveloperMatchViewSet, basename='developer-match')
router.register('company', CompanyMatchViewSet, basename='company-match')

urlpatterns = [
    path('', include(router.urls)),
]
