"""
WebSocket consumers for real-time notifications.

Provides:
- NotificationConsumer: Handles real-time notification delivery
- Automatic group management based on user ID
- Message broadcasting to connected clients
"""

import json
import logging
from typing import Optional

from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone

logger = logging.getLogger(__name__)


class NotificationConsumer(AsyncJsonWebsocketConsumer):
    """
    WebSocket consumer for real-time notifications.
    
    Each authenticated user joins a personal notification group.
    Notifications are pushed to this group when created.
    """

    async def connect(self):
        """
        Handle WebSocket connection.
        
        Authenticates the user and adds them to their notification group.
        """
        self.user = self.scope.get('user')
        
        if not self.user or not self.user.is_authenticated:
            logger.warning("Unauthenticated WebSocket connection attempt")
            await self.close(code=4001)
            return
        
        self.group_name = f"notifications_{self.user.id}"
        
        # Join the user's notification group
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )
        
        await self.accept()
        
        logger.info(f"User {self.user.id} connected to notifications WebSocket")
        
        # Send initial unread count
        unread_count = await self.get_unread_count()
        await self.send_json({
            'type': 'connection_established',
            'user_id': self.user.id,
            'unread_count': unread_count,
            'timestamp': timezone.now().isoformat(),
        })

    async def disconnect(self, close_code):
        """
        Handle WebSocket disconnection.
        
        Removes user from their notification group.
        """
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(
                self.group_name,
                self.channel_name
            )
            logger.info(f"User {self.user.id} disconnected from notifications WebSocket")

    async def receive_json(self, content):
        """
        Handle incoming WebSocket messages from the client.
        
        Supported message types:
        - ping: Keep-alive ping
        - mark_read: Mark notification(s) as read
        - get_unread_count: Request current unread count
        """
        message_type = content.get('type')
        
        if message_type == 'ping':
            await self.send_json({
                'type': 'pong',
                'timestamp': timezone.now().isoformat(),
            })
        
        elif message_type == 'mark_read':
            notification_ids = content.get('notification_ids', [])
            mark_all = content.get('mark_all', False)
            
            count = await self.mark_notifications_read(notification_ids, mark_all)
            
            await self.send_json({
                'type': 'marked_read',
                'count': count,
                'unread_count': await self.get_unread_count(),
            })
        
        elif message_type == 'get_unread_count':
            await self.send_json({
                'type': 'unread_count',
                'count': await self.get_unread_count(),
            })
        
        elif message_type == 'get_recent':
            limit = min(content.get('limit', 10), 50)
            notifications = await self.get_recent_notifications(limit)
            
            await self.send_json({
                'type': 'recent_notifications',
                'notifications': notifications,
            })
        
        else:
            await self.send_json({
                'type': 'error',
                'message': f'Unknown message type: {message_type}',
            })

    async def notification_message(self, event):
        """
        Handle notification_message events from the channel layer.
        
        This is called when a notification is sent via the channel layer
        from the Celery task.
        """
        notification = event.get('notification')
        
        await self.send_json({
            'type': 'new_notification',
            'notification': notification,
            'timestamp': timezone.now().isoformat(),
        })

    async def notification_update(self, event):
        """
        Handle notification updates (e.g., read status changes from another device).
        """
        await self.send_json({
            'type': 'notification_update',
            'notification_id': event.get('notification_id'),
            'changes': event.get('changes', {}),
        })

    async def broadcast_message(self, event):
        """
        Handle broadcast messages (e.g., system announcements).
        """
        await self.send_json({
            'type': 'broadcast',
            'message': event.get('message'),
            'priority': event.get('priority', 'normal'),
        })

    @database_sync_to_async
    def get_unread_count(self) -> int:
        """Get count of unread notifications for the user."""
        from .models import Notification
        return Notification.objects.filter(
            user=self.user,
            is_read=False,
            is_archived=False
        ).count()

    @database_sync_to_async
    def get_recent_notifications(self, limit: int) -> list:
        """Get recent notifications for the user."""
        from .models import Notification
        from .serializers import NotificationSerializer
        
        notifications = Notification.objects.filter(
            user=self.user,
            is_archived=False
        ).select_related('related_match', 'related_job')[:limit]
        
        serializer = NotificationSerializer(notifications, many=True)
        return serializer.data

    @database_sync_to_async
    def mark_notifications_read(self, notification_ids: list, mark_all: bool) -> int:
        """Mark notifications as read."""
        from .models import Notification
        
        queryset = Notification.objects.filter(
            user=self.user,
            is_read=False
        )
        
        if not mark_all and notification_ids:
            queryset = queryset.filter(id__in=notification_ids)
        
        return queryset.update(
            is_read=True,
            read_at=timezone.now()
        )


class SystemNotificationConsumer(AsyncJsonWebsocketConsumer):
    """
    WebSocket consumer for system-wide notifications and announcements.
    
    All connected users join a common system group for broadcasts.
    """

    async def connect(self):
        """Handle WebSocket connection for system notifications."""
        self.user = self.scope.get('user')
        
        if not self.user or not self.user.is_authenticated:
            await self.close(code=4001)
            return
        
        self.system_group = "system_notifications"
        
        await self.channel_layer.group_add(
            self.system_group,
            self.channel_name
        )
        
        await self.accept()

    async def disconnect(self, close_code):
        """Handle WebSocket disconnection."""
        if hasattr(self, 'system_group'):
            await self.channel_layer.group_discard(
                self.system_group,
                self.channel_name
            )

    async def system_announcement(self, event):
        """Handle system announcement broadcasts."""
        await self.send_json({
            'type': 'system_announcement',
            'title': event.get('title'),
            'message': event.get('message'),
            'severity': event.get('severity', 'info'),
            'timestamp': timezone.now().isoformat(),
        })
