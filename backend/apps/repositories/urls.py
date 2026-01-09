"""
URL patterns for Repository app.
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import RepositoryViewSet

app_name = 'repositories'

router = DefaultRouter()
router.register('', RepositoryViewSet, basename='repository')

urlpatterns = [
    path('', include(router.urls)),
]
