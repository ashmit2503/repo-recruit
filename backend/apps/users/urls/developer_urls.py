"""
Developer URL patterns.
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from ..views import DeveloperProfileViewSet
from ..intelligence_views import DeveloperIntelligenceViewSet, DeveloperComparisonView
from apps.skills.views import SkillViewSet

app_name = 'developers'

router = DefaultRouter()
router.register('', DeveloperProfileViewSet, basename='developer')

urlpatterns = [
    path('', include(router.urls)),
    path('me/skills/', SkillViewSet.as_view({'get': 'list'}), name='my-skills'),
    path('intelligence/summary/', DeveloperIntelligenceViewSet.as_view({'get': 'summary'}), name='intelligence-summary'),
    path('intelligence/detailed/', DeveloperIntelligenceViewSet.as_view({'get': 'detailed'}), name='intelligence-detailed'),
    path('intelligence/radar/', DeveloperIntelligenceViewSet.as_view({'get': 'radar'}), name='intelligence-radar'),
    path('intelligence/timeline/', DeveloperIntelligenceViewSet.as_view({'get': 'timeline'}), name='intelligence-timeline'),
    path('intelligence/compare/', DeveloperComparisonView.as_view(), name='intelligence-compare'),
]

