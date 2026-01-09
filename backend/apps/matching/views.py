"""Views for Matching app."""

from django.db.models import Avg, Count, Q, F
from django.utils import timezone
from django_filters import rest_framework as filters
from rest_framework import permissions, viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination

from .models import Match, MatchMessage, MatchCommunicationEvent, ContactMessage
from .serializers import (
    MatchSerializer, MatchCompanySerializer, MatchListSerializer,
    MatchStatusUpdateSerializer, ContactMessageSerializer,
    ContactMessageCreateSerializer, MatchDetailSerializer,
    MatchMessageSerializer, MatchMessageCreateSerializer,
    MatchCommunicationEventSerializer, MatchDetailWithMessagesSerializer
)


class StandardResultsSetPagination(PageNumberPagination):
    """Standard pagination for match results."""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class MatchFilter(filters.FilterSet):
    """Filters for matches."""
    
    min_score = filters.NumberFilter(field_name='match_score', lookup_expr='gte')
    max_score = filters.NumberFilter(field_name='match_score', lookup_expr='lte')
    status = filters.ChoiceFilter(choices=Match.STATUS_CHOICES)
    developer_status = filters.CharFilter(field_name='developer_status')
    company_status = filters.CharFilter(field_name='company_status')
    high_quality = filters.BooleanFilter(method='filter_high_quality')
    has_explanation = filters.BooleanFilter(method='filter_has_explanation')
    created_after = filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_before = filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    
    class Meta:
        model = Match
        fields = ['min_score', 'max_score', 'status', 'developer_status', 
                  'company_status', 'high_quality', 'has_explanation']
    
    def filter_high_quality(self, queryset, name, value):
        if value:
            return queryset.filter(match_score__gte=80)
        return queryset
    
    def filter_has_explanation(self, queryset, name, value):
        if value:
            return queryset.exclude(explanation='')
        return queryset


class DeveloperMatchViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for developer to view their job matches.
    
    Endpoints:
    - GET /matches/developer/ - List all matches for the developer
    - GET /matches/developer/{id}/ - Get match details
    - POST /matches/developer/{id}/interested/ - Mark as interested
    - POST /matches/developer/{id}/not_interested/ - Mark as not interested
    - GET /matches/developer/stats/ - Get match statistics
    - GET /matches/developer/recommendations/ - Get recommended actions
    """
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = MatchFilter
    pagination_class = StandardResultsSetPagination
    ordering_fields = ['match_score', 'created_at', 'updated_at']
    ordering = ['-match_score', '-created_at']

    def get_serializer_class(self):
        if self.action == 'list':
            return MatchListSerializer
        return MatchDetailSerializer

    def get_queryset(self):
        if not self.request.user.is_developer:
            return Match.objects.none()
        
        try:
            developer_profile = self.request.user.developer_profile
        except Exception:
            return Match.objects.none()
        
        # Base queryset: matches for this developer with active jobs
        queryset = Match.objects.filter(
            developer=developer_profile,
            job__is_active=True,
            job__is_filled=False,
        ).select_related('job', 'job__company').prefetch_related()
        
        # Exclude matches where developer said not interested (unless explicitly filtering for them)
        if self.request.query_params.get('status') != 'not_interested':
            if self.request.query_params.get('developer_status') != 'not_interested':
                queryset = queryset.exclude(developer_status='not_interested')
        
        return queryset

    def retrieve(self, request, *args, **kwargs):
        """Mark match as viewed when retrieved."""
        instance = self.get_object()
        if instance.developer_status == 'pending' and not instance.viewed_at:
            instance.viewed_at = timezone.now()
            instance.save(update_fields=['viewed_at', 'status', 'updated_at'])
        return super().retrieve(request, *args, **kwargs)

    @action(detail=True, methods=['post'])
    def interested(self, request, pk=None):
        """Mark match as interested by developer."""
        match = self.get_object()
        match.developer_status = 'interested'
        match.developer_responded_at = timezone.now()
        match.save(update_fields=['developer_status', 'developer_responded_at', 'status', 'updated_at'])
        
        # Notify company about developer interest
        self._notify_company_of_interest(match)
        
        return Response({
            'status': 'interested',
            'message': 'You expressed interest in this job. The company will be notified.'
        })

    @action(detail=True, methods=['post'])
    def not_interested(self, request, pk=None):
        """Mark match as not interested by developer."""
        match = self.get_object()
        match.developer_status = 'not_interested'
        match.developer_responded_at = timezone.now()
        match.save(update_fields=['developer_status', 'developer_responded_at', 'status', 'updated_at'])
        return Response({
            'status': 'not_interested',
            'message': 'Match hidden. You can find it again by filtering for "not interested" matches.'
        })

    @action(detail=True, methods=['post'])
    def reset_interest(self, request, pk=None):
        """Reset match back to pending (remove interest)."""
        match = self.get_object()
        match.developer_status = 'pending'
        match.save(update_fields=['developer_status', 'status', 'updated_at'])
        return Response({
            'status': 'pending',
            'message': 'Interest removed. This job is now back in your available matches.'
        })

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get comprehensive match statistics for developer."""
        if not request.user.is_developer:
            return Response({'error': 'Not a developer'}, status=403)
        
        try:
            developer_profile = request.user.developer_profile
        except Exception:
            return Response({'error': 'Developer profile not found'}, status=404)

        matches = Match.objects.filter(
            developer=developer_profile,
            job__is_active=True,
        )
        
        total = matches.count()
        
        if total == 0:
            return Response({
                'total_matches': 0,
                'pending': 0,
                'interested': 0,
                'contacted': 0,
                'interviewing': 0,
                'average_score': 0,
                'high_quality_matches': 0,
                'new_this_week': 0,
                'mutual_interest': 0,
                'top_skills_matched': [],
                'top_skills_missing': [],
            })

        # Aggregate stats
        agg = matches.aggregate(
            avg_score=Avg('match_score'),
            avg_skill_score=Avg('skill_overlap_score'),
            avg_exp_score=Avg('experience_score'),
        )
        
        one_week_ago = timezone.now() - timezone.timedelta(days=7)
        
        # Count by status
        status_counts = matches.values('developer_status').annotate(count=Count('id'))
        status_dict = {s['developer_status']: s['count'] for s in status_counts}
        
        # Mutual interest count
        mutual_interest = matches.filter(
            developer_status='interested',
            company_status__in=['shortlisted', 'contacted', 'interviewing', 'offered']
        ).count()

        return Response({
            'total_matches': total,
            'pending': status_dict.get('pending', 0),
            'interested': status_dict.get('interested', 0),
            'not_interested': status_dict.get('not_interested', 0),
            'contacted': matches.filter(company_status='contacted').count(),
            'interviewing': matches.filter(company_status='interviewing').count(),
            'average_score': round(agg['avg_score'] or 0, 1),
            'average_skill_score': round((agg['avg_skill_score'] or 0) * 100, 1),
            'average_experience_score': round((agg['avg_exp_score'] or 0) * 100, 1),
            'high_quality_matches': matches.filter(match_score__gte=80).count(),
            'new_this_week': matches.filter(created_at__gte=one_week_ago).count(),
            'mutual_interest': mutual_interest,
        })

    @action(detail=False, methods=['get'])
    def recommendations(self, request):
        """Get personalized recommendations based on matches."""
        if not request.user.is_developer:
            return Response({'error': 'Not a developer'}, status=403)
        
        try:
            developer_profile = request.user.developer_profile
        except Exception:
            return Response({'error': 'Developer profile not found'}, status=404)
        
        matches = Match.objects.filter(
            developer=developer_profile,
            job__is_active=True,
        )
        
        recommendations = []
        
        # Check for high-quality unviewed matches
        high_unviewed = matches.filter(
            match_score__gte=80,
            viewed_at__isnull=True
        ).count()
        if high_unviewed > 0:
            recommendations.append({
                'type': 'action',
                'priority': 'high',
                'message': f'You have {high_unviewed} high-quality matches you haven\'t reviewed yet!',
                'action': 'Review matches'
            })
        
        # Check for companies that contacted
        contacted = matches.filter(company_status='contacted', developer_status='pending').count()
        if contacted > 0:
            recommendations.append({
                'type': 'action',
                'priority': 'high',
                'message': f'{contacted} companies have reached out to you. Respond to show your interest!',
                'action': 'View messages'
            })
        
        # Skill improvement suggestions
        missing_skills = {}
        for match in matches.filter(match_score__gte=70)[:20]:
            for skill in match.missing_skills:
                skill_lower = skill.lower()
                missing_skills[skill_lower] = missing_skills.get(skill_lower, 0) + 1
        
        if missing_skills:
            top_missing = sorted(missing_skills.items(), key=lambda x: -x[1])[:3]
            recommendations.append({
                'type': 'skill',
                'priority': 'medium',
                'message': f'Learning these skills could improve your matches: {", ".join(s[0] for s in top_missing)}',
                'skills': [s[0] for s in top_missing]
            })
        
        return Response({'recommendations': recommendations})
    
    def _notify_company_of_interest(self, match):
        """Send notification to company about developer interest."""
        try:
            from apps.notifications.tasks import send_developer_interest_notification
            
            developer = match.developer
            developer_name = developer.full_name or developer.github_username or 'A developer'
            
            send_developer_interest_notification.delay(
                company_user_id=match.job.company.user.id,
                developer_name=developer_name,
                match_id=match.id,
                job_id=match.job.id,
                job_title=match.job.title,
                match_score=match.match_score,
            )
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Failed to notify company: {e}")

    # ============================================
    # MESSAGING ENDPOINTS
    # ============================================

    @action(detail=True, methods=['get'])
    def messages(self, request, pk=None):
        """
        Get all messages for this match.
        
        Returns messages in chronological order (oldest first).
        Also marks all messages as read for the developer.
        """
        match = self.get_object()
        
        # Get messages
        messages = match.match_messages.order_by('created_at')
        
        # Mark messages from company as read
        unread_messages = messages.filter(sender_type='company', is_read=False)
        for msg in unread_messages:
            msg.mark_as_read()
        
        # Reset developer's unread count
        if match.developer_unread_count > 0:
            match.mark_messages_read('developer')
        
        return Response({
            'messages': MatchMessageSerializer(messages, many=True).data,
            'can_send_message': match.can_developer_send_message(),
            'message_count': match.message_count,
        })

    @action(detail=True, methods=['post'])
    def send_message(self, request, pk=None):
        """
        Send a message to the company.
        
        Developer can send messages when:
        - Company has contacted them, OR
        - Developer has expressed interest
        """
        match = self.get_object()
        
        # Check if developer can send message
        if not match.can_developer_send_message():
            return Response({
                'error': 'You cannot send messages on this match',
                'reason': self._get_cannot_message_reason(match, 'developer')
            }, status=status.HTTP_403_FORBIDDEN)
        
        serializer = MatchMessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Determine message type
        message_type = serializer.validated_data.get('message_type', 'general')
        
        # If this is the first message from developer and they haven't shown interest, mark as interested
        if match.developer_status == 'pending':
            match.developer_status = 'interested'
            match.developer_responded_at = timezone.now()
            match.save(update_fields=['developer_status', 'developer_responded_at', 'status', 'updated_at'])
        
        # Create the message
        message = MatchMessage.objects.create(
            match=match,
            sender_type='developer',
            message_type=message_type,
            subject=serializer.validated_data.get('subject', ''),
            body=serializer.validated_data['body'],
            metadata=serializer.validated_data.get('metadata', {})
        )
        
        # Notify company
        self._notify_company_of_message(match, message)
        
        return Response({
            'message': MatchMessageSerializer(message).data,
            'status': 'Message sent successfully'
        }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark all messages in this match as read."""
        match = self.get_object()
        
        # Mark all company messages as read
        unread = match.match_messages.filter(sender_type='company', is_read=False)
        for msg in unread:
            msg.mark_as_read()
        
        match.mark_messages_read('developer')
        
        return Response({'status': 'Messages marked as read'})

    @action(detail=True, methods=['get'])
    def communication_history(self, request, pk=None):
        """Get full communication history/timeline for this match."""
        match = self.get_object()
        
        events = match.communication_events.order_by('-created_at')[:50]
        
        return Response({
            'events': MatchCommunicationEventSerializer(events, many=True).data,
            'communication_opened_at': match.communication_opened_at,
            'message_count': match.message_count,
        })

    def _get_cannot_message_reason(self, match, user_type):
        """Get human-readable reason why messaging is not allowed."""
        if match.developer_status == 'not_interested':
            return 'You marked this match as not interested'
        if match.company_status == 'rejected':
            return 'The company has closed this opportunity'
        if match.company_status == 'hired':
            return 'This position has been filled'
        if user_type == 'developer':
            if match.company_status not in ['contacted', 'interviewing', 'offered'] and match.developer_status != 'interested':
                return 'Express interest or wait for the company to contact you first'
        return 'Communication is not available for this match'

    def _notify_company_of_message(self, match, message):
        """Send notification to company about new message."""
        try:
            from apps.notifications.tasks import send_new_message_notification
            
            developer = match.developer
            developer_name = developer.full_name or developer.github_username or 'A developer'
            
            send_new_message_notification.delay(
                recipient_user_id=match.job.company.user.id,
                sender_name=developer_name,
                match_id=match.id,
                message_preview=message.body[:100] + '...' if len(message.body) > 100 else message.body,
            )
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Failed to notify company of message: {e}")


class CompanyMatchViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for company to view matches for their jobs.
    
    Endpoints:
    - GET /matches/company/ - List all matches (filter by job_id)
    - GET /matches/company/{id}/ - Get match details
    - POST /matches/company/{id}/contact/ - Send message to developer
    - POST /matches/company/{id}/shortlist/ - Add to shortlist
    - POST /matches/company/{id}/reject/ - Reject candidate
    - GET /matches/company/stats/ - Get match statistics
    - GET /matches/company/by_job/ - Get matches grouped by job
    """
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = MatchCompanySerializer
    filterset_class = MatchFilter
    pagination_class = StandardResultsSetPagination
    ordering_fields = ['match_score', 'created_at', 'updated_at', 'developer_responded_at']
    ordering = ['-match_score']

    def get_queryset(self):
        if not self.request.user.is_company:
            return Match.objects.none()
        
        try:
            company_profile = self.request.user.company_profile
        except Exception:
            return Match.objects.none()
        
        job_id = self.request.query_params.get('job_id')
        
        queryset = Match.objects.filter(
            job__company=company_profile
        ).select_related('developer', 'developer__user', 'job')
        
        if job_id:
            queryset = queryset.filter(job_id=job_id)
        
        # Option to show only interested developers
        interested_only = self.request.query_params.get('interested_only')
        if interested_only == 'true':
            queryset = queryset.filter(developer_status='interested')
        
        # Exclude not interested unless specifically requested
        if self.request.query_params.get('developer_status') != 'not_interested':
            queryset = queryset.exclude(developer_status='not_interested')
        
        return queryset

    @action(detail=True, methods=['post'])
    def contact(self, request, pk=None):
        """
        Send initial contact message to developer.
        
        DEPRECATED: Use send_message instead for all messaging.
        Kept for backward compatibility.
        """
        match = self.get_object()
        
        if match.job.company.user != request.user:
            return Response({'error': 'Not authorized'}, status=403)
        
        # Check if company can message
        if not match.can_company_send_message():
            return Response({
                'error': 'Cannot contact this developer',
                'reason': self._get_cannot_message_reason(match, 'company')
            }, status=status.HTTP_403_FORBIDDEN)
        
        serializer = ContactMessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Create a MatchMessage instead of ContactMessage
        message = MatchMessage.objects.create(
            match=match,
            sender_type='company',
            message_type='initial_contact',
            subject=serializer.validated_data['subject'],
            body=serializer.validated_data['body']
        )
        
        # Status is automatically updated by MatchMessage.save()
        
        # Send notification to developer
        self._notify_developer_of_contact(match, message)
        
        return Response({
            'message': MatchMessageSerializer(message).data,
            'status': 'Message sent successfully'
        }, status=201)

    # ============================================
    # MESSAGING ENDPOINTS
    # ============================================

    @action(detail=True, methods=['get'])
    def messages(self, request, pk=None):
        """
        Get all messages for this match.
        
        Returns messages in chronological order (oldest first).
        Also marks all messages as read for the company.
        """
        match = self.get_object()
        
        if match.job.company.user != request.user:
            return Response({'error': 'Not authorized'}, status=403)
        
        # Get messages
        messages = match.match_messages.order_by('created_at')
        
        # Mark messages from developer as read
        unread_messages = messages.filter(sender_type='developer', is_read=False)
        for msg in unread_messages:
            msg.mark_as_read()
        
        # Reset company's unread count
        if match.company_unread_count > 0:
            match.mark_messages_read('company')
        
        return Response({
            'messages': MatchMessageSerializer(messages, many=True).data,
            'can_send_message': match.can_company_send_message(),
            'message_count': match.message_count,
        })

    @action(detail=True, methods=['post'])
    def send_message(self, request, pk=None):
        """
        Send a message to the developer.
        
        Company can send messages to any match that isn't closed
        (not rejected, hired, or developer not_interested).
        """
        match = self.get_object()
        
        if match.job.company.user != request.user:
            return Response({'error': 'Not authorized'}, status=403)
        
        # Check if company can send message
        if not match.can_company_send_message():
            return Response({
                'error': 'You cannot send messages on this match',
                'reason': self._get_cannot_message_reason(match, 'company')
            }, status=status.HTTP_403_FORBIDDEN)
        
        serializer = MatchMessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Determine if this is initial contact
        message_type = serializer.validated_data.get('message_type', 'general')
        if match.message_count == 0 and message_type == 'general':
            message_type = 'initial_contact'
        
        # Create the message
        message = MatchMessage.objects.create(
            match=match,
            sender_type='company',
            message_type=message_type,
            subject=serializer.validated_data.get('subject', ''),
            body=serializer.validated_data['body'],
            metadata=serializer.validated_data.get('metadata', {})
        )
        
        # Notify developer
        self._notify_developer_of_message(match, message)
        
        return Response({
            'message': MatchMessageSerializer(message).data,
            'status': 'Message sent successfully'
        }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark all messages in this match as read."""
        match = self.get_object()
        
        if match.job.company.user != request.user:
            return Response({'error': 'Not authorized'}, status=403)
        
        # Mark all developer messages as read
        unread = match.match_messages.filter(sender_type='developer', is_read=False)
        for msg in unread:
            msg.mark_as_read()
        
        match.mark_messages_read('company')
        
        return Response({'status': 'Messages marked as read'})

    @action(detail=True, methods=['get'])
    def communication_history(self, request, pk=None):
        """Get full communication history/timeline for this match."""
        match = self.get_object()
        
        if match.job.company.user != request.user:
            return Response({'error': 'Not authorized'}, status=403)
        
        events = match.communication_events.order_by('-created_at')[:50]
        
        return Response({
            'events': MatchCommunicationEventSerializer(events, many=True).data,
            'communication_opened_at': match.communication_opened_at,
            'message_count': match.message_count,
        })

    def _get_cannot_message_reason(self, match, user_type):
        """Get human-readable reason why messaging is not allowed."""
        if match.developer_status == 'not_interested':
            return 'The developer is not interested in this opportunity'
        if match.company_status == 'rejected':
            return 'You have rejected this candidate'
        if match.company_status == 'hired':
            return 'This position has been filled'
        return 'Communication is not available for this match'

    def _notify_developer_of_message(self, match, message):
        """Send notification to developer about new message."""
        try:
            from apps.notifications.tasks import send_new_message_notification
            
            company_name = match.job.company.name if match.job.company else 'A company'
            
            send_new_message_notification.delay(
                recipient_user_id=match.developer.user.id,
                sender_name=company_name,
                match_id=match.id,
                message_preview=message.body[:100] + '...' if len(message.body) > 100 else message.body,
            )
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Failed to notify developer of message: {e}")

    @action(detail=True, methods=['post'])
    def shortlist(self, request, pk=None):
        """Add developer to shortlist."""
        match = self.get_object()
        
        if match.job.company.user != request.user:
            return Response({'error': 'Not authorized'}, status=403)
        
        match.company_status = 'shortlisted'
        notes = request.data.get('notes', '')
        if notes:
            match.company_notes = notes
        match.save(update_fields=['company_status', 'company_notes', 'status', 'updated_at'])
        
        return Response({
            'status': 'shortlisted',
            'message': 'Developer added to shortlist'
        })

    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        """Accept a developer who has shown interest."""
        match = self.get_object()
        
        if match.job.company.user != request.user:
            return Response({'error': 'Not authorized'}, status=403)
        
        # Only allow accepting developers who have shown interest
        if match.developer_status != 'interested':
            return Response({
                'error': 'Can only accept developers who have shown interest'
            }, status=400)
        
        # Use 'shortlisted' as the status for accepting interested developers
        # This is a valid company_status choice that indicates the company is interested
        match.company_status = 'shortlisted'
        notes = request.data.get('notes', '')
        if notes:
            match.company_notes = notes
        match.save(update_fields=['company_status', 'company_notes', 'status', 'updated_at'])
        
        # Notify the developer that they've been accepted
        self._notify_developer_of_acceptance(match)
        
        return Response({
            'status': 'accepted',
            'message': 'Developer accepted - this is a mutual match!'
        })
    
    def _notify_developer_of_acceptance(self, match):
        """Send notification to developer that company accepted their interest."""
        try:
            from apps.notifications.tasks import send_notification
            
            company_name = match.job.company.name if match.job.company else 'A company'
            
            send_notification.delay(
                user_id=match.developer.user.id,
                notification_type='application_status',
                title=f"{company_name} accepted your interest!",
                body=f"Great news! {company_name} wants to talk to you about the {match.job.title} position.",
                link=f"/developer/matches/{match.id}",
                priority='high',
                match_id=match.id,
                job_id=match.job.id,
                metadata={
                    'company_name': company_name,
                    'job_title': match.job.title,
                    'action': 'interest_accepted',
                }
            )
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Failed to notify developer of acceptance: {e}")

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject a candidate."""
        match = self.get_object()
        
        if match.job.company.user != request.user:
            return Response({'error': 'Not authorized'}, status=403)
        
        match.company_status = 'rejected'
        reason = request.data.get('reason', '')
        if reason:
            match.company_notes = f"Rejected: {reason}"
        match.save(update_fields=['company_status', 'company_notes', 'status', 'updated_at'])
        
        return Response({
            'status': 'rejected',
            'message': 'Candidate rejected'
        })

    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        """Update company status for a match."""
        match = self.get_object()
        
        if match.job.company.user != request.user:
            return Response({'error': 'Not authorized'}, status=403)
        
        new_status = request.data.get('status')
        valid_statuses = ['pending', 'shortlisted', 'contacted', 'interviewing', 'offered', 'rejected', 'hired', 'accepted']
        
        if new_status not in valid_statuses:
            return Response({'error': f'Invalid status. Must be one of: {valid_statuses}'}, status=400)
        
        match.company_status = new_status
        if new_status == 'interviewing' and not match.interview_scheduled_at:
            match.interview_scheduled_at = timezone.now()
        match.save()
        
        return Response({
            'status': new_status,
            'message': f'Status updated to {new_status}'
        })

    @action(detail=False, methods=['get'])
    def by_job(self, request):
        """Get match counts grouped by job."""
        if not request.user.is_company:
            return Response({'error': 'Not a company'}, status=403)
        
        try:
            company_profile = request.user.company_profile
        except Exception:
            return Response({'error': 'Company profile not found'}, status=404)
        
        from apps.jobs.models import Job
        
        jobs = Job.objects.filter(
            company=company_profile,
        ).annotate(
            match_count=Count('matches'),
            high_quality_count=Count('matches', filter=Q(matches__match_score__gte=80)),
            interested_count=Count('matches', filter=Q(matches__developer_status='interested')),
            avg_score=Avg('matches__match_score')
        ).values(
            'id', 'title', 'is_active', 'match_count', 
            'high_quality_count', 'interested_count', 'avg_score'
        ).order_by('-created_at')
        
        return Response(list(jobs))

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get comprehensive match statistics for company."""
        if not request.user.is_company:
            return Response({'error': 'Not a company'}, status=403)
        
        try:
            company_profile = request.user.company_profile
        except Exception:
            return Response({'error': 'Company profile not found'}, status=404)

        matches = Match.objects.filter(job__company=company_profile)
        total = matches.count()
        
        if total == 0:
            return Response({
                'total_matches': 0,
                'pending': 0,
                'shortlisted': 0,
                'contacted': 0,
                'interviewing': 0,
                'hired': 0,
                'interested_developers': 0,
                'average_score': 0,
                'high_quality_matches': 0,
                'new_this_week': 0,
                'response_rate': 0,
            })

        agg = matches.aggregate(avg=Avg('match_score'))
        one_week_ago = timezone.now() - timezone.timedelta(days=7)
        
        # Count by company status
        status_counts = matches.values('company_status').annotate(count=Count('id'))
        status_dict = {s['company_status']: s['count'] for s in status_counts}
        
        # Interested developers count
        interested = matches.filter(developer_status='interested').count()
        
        # Response rate (developers who responded / total contacted)
        contacted = matches.filter(company_status__in=['contacted', 'interviewing', 'offered', 'hired']).count()
        responded = matches.filter(
            company_status__in=['contacted', 'interviewing', 'offered', 'hired'],
            developer_status__in=['interested', 'applied']
        ).count()
        response_rate = (responded / contacted * 100) if contacted > 0 else 0

        return Response({
            'total_matches': total,
            'pending': status_dict.get('pending', 0),
            'shortlisted': status_dict.get('shortlisted', 0),
            'contacted': status_dict.get('contacted', 0),
            'interviewing': status_dict.get('interviewing', 0),
            'hired': status_dict.get('hired', 0),
            'interested_developers': interested,
            'average_score': round(agg.get('avg') or 0, 1),
            'high_quality_matches': matches.filter(match_score__gte=80).count(),
            'new_this_week': matches.filter(created_at__gte=one_week_ago).count(),
            'response_rate': round(response_rate, 1),
        })
    
    def _notify_developer_of_contact(self, match, message):
        """Send notification to developer about company contact."""
        try:
            from apps.notifications.tasks import send_company_contact_notification
            
            company_name = match.job.company.name if match.job.company else 'A company'
            
            send_company_contact_notification.delay(
                developer_user_id=match.developer.user.id,
                company_name=company_name,
                company_id=match.job.company.id if match.job.company else 0,
                match_id=match.id,
                message=message.subject or message.body[:100],
            )
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Failed to notify developer: {e}")


