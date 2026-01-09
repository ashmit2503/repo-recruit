"""Views for Notifications app."""

from django.db.models import Q
from django.utils import timezone
from rest_framework import permissions, viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notification, DeviceToken
from .serializers import (
    NotificationSerializer,
    NotificationListSerializer,
    DeviceTokenSerializer,
    MarkReadSerializer,
)


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for user notifications.
    
    Provides endpoints for:
    - Listing notifications with filtering
    - Getting notification details
    - Marking notifications as read
    - Archiving/dismissing notifications
    - Getting unread counts
    """
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter notifications to current user, excluding archived by default."""
        queryset = Notification.objects.filter(user=self.request.user)
        
        # Exclude archived unless explicitly requested
        include_archived = self.request.query_params.get('include_archived', 'false')
        if include_archived.lower() != 'true':
            queryset = queryset.filter(is_archived=False)
        
        # Filter by type if specified
        notification_type = self.request.query_params.get('type')
        if notification_type:
            queryset = queryset.filter(notification_type=notification_type)
        
        # Filter by read status
        is_read = self.request.query_params.get('is_read')
        if is_read is not None:
            queryset = queryset.filter(is_read=is_read.lower() == 'true')
        
        # Filter by priority
        priority = self.request.query_params.get('priority')
        if priority:
            queryset = queryset.filter(priority=priority)
        
        return queryset.select_related('related_match', 'related_job')

    def get_serializer_class(self):
        """Use lightweight serializer for list, full for detail."""
        if self.action == 'list':
            return NotificationListSerializer
        return NotificationSerializer

    @action(detail=False, methods=['get'])
    def unread(self, request):
        """Get unread notifications, limited to most recent."""
        limit = int(request.query_params.get('limit', 20))
        notifications = self.get_queryset().filter(is_read=False)[:limit]
        serializer = NotificationSerializer(notifications, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """Get count of unread notifications with breakdown by type."""
        queryset = self.get_queryset().filter(is_read=False)
        total_count = queryset.count()
        
        # Get counts by priority
        high_priority_count = queryset.filter(
            priority__in=['high', 'urgent']
        ).count()
        
        # Get counts by category
        type_counts = {}
        for notification_type, _ in Notification.TYPE_CHOICES:
            count = queryset.filter(notification_type=notification_type).count()
            if count > 0:
                type_counts[notification_type] = count
        
        return Response({
            'count': total_count,
            'high_priority_count': high_priority_count,
            'by_type': type_counts,
        })

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark single notification as read."""
        notification = self.get_object()
        if not notification.is_read:
            notification.is_read = True
            notification.read_at = timezone.now()
            notification.save(update_fields=['is_read', 'read_at'])
        return Response({'status': 'read'})

    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        """Mark all or specified notifications as read."""
        serializer = MarkReadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        queryset = self.get_queryset().filter(is_read=False)
        
        # If specific IDs provided, filter to those
        notification_ids = serializer.validated_data.get('notification_ids', [])
        if notification_ids and not serializer.validated_data.get('mark_all'):
            queryset = queryset.filter(id__in=notification_ids)
        
        updated = queryset.update(
            is_read=True,
            read_at=timezone.now()
        )
        return Response({'marked_read': updated})

    @action(detail=True, methods=['post'])
    def archive(self, request, pk=None):
        """Archive a notification."""
        notification = self.get_object()
        notification.is_archived = True
        notification.save(update_fields=['is_archived'])
        return Response({'status': 'archived'})

    @action(detail=True, methods=['delete'])
    def dismiss(self, request, pk=None):
        """Delete a notification."""
        notification = self.get_object()
        notification.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    
    @action(detail=False, methods=['delete'])
    def clear_all(self, request):
        """Delete all read notifications."""
        deleted, _ = self.get_queryset().filter(is_read=True).delete()
        return Response({'deleted': deleted})

    @action(detail=False, methods=['get'])
    def recent(self, request):
        """
        Get recent notifications for real-time updates.
        Accepts 'since' timestamp parameter.
        """
        since = request.query_params.get('since')
        queryset = self.get_queryset()
        
        if since:
            try:
                from django.utils.dateparse import parse_datetime
                since_dt = parse_datetime(since)
                if since_dt:
                    queryset = queryset.filter(created_at__gt=since_dt)
            except (ValueError, TypeError):
                pass
        
        notifications = queryset[:50]
        serializer = NotificationSerializer(notifications, many=True)
        return Response({
            'notifications': serializer.data,
            'timestamp': timezone.now().isoformat(),
        })


class DeviceTokenViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing push notification device tokens.
    """
    serializer_class = DeviceTokenSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return DeviceToken.objects.filter(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        """Deactivate a device token."""
        token = self.get_object()
        token.is_active = False
        token.save(update_fields=['is_active'])
        return Response({'status': 'deactivated'})
    
    @action(detail=False, methods=['post'])
    def register(self, request):
        """Register or update a device token."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token = serializer.save()
        return Response(
            DeviceTokenSerializer(token).data,
            status=status.HTTP_201_CREATED
        )


class NotificationTargetView(APIView):
    """
    Resolve and validate notification target resources.
    
    Used by the frontend to verify that a notification's target resource
    (job, match, etc.) still exists and is accessible before navigation.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, pk):
        """
        Resolve the target resource for a notification.
        
        Returns:
            - valid: Whether the target resource exists and is accessible
            - redirect_url: The resolved URL to navigate to
            - fallback_url: Alternative URL if target is invalid
            - resource_status: Status of the target resource (active, deleted, expired, unauthorized)
            - message: Human-readable status message
        """
        from apps.matching.models import Match
        from apps.jobs.models import Job
        
        try:
            notification = Notification.objects.select_related(
                'related_match', 
                'related_match__job',
                'related_match__job__company',
                'related_match__developer',
                'related_job',
                'related_job__company',
            ).get(id=pk, user=request.user)
        except Notification.DoesNotExist:
            return Response({
                'valid': False,
                'redirect_url': None,
                'fallback_url': '/notifications',
                'resource_status': 'not_found',
                'message': 'Notification not found',
            }, status=status.HTTP_404_NOT_FOUND)
        
        user = request.user
        is_developer = hasattr(user, 'developer_profile')
        is_company = hasattr(user, 'company')
        
        # Build response based on notification type and related resources
        result = self._resolve_target(notification, user, is_developer, is_company)
        
        return Response(result)
    
    def _resolve_target(self, notification, user, is_developer, is_company):
        """Resolve the target based on notification type."""
        notification_type = notification.notification_type
        
        # Match-related notifications
        match_types = {
            'match_found', 'match_updated', 'contacted', 'message_received',
            'application_status', 'interview_scheduled', 'interview_reminder',
            'offer_extended',
        }
        
        company_match_types = {
            'developer_interested', 'developer_responded', 
            'offer_accepted', 'offer_declined',
        }
        
        job_types = {
            'job_posted', 'job_updated', 'job_closed', 'application_received',
        }
        
        # Developer-side match notifications
        if notification_type in match_types:
            return self._resolve_developer_match(notification, user)
        
        # Company-side match notifications
        if notification_type in company_match_types:
            return self._resolve_company_match(notification, user)
        
        # Job notifications
        if notification_type in job_types:
            return self._resolve_job(notification, user)
        
        # Profile notifications
        if notification_type in {'profile_viewed', 'analysis_complete', 'analysis_started'}:
            return {
                'valid': True,
                'redirect_url': '/developer/profile' if notification_type != 'profile_viewed' else '/developer/insights',
                'fallback_url': '/developer/profile',
                'resource_status': 'active',
                'message': None,
            }
        
        # Match summary
        if notification_type == 'match_summary':
            return {
                'valid': True,
                'redirect_url': '/developer/matches',
                'fallback_url': '/developer/matches',
                'resource_status': 'active',
                'message': None,
            }
        
        # System notifications
        if notification_type in {'system_announcement', 'account_update'}:
            return {
                'valid': True,
                'redirect_url': notification.link or '/notifications',
                'fallback_url': '/',
                'resource_status': 'active',
                'message': None,
            }
        
        # Default fallback
        return {
            'valid': notification.link is not None and notification.link != '',
            'redirect_url': notification.link or '/notifications',
            'fallback_url': '/notifications',
            'resource_status': 'unknown',
            'message': None,
        }
    
    def _resolve_developer_match(self, notification, user):
        """Resolve match for developer user."""
        # First check if this notification has a conversation_id - redirect to conversation instead
        conversation_id = notification.metadata.get('conversation_id')
        if conversation_id:
            from apps.conversations.models import HiringConversation
            try:
                conversation = HiringConversation.objects.get(id=conversation_id)
                # Verify user has access
                if hasattr(user, 'developer_profile') and conversation.developer_id == user.developer_profile.id:
                    return {
                        'valid': True,
                        'redirect_url': f'/developer/conversations/{conversation_id}',
                        'fallback_url': '/developer/conversations',
                        'resource_status': 'active',
                        'message': None,
                    }
            except HiringConversation.DoesNotExist:
                pass
        
        match = notification.related_match
        
        if not match:
            # Try to find from metadata
            match_id = notification.metadata.get('match_id')
            if match_id:
                from apps.matching.models import Match
                try:
                    match = Match.objects.select_related('job', 'job__company').get(id=match_id)
                except Match.DoesNotExist:
                    pass
        
        if not match:
            return {
                'valid': False,
                'redirect_url': None,
                'fallback_url': '/developer/matches',
                'resource_status': 'deleted',
                'message': 'This match is no longer available.',
            }
        
        # Verify user has access
        if not hasattr(user, 'developer_profile') or match.developer_id != user.developer_profile.id:
            return {
                'valid': False,
                'redirect_url': None,
                'fallback_url': '/developer/matches',
                'resource_status': 'unauthorized',
                'message': 'You do not have access to this match.',
            }
        
        # Check if job is still active
        job = match.job
        if not job:
            return {
                'valid': False,
                'redirect_url': None,
                'fallback_url': '/developer/matches',
                'resource_status': 'deleted',
                'message': 'The related job posting has been removed.',
            }
        
        if not job.is_active and not job.is_filled:
            return {
                'valid': True,  # Still show it but with warning
                'redirect_url': f'/developer/matches?highlight={match.id}',
                'fallback_url': '/developer/matches',
                'resource_status': 'expired',
                'message': 'This job posting is no longer active.',
            }
        
        return {
            'valid': True,
            'redirect_url': f'/developer/matches?highlight={match.id}',
            'fallback_url': '/developer/matches',
            'resource_status': 'active',
            'message': None,
            'match_id': match.id,
            'job_title': job.title,
            'company_name': job.company.name if job.company else None,
        }
    
    def _resolve_company_match(self, notification, user):
        """Resolve match for company user."""
        # First check if this notification has a conversation_id - redirect to conversation instead
        conversation_id = notification.metadata.get('conversation_id')
        if conversation_id:
            from apps.conversations.models import HiringConversation
            try:
                conversation = HiringConversation.objects.get(id=conversation_id)
                # Verify user has access
                if hasattr(user, 'company_profile') and conversation.company_id == user.company_profile.id:
                    return {
                        'valid': True,
                        'redirect_url': f'/company/conversations/{conversation_id}',
                        'fallback_url': '/company/conversations',
                        'resource_status': 'active',
                        'message': None,
                    }
            except HiringConversation.DoesNotExist:
                pass
        
        match = notification.related_match
        job = notification.related_job
        
        if not match:
            match_id = notification.metadata.get('match_id')
            if match_id:
                from apps.matching.models import Match
                try:
                    match = Match.objects.select_related('job', 'developer').get(id=match_id)
                except Match.DoesNotExist:
                    pass
        
        if not match:
            return {
                'valid': False,
                'redirect_url': None,
                'fallback_url': '/company/jobs',
                'resource_status': 'deleted',
                'message': 'This match is no longer available.',
            }
        
        # Get job from match if not set
        if not job:
            job = match.job
        
        # Verify company has access
        if not hasattr(user, 'company_profile') or (job and job.company_id != user.company_profile.id):
            return {
                'valid': False,
                'redirect_url': None,
                'fallback_url': '/company/jobs',
                'resource_status': 'unauthorized',
                'message': 'You do not have access to this match.',
            }
        
        if not job:
            return {
                'valid': False,
                'redirect_url': None,
                'fallback_url': '/company/jobs',
                'resource_status': 'deleted',
                'message': 'The related job posting has been removed.',
            }
        
        # Build redirect URL based on notification type
        notification_type = notification.notification_type
        if notification_type == 'developer_interested':
            # For developer interested notifications, go to interested tab
            redirect_url = f'/company/jobs/{job.id}/matches?tab=interested&highlight={match.id}'
        else:
            redirect_url = f'/company/jobs/{job.id}/matches?highlight={match.id}'
        
        return {
            'valid': True,
            'redirect_url': redirect_url,
            'fallback_url': '/company/jobs',
            'resource_status': 'active',
            'message': None,
            'match_id': match.id,
            'job_id': job.id,
            'job_title': job.title,
        }
    
    def _resolve_job(self, notification, user):
        """Resolve job resource."""
        job = notification.related_job
        
        if not job:
            job_id = notification.metadata.get('job_id')
            if job_id:
                from apps.jobs.models import Job
                try:
                    job = Job.objects.select_related('company').get(id=job_id)
                except Job.DoesNotExist:
                    pass
        
        if not job:
            return {
                'valid': False,
                'redirect_url': None,
                'fallback_url': '/company/jobs',
                'resource_status': 'deleted',
                'message': 'This job posting has been removed.',
            }
        
        # Verify company has access
        if not hasattr(user, 'company_profile') or job.company_id != user.company_profile.id:
            return {
                'valid': False,
                'redirect_url': None,
                'fallback_url': '/company/jobs',
                'resource_status': 'unauthorized',
                'message': 'You do not have access to this job.',
            }
        
        notification_type = notification.notification_type
        
        if notification_type == 'application_received':
            redirect_url = f'/company/jobs/{job.id}/matches'
        else:
            redirect_url = f'/company/jobs/{job.id}'
        
        resource_status = 'active'
        message = None
        
        if job.is_filled:
            resource_status = 'filled'
            message = 'This position has been filled.'
        elif not job.is_active:
            resource_status = 'inactive'
            message = 'This job posting is currently inactive.'
        
        return {
            'valid': True,
            'redirect_url': redirect_url,
            'fallback_url': '/company/jobs',
            'resource_status': resource_status,
            'message': message,
            'job_id': job.id,
            'job_title': job.title,
        }


class NotificationStatsView(APIView):
    """
    Get notification statistics for the current user.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Return notification statistics."""
        user = request.user
        notifications = Notification.objects.filter(user=user)
        
        # Time-based stats
        from datetime import timedelta
        now = timezone.now()
        week_ago = now - timedelta(days=7)
        month_ago = now - timedelta(days=30)
        
        stats = {
            'total': notifications.count(),
            'unread': notifications.filter(is_read=False).count(),
            'this_week': notifications.filter(created_at__gte=week_ago).count(),
            'this_month': notifications.filter(created_at__gte=month_ago).count(),
            'by_type': {},
            'by_priority': {},
        }
        
        # Count by type
        for notification_type, label in Notification.TYPE_CHOICES:
            count = notifications.filter(notification_type=notification_type).count()
            if count > 0:
                stats['by_type'][notification_type] = {
                    'label': label,
                    'count': count,
                }
        
        # Count by priority
        for priority, label in Notification.PRIORITY_CHOICES:
            count = notifications.filter(priority=priority).count()
            stats['by_priority'][priority] = {
                'label': label,
                'count': count,
            }
        
        return Response(stats)
