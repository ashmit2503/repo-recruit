"""
Company URL patterns.
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from ..views import CompanyProfileViewSet

app_name = 'companies'

router = DefaultRouter()
router.register('', CompanyProfileViewSet, basename='company')

urlpatterns = [
    path('', include(router.urls)),
]
