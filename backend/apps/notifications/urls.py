"""URL patterns for Notifications app."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import NotificationViewSet, DeviceTokenViewSet, NotificationStatsView, NotificationTargetView

app_name = 'notifications'

router = DefaultRouter()
router.register('', NotificationViewSet, basename='notification')
router.register('devices', DeviceTokenViewSet, basename='device-token')

urlpatterns = [
    path('stats/', NotificationStatsView.as_view(), name='notification-stats'),
    path('<int:pk>/resolve/', NotificationTargetView.as_view(), name='notification-resolve'),
    path('', include(router.urls)),
]
