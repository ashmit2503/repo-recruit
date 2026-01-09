"""Views for Hiring Conversations."""

from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination

from apps.jobs.models import Job
from apps.users.models import Developer

from .models import (
    HiringConversation, ConversationMessage, ConversationEvent, 
    ConversationState, InitiationType
)
from .serializers import (
    ConversationListSerializer, ConversationDetailSerializer,
    ConversationWithMessagesSerializer, ConversationMessageSerializer,
    ConversationMessageCreateSerializer, ConversationEventSerializer,
    ExpressInterestSerializer, AcceptInterestSerializer,
    RejectInterestSerializer, CloseConversationSerializer,
    UpdateHiringPhaseSerializer
)


class ConversationPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class IsDeveloper(permissions.BasePermission):
    """Check if user is a developer."""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_developer


class IsCompany(permissions.BasePermission):
    """Check if user is a company."""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_company


class DeveloperConversationViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for developers to manage their hiring conversations.
    
    Endpoints:
    - GET /conversations/developer/ - List all conversations
    - GET /conversations/developer/{id}/ - Get conversation details
    - GET /conversations/developer/{id}/messages/ - Get all messages
    - POST /conversations/developer/{id}/send_message/ - Send message
    - POST /conversations/developer/{id}/mark_read/ - Mark messages read
    - POST /conversations/developer/express_interest/ - Express interest in job
    - GET /conversations/developer/unread_count/ - Get total unread count
    """
    permission_classes = [permissions.IsAuthenticated, IsDeveloper]
    pagination_class = ConversationPagination

    def get_serializer_class(self):
        if self.action == 'list':
            return ConversationListSerializer
        if self.action == 'retrieve':
            return ConversationWithMessagesSerializer
        return ConversationDetailSerializer

    def get_queryset(self):
        """Get conversations for the current developer."""
        try:
            developer = self.request.user.developer_profile
        except Exception:
            return HiringConversation.objects.none()
        
        queryset = HiringConversation.objects.filter(
            developer=developer
        ).select_related('job', 'company', 'developer', 'match')
        
        # Filter by state
        state = self.request.query_params.get('state')
        if state:
            queryset = queryset.filter(state=state)
        
        # Filter by job
        job_id = self.request.query_params.get('job_id')
        if job_id:
            queryset = queryset.filter(job_id=job_id)
        
        # Filter by unread
        unread_only = self.request.query_params.get('unread_only')
        if unread_only == 'true':
            queryset = queryset.filter(developer_unread_count__gt=0)
        
        # Exclude terminal states by default unless requested
        include_closed = self.request.query_params.get('include_closed', 'false')
        if include_closed.lower() != 'true':
            queryset = queryset.exclude(
                state__in=[ConversationState.CLOSED, ConversationState.ARCHIVED]
            )
        
        return queryset.order_by('-last_message_at', '-updated_at')

    def retrieve(self, request, *args, **kwargs):
        """Get conversation and mark messages as read."""
        instance = self.get_object()
        
        # Mark messages as read when viewing
        if instance.developer_unread_count > 0:
            instance.mark_read_by('developer')
        
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def messages(self, request, pk=None):
        """Get all messages for a conversation."""
        conversation = self.get_object()
        
        # Mark as read
        if conversation.developer_unread_count > 0:
            conversation.mark_read_by('developer')
        
        messages = conversation.messages.order_by('created_at')
        serializer = ConversationMessageSerializer(messages, many=True)
        
        return Response({
            'messages': serializer.data,
            'can_send_message': conversation.can_send_message('developer'),
            'message_count': conversation.message_count,
            'state': conversation.state,
        })

    @action(detail=True, methods=['post'])
    def send_message(self, request, pk=None):
        """Send a message in this conversation."""
        conversation = self.get_object()
        
        # Check if messaging is allowed
        if not conversation.can_send_message('developer'):
            return Response({
                'error': 'Cannot send messages in this conversation',
                'reason': self._get_message_blocked_reason(conversation, 'developer'),
                'state': conversation.state,
            }, status=status.HTTP_403_FORBIDDEN)
        
        serializer = ConversationMessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Create message
        message = ConversationMessage.objects.create(
            conversation=conversation,
            sender_type='developer',
            message_type=serializer.validated_data.get('message_type', 'general'),
            subject=serializer.validated_data.get('subject', ''),
            body=serializer.validated_data['body'],
            metadata=serializer.validated_data.get('metadata', {}),
        )
        
        # Notify company
        self._notify_company_of_message(conversation, message)
        
        return Response({
            'message': ConversationMessageSerializer(message).data,
            'status': 'Message sent successfully',
        }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark all messages as read."""
        conversation = self.get_object()
        count = conversation.mark_read_by('developer')
        
        return Response({
            'status': 'Messages marked as read',
            'count': count,
        })

    @action(detail=True, methods=['get'])
    def timeline(self, request, pk=None):
        """Get conversation timeline with events and messages."""
        conversation = self.get_object()
        
        events = conversation.events.order_by('-created_at')[:50]
        
        return Response({
            'events': ConversationEventSerializer(events, many=True).data,
            'state': conversation.state,
            'hiring_phase': conversation.hiring_phase,
            'message_count': conversation.message_count,
        })

    @action(detail=False, methods=['post'])
    def express_interest(self, request):
        """
        Express interest in a job (Flow B initiation).
        
        Creates a conversation in PENDING_ACCEPTANCE state.
        """
        job_id = request.data.get('job_id')
        if not job_id:
            return Response({'error': 'job_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            job = Job.objects.get(id=job_id, is_active=True)
        except Job.DoesNotExist:
            return Response({'error': 'Job not found or inactive'}, status=status.HTTP_404_NOT_FOUND)
        
        try:
            developer = request.user.developer_profile
        except Exception:
            return Response({'error': 'Developer profile not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Check if conversation already exists
        existing = HiringConversation.objects.filter(job=job, developer=developer).first()
        if existing:
            if existing.state == ConversationState.REJECTED:
                return Response({
                    'error': 'Your interest was previously declined for this position',
                    'conversation_id': existing.id,
                }, status=status.HTTP_400_BAD_REQUEST)
            return Response({
                'error': 'Conversation already exists for this job',
                'conversation_id': existing.id,
                'state': existing.state,
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check for associated match
        from apps.matching.models import Match
        match = Match.objects.filter(job=job, developer=developer).first()
        
        # Create conversation
        conversation = HiringConversation.create_from_interest(
            job=job,
            developer=developer,
            match=match,
        )
        
        # Update match if exists
        if match and match.developer_status == 'pending':
            match.developer_status = 'interested'
            match.developer_responded_at = timezone.now()
            match.save(update_fields=['developer_status', 'developer_responded_at', 'status', 'updated_at'])
        
        # Notify company
        self._notify_company_of_interest(conversation)
        
        serializer = ExpressInterestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # If developer included a message, we'll store it but not deliver until accepted
        intro_message = serializer.validated_data.get('message', '')
        if intro_message:
            conversation.metadata['pending_intro_message'] = intro_message
            conversation.save(update_fields=['metadata'])
        
        return Response({
            'status': 'Interest expressed successfully',
            'conversation_id': conversation.id,
            'state': conversation.state,
            'message': 'The company has been notified of your interest.',
        }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """Get total unread message count."""
        try:
            developer = request.user.developer_profile
        except Exception:
            return Response({'count': 0})
        
        count = HiringConversation.objects.filter(
            developer=developer,
            developer_unread_count__gt=0,
        ).exclude(
            state__in=ConversationState.TERMINAL_STATES
        ).count()
        
        total_unread = HiringConversation.objects.filter(
            developer=developer,
        ).exclude(
            state__in=ConversationState.TERMINAL_STATES
        ).values_list('developer_unread_count', flat=True)
        
        return Response({
            'conversations_with_unread': count,
            'total_unread_messages': sum(total_unread),
        })

    def _get_message_blocked_reason(self, conversation, user_type):
        """Get reason why messaging is blocked."""
        state_reasons = {
            ConversationState.PENDING_SHORTLIST: 'Waiting for company to initiate contact',
            ConversationState.PENDING_INTEREST: 'Express interest first to enable messaging',
            ConversationState.PENDING_ACCEPTANCE: 'Waiting for company to accept your interest',
            ConversationState.REJECTED: 'This opportunity has been declined',
            ConversationState.HIRED: 'This position has been filled',
            ConversationState.CLOSED: 'This conversation has been closed',
            ConversationState.ARCHIVED: 'This conversation has been archived',
        }
        return state_reasons.get(conversation.state, 'Messaging is not available')

    def _notify_company_of_message(self, conversation, message):
        """Send notification to company about new message."""
        try:
            from apps.conversations.tasks import send_conversation_message_notification
            send_conversation_message_notification.delay(
                conversation_id=conversation.id,
                message_id=message.id,
                recipient_type='company',
            )
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Failed to notify company: {e}")

    def _notify_company_of_interest(self, conversation):
        """Send notification to company about developer interest."""
        try:
            from apps.conversations.tasks import send_interest_notification
            send_interest_notification.delay(conversation_id=conversation.id)
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Failed to notify company of interest: {e}")


class CompanyConversationViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for companies to manage hiring conversations.
    
    Endpoints:
    - GET /conversations/company/ - List all conversations
    - GET /conversations/company/{id}/ - Get conversation details
    - GET /conversations/company/{id}/messages/ - Get all messages
    - POST /conversations/company/{id}/send_message/ - Send message
    - POST /conversations/company/{id}/mark_read/ - Mark messages read
    - POST /conversations/company/{id}/accept_interest/ - Accept developer interest
    - POST /conversations/company/{id}/reject_interest/ - Reject developer interest
    - POST /conversations/company/{id}/update_phase/ - Update hiring phase
    - POST /conversations/company/{id}/close/ - Close conversation
    - POST /conversations/company/{id}/hire/ - Mark as hired
    - POST /conversations/company/shortlist_developer/ - Shortlist a developer
    - GET /conversations/company/interested/ - List developers who expressed interest
    - GET /conversations/company/unread_count/ - Get total unread count
    """
    permission_classes = [permissions.IsAuthenticated, IsCompany]
    pagination_class = ConversationPagination

    def get_serializer_class(self):
        if self.action == 'list':
            return ConversationListSerializer
        if self.action == 'retrieve':
            return ConversationWithMessagesSerializer
        return ConversationDetailSerializer

    def get_queryset(self):
        """Get conversations for the current company."""
        try:
            company = self.request.user.company_profile
        except Exception:
            return HiringConversation.objects.none()
        
        queryset = HiringConversation.objects.filter(
            company=company
        ).select_related('job', 'company', 'developer', 'match')
        
        # Filter by state
        state = self.request.query_params.get('state')
        if state:
            queryset = queryset.filter(state=state)
        
        # Filter by job
        job_id = self.request.query_params.get('job_id')
        if job_id:
            queryset = queryset.filter(job_id=job_id)
        
        # Filter by unread
        unread_only = self.request.query_params.get('unread_only')
        if unread_only == 'true':
            queryset = queryset.filter(company_unread_count__gt=0)
        
        # Filter for pending interest only
        pending_interest = self.request.query_params.get('pending_interest')
        if pending_interest == 'true':
            queryset = queryset.filter(state=ConversationState.PENDING_ACCEPTANCE)
        
        # Exclude terminal states by default
        include_closed = self.request.query_params.get('include_closed', 'false')
        if include_closed.lower() != 'true':
            queryset = queryset.exclude(
                state__in=[ConversationState.CLOSED, ConversationState.ARCHIVED]
            )
        
        return queryset.order_by('-last_message_at', '-updated_at')

    def retrieve(self, request, *args, **kwargs):
        """Get conversation and mark messages as read."""
        instance = self.get_object()
        
        # Verify company owns this conversation
        if instance.company != request.user.company_profile:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        
        # Mark messages as read when viewing
        if instance.company_unread_count > 0:
            instance.mark_read_by('company')
        
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def messages(self, request, pk=None):
        """Get all messages for a conversation."""
        conversation = self.get_object()
        
        if conversation.company != request.user.company_profile:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        
        # Mark as read
        if conversation.company_unread_count > 0:
            conversation.mark_read_by('company')
        
        messages = conversation.messages.order_by('created_at')
        serializer = ConversationMessageSerializer(messages, many=True)
        
        return Response({
            'messages': serializer.data,
            'can_send_message': conversation.can_send_message('company'),
            'message_count': conversation.message_count,
            'state': conversation.state,
        })

    @action(detail=True, methods=['post'])
    def send_message(self, request, pk=None):
        """Send a message in this conversation."""
        conversation = self.get_object()
        
        if conversation.company != request.user.company_profile:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        
        # Check if messaging is allowed
        if not conversation.can_send_message('company'):
            return Response({
                'error': 'Cannot send messages in this conversation',
                'reason': self._get_message_blocked_reason(conversation, 'company'),
                'state': conversation.state,
            }, status=status.HTTP_403_FORBIDDEN)
        
        serializer = ConversationMessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Determine message type
        message_type = serializer.validated_data.get('message_type', 'general')
        if conversation.message_count == 0 and message_type == 'general':
            message_type = 'initial_contact'
        
        # Create message
        message = ConversationMessage.objects.create(
            conversation=conversation,
            sender_type='company',
            message_type=message_type,
            subject=serializer.validated_data.get('subject', ''),
            body=serializer.validated_data['body'],
            metadata=serializer.validated_data.get('metadata', {}),
        )
        
        # Notify developer
        self._notify_developer_of_message(conversation, message)
        
        return Response({
            'message': ConversationMessageSerializer(message).data,
            'status': 'Message sent successfully',
        }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark all messages as read."""
        conversation = self.get_object()
        
        if conversation.company != request.user.company_profile:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        
        count = conversation.mark_read_by('company')
        
        return Response({
            'status': 'Messages marked as read',
            'count': count,
        })

    @action(detail=True, methods=['post'])
    def accept_interest(self, request, pk=None):
        """Accept developer's interest - opens communication (Flow B)."""
        conversation = self.get_object()
        
        if conversation.company != request.user.company_profile:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        
        if conversation.state != ConversationState.PENDING_ACCEPTANCE:
            return Response({
                'error': 'Can only accept pending interest',
                'current_state': conversation.state,
            }, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = AcceptInterestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        intro_message = serializer.validated_data.get('intro_message', '')
        
        if conversation.accept_interest(intro_message=intro_message):
            # Update associated match if exists
            if conversation.match:
                conversation.match.company_status = 'shortlisted'
                conversation.match.save(update_fields=['company_status', 'status', 'updated_at'])
            
            # Notify developer
            self._notify_developer_of_acceptance(conversation)
            
            return Response({
                'status': 'Interest accepted',
                'message': 'Communication channel is now open.',
                'conversation_id': conversation.id,
            })
        
        return Response({
            'error': 'Failed to accept interest',
        }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def reject_interest(self, request, pk=None):
        """Reject developer's interest (Flow B)."""
        conversation = self.get_object()
        
        if conversation.company != request.user.company_profile:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        
        if conversation.state != ConversationState.PENDING_ACCEPTANCE:
            return Response({
                'error': 'Can only reject pending interest',
                'current_state': conversation.state,
            }, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = RejectInterestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        reason = serializer.validated_data.get('reason', '')
        
        if conversation.reject_interest(reason=reason):
            # Update associated match if exists
            if conversation.match:
                conversation.match.company_status = 'rejected'
                conversation.match.save(update_fields=['company_status', 'status', 'updated_at'])
            
            # Notify developer
            self._notify_developer_of_rejection(conversation)
            
            return Response({
                'status': 'Interest rejected',
                'conversation_id': conversation.id,
            })
        
        return Response({
            'error': 'Failed to reject interest',
        }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def update_phase(self, request, pk=None):
        """Update the hiring phase of a conversation."""
        conversation = self.get_object()
        
        if conversation.company != request.user.company_profile:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        
        if conversation.state != ConversationState.ACTIVE:
            return Response({
                'error': 'Can only update phase for active conversations',
            }, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = UpdateHiringPhaseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        old_phase = conversation.hiring_phase
        new_phase = serializer.validated_data['phase']
        
        conversation.hiring_phase = new_phase
        conversation.save(update_fields=['hiring_phase', 'updated_at'])
        
        # Create event
        ConversationEvent.objects.create(
            conversation=conversation,
            event_type='phase_changed',
            actor_type='company',
            metadata={'old_phase': old_phase, 'new_phase': new_phase}
        )
        
        # Create system message if notify is True
        if serializer.validated_data.get('notify', True):
            phase_labels = dict(HiringConversation._meta.get_field('hiring_phase').choices)
            ConversationMessage.create_system_message(
                conversation=conversation,
                message_type='phase_changed',
                body=f"The hiring process has moved to: {phase_labels.get(new_phase, new_phase)}",
                metadata={'phase': new_phase}
            )
            
            # Notify developer
            self._notify_developer_of_phase_change(conversation, new_phase)
        
        return Response({
            'status': 'Phase updated',
            'old_phase': old_phase,
            'new_phase': new_phase,
        })

    @action(detail=True, methods=['post'])
    def close(self, request, pk=None):
        """Close a conversation."""
        conversation = self.get_object()
        
        if conversation.company != request.user.company_profile:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        
        serializer = CloseConversationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        reason = serializer.validated_data.get('reason', '')
        
        if conversation.close_conversation(reason=reason, actor='company'):
            # Update match if exists
            if conversation.match:
                conversation.match.company_status = 'rejected'
                conversation.match.save(update_fields=['company_status', 'status', 'updated_at'])
            
            return Response({
                'status': 'Conversation closed',
                'reason': reason,
            })
        
        return Response({
            'error': 'Failed to close conversation',
        }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def hire(self, request, pk=None):
        """Mark this candidate as hired."""
        conversation = self.get_object()
        
        if conversation.company != request.user.company_profile:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        
        if conversation.mark_hired():
            # Update match if exists
            if conversation.match:
                conversation.match.company_status = 'hired'
                conversation.match.save(update_fields=['company_status', 'status', 'updated_at'])
            
            # Notify developer
            self._notify_developer_of_hire(conversation)
            
            return Response({
                'status': 'Candidate marked as hired',
                'conversation_id': conversation.id,
            })
        
        return Response({
            'error': 'Failed to mark as hired',
        }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def shortlist_developer(self, request):
        """
        Shortlist a developer for a job (Flow A initiation).
        
        Creates a conversation in ACTIVE state with communication open.
        """
        job_id = request.data.get('job_id')
        developer_id = request.data.get('developer_id')
        intro_message = request.data.get('intro_message', '')
        
        if not job_id or not developer_id:
            return Response({
                'error': 'job_id and developer_id are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            company = request.user.company_profile
            job = Job.objects.get(id=job_id, company=company)
        except Job.DoesNotExist:
            return Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)
        
        try:
            developer = Developer.objects.get(id=developer_id)
        except Developer.DoesNotExist:
            return Response({'error': 'Developer not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Check if conversation already exists
        existing = HiringConversation.objects.filter(job=job, developer=developer).first()
        if existing:
            # If pending acceptance, this is company accepting
            if existing.state == ConversationState.PENDING_ACCEPTANCE:
                existing.accept_interest(intro_message=intro_message)
                return Response({
                    'status': 'Interest accepted and shortlisted',
                    'conversation_id': existing.id,
                })
            return Response({
                'error': 'Conversation already exists for this job/developer pair',
                'conversation_id': existing.id,
                'state': existing.state,
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check for associated match
        from apps.matching.models import Match
        match = Match.objects.filter(job=job, developer=developer).first()
        
        # Create conversation
        conversation = HiringConversation.create_from_shortlist(
            job=job,
            developer=developer,
            match=match,
        )
        
        # Update match if exists
        if match:
            match.company_status = 'shortlisted'
            if not match.contacted_at:
                match.contacted_at = timezone.now()
            match.save(update_fields=['company_status', 'contacted_at', 'status', 'updated_at'])
        
        # Send intro message if provided
        if intro_message:
            ConversationMessage.objects.create(
                conversation=conversation,
                sender_type='company',
                message_type='initial_contact',
                body=intro_message,
            )
        
        # Notify developer
        self._notify_developer_of_shortlist(conversation)
        
        return Response({
            'status': 'Developer shortlisted successfully',
            'conversation_id': conversation.id,
            'state': conversation.state,
            'message': 'Communication channel is now open.',
        }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def interested(self, request):
        """Get list of developers who expressed interest (pending acceptance)."""
        try:
            company = request.user.company_profile
        except Exception:
            return Response([])
        
        queryset = HiringConversation.objects.filter(
            company=company,
            state=ConversationState.PENDING_ACCEPTANCE,
            initiation_type=InitiationType.DEVELOPER,
        ).select_related('job', 'developer', 'match').order_by('-created_at')
        
        # Filter by job if specified
        job_id = request.query_params.get('job_id')
        if job_id:
            queryset = queryset.filter(job_id=job_id)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = ConversationListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        
        serializer = ConversationListSerializer(queryset, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """Get total unread message count."""
        try:
            company = request.user.company_profile
        except Exception:
            return Response({'count': 0})
        
        conversations = HiringConversation.objects.filter(
            company=company,
        ).exclude(
            state__in=ConversationState.TERMINAL_STATES
        )
        
        with_unread = conversations.filter(company_unread_count__gt=0).count()
        total_unread = sum(conversations.values_list('company_unread_count', flat=True))
        pending_interest = conversations.filter(
            state=ConversationState.PENDING_ACCEPTANCE
        ).count()
        
        return Response({
            'conversations_with_unread': with_unread,
            'total_unread_messages': total_unread,
            'pending_interest_count': pending_interest,
        })

    def _get_message_blocked_reason(self, conversation, user_type):
        """Get reason why messaging is blocked."""
        state_reasons = {
            ConversationState.PENDING_SHORTLIST: 'Shortlist the developer first to enable messaging',
            ConversationState.PENDING_ACCEPTANCE: 'Accept or reject the developer\'s interest first',
            ConversationState.REJECTED: 'This interest was rejected',
            ConversationState.HIRED: 'This candidate was hired',
            ConversationState.CLOSED: 'This conversation has been closed',
            ConversationState.ARCHIVED: 'This conversation has been archived',
        }
        return state_reasons.get(conversation.state, 'Messaging is not available')

    def _notify_developer_of_message(self, conversation, message):
        """Send notification to developer about new message."""
        try:
            from apps.conversations.tasks import send_conversation_message_notification
            send_conversation_message_notification.delay(
                conversation_id=conversation.id,
                message_id=message.id,
                recipient_type='developer',
            )
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Failed to notify developer: {e}")

    def _notify_developer_of_shortlist(self, conversation):
        """Send notification to developer about being shortlisted."""
        try:
            from apps.conversations.tasks import send_shortlist_notification
            send_shortlist_notification.delay(conversation_id=conversation.id)
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Failed to notify developer of shortlist: {e}")

    def _notify_developer_of_acceptance(self, conversation):
        """Send notification to developer that their interest was accepted."""
        try:
            from apps.conversations.tasks import send_interest_accepted_notification
            send_interest_accepted_notification.delay(conversation_id=conversation.id)
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Failed to notify developer of acceptance: {e}")

    def _notify_developer_of_rejection(self, conversation):
        """Send notification to developer that their interest was rejected."""
        try:
            from apps.conversations.tasks import send_interest_rejected_notification
            send_interest_rejected_notification.delay(conversation_id=conversation.id)
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Failed to notify developer of rejection: {e}")

    def _notify_developer_of_phase_change(self, conversation, new_phase):
        """Send notification to developer about hiring phase change."""
        try:
            from apps.conversations.tasks import send_phase_change_notification
            send_phase_change_notification.delay(
                conversation_id=conversation.id,
                new_phase=new_phase,
            )
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Failed to notify developer of phase change: {e}")

    def _notify_developer_of_hire(self, conversation):
        """Send notification to developer about being hired."""
        try:
            from apps.conversations.tasks import send_hired_notification
            send_hired_notification.delay(conversation_id=conversation.id)
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Failed to notify developer of hire: {e}")
