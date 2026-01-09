"""URL patterns for Skills app."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import SkillViewSet

app_name = 'skills'

router = DefaultRouter()
router.register('', SkillViewSet, basename='skill')

urlpatterns = [
    path('', include(router.urls)),
]
