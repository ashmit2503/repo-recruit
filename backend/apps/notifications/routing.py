"""
WebSocket URL routing for notifications.
"""

from django.urls import re_path

from . import consumers

websocket_urlpatterns = [
    # Main notification WebSocket endpoint
    re_path(
        r'ws/notifications/$',
        consumers.NotificationConsumer.as_asgi()
    ),
    
    # System-wide announcements endpoint
    re_path(
        r'ws/system/$',
        consumers.SystemNotificationConsumer.as_asgi()
    ),
]
