"""Serializers for Hiring Conversations."""

from rest_framework import serializers

from apps.jobs.serializers import JobListSerializer
from apps.users.serializers import DeveloperPublicSerializer, CompanyPublicSerializer

from .models import HiringConversation, ConversationMessage, ConversationEvent, ConversationState


# ============================================
# MESSAGE SERIALIZERS
# ============================================

class ConversationMessageSerializer(serializers.ModelSerializer):
    """Serializer for conversation messages."""
    
    sender_name = serializers.SerializerMethodField()
    is_system_message = serializers.SerializerMethodField()
    
    class Meta:
        model = ConversationMessage
        fields = [
            'id', 'sender_type', 'sender_name', 'message_type',
            'subject', 'body', 'metadata',
            'is_read', 'read_at', 'is_system_message',
            'created_at'
        ]
        read_only_fields = fields
    
    def get_sender_name(self, obj):
        """Get display name of sender."""
        if obj.sender_type == 'company':
            return obj.conversation.company.name
        elif obj.sender_type == 'developer':
            dev = obj.conversation.developer
            return dev.full_name or dev.github_username or f"Developer"
        return "System"
    
    def get_is_system_message(self, obj):
        """Check if this is a system-generated message."""
        return obj.sender_type == 'system'


class ConversationMessageCreateSerializer(serializers.Serializer):
    """Serializer for creating conversation messages."""
    
    subject = serializers.CharField(max_length=200, required=False, allow_blank=True)
    body = serializers.CharField(min_length=1, max_length=10000)
    message_type = serializers.ChoiceField(
        choices=[
            ('initial_contact', 'Initial Contact'),
            ('reply', 'Reply'),
            ('general', 'General Message'),
            ('interview_request', 'Interview Request'),
            ('interview_details', 'Interview Details'),
            ('interview_feedback', 'Interview Feedback'),
            ('offer', 'Job Offer'),
            ('offer_response', 'Offer Response'),
            ('offer_negotiation', 'Offer Negotiation'),
        ],
        default='general'
    )
    metadata = serializers.JSONField(required=False, default=dict)
    
    def validate_body(self, value):
        """Validate message body."""
        stripped = value.strip()
        if not stripped:
            raise serializers.ValidationError("Message body cannot be empty")
        return stripped
    
    def validate(self, data):
        """Validate message based on type."""
        message_type = data.get('message_type', 'general')
        
        # Certain message types require subject
        if message_type in ['initial_contact', 'interview_request', 'offer']:
            if not data.get('subject'):
                raise serializers.ValidationError({
                    'subject': f"Subject is required for {message_type.replace('_', ' ')} messages"
                })
        
        return data


# ============================================
# EVENT SERIALIZERS
# ============================================

class ConversationEventSerializer(serializers.ModelSerializer):
    """Serializer for conversation audit events."""
    
    event_label = serializers.SerializerMethodField()
    
    class Meta:
        model = ConversationEvent
        fields = ['id', 'event_type', 'event_label', 'actor_type', 'metadata', 'created_at']
        read_only_fields = fields
    
    def get_event_label(self, obj):
        """Get human-readable event label."""
        return dict(ConversationEvent.EVENT_TYPE_CHOICES).get(obj.event_type, obj.event_type)


# ============================================
# CONVERSATION SERIALIZERS
# ============================================

class ConversationListSerializer(serializers.ModelSerializer):
    """Compact serializer for conversation lists."""
    
    # Job info
    job_id = serializers.IntegerField(source='job.id', read_only=True)
    job_title = serializers.CharField(source='job.title', read_only=True)
    job_slug = serializers.CharField(source='job.slug', read_only=True)
    
    # Company info  
    company_name = serializers.CharField(source='company.name', read_only=True)
    company_logo = serializers.ImageField(source='company.logo', read_only=True)
    
    # Developer info
    developer_id = serializers.IntegerField(source='developer.id', read_only=True)
    developer_name = serializers.SerializerMethodField()
    developer_avatar = serializers.URLField(source='developer.github_avatar_url', read_only=True)
    
    # State info
    state_label = serializers.SerializerMethodField()
    can_message = serializers.SerializerMethodField()
    
    # Last message preview
    last_message_preview = serializers.SerializerMethodField()
    
    class Meta:
        model = HiringConversation
        fields = [
            'id', 'job_id', 'job_title', 'job_slug',
            'company_name', 'company_logo',
            'developer_id', 'developer_name', 'developer_avatar',
            'state', 'state_label', 'initiation_type', 'hiring_phase',
            'message_count', 'developer_unread_count', 'company_unread_count',
            'last_message_at', 'last_message_by', 'last_message_preview',
            'can_message', 'created_at'
        ]
    
    def get_developer_name(self, obj):
        return obj.developer.full_name or obj.developer.github_username or f"Developer"
    
    def get_state_label(self, obj):
        return dict(ConversationState.CHOICES).get(obj.state, obj.state)
    
    def get_can_message(self, obj):
        """Check if current user can send messages."""
        request = self.context.get('request')
        if not request or not request.user:
            return False
        
        if request.user.is_company:
            return obj.can_send_message('company')
        elif request.user.is_developer:
            return obj.can_send_message('developer')
        return False
    
    def get_last_message_preview(self, obj):
        """Get preview of last message."""
        last_msg = obj.messages.order_by('-created_at').first()
        if not last_msg:
            return None
        body = last_msg.body
        if len(body) > 100:
            body = body[:100] + '...'
        return {
            'body': body,
            'sender_type': last_msg.sender_type,
            'created_at': last_msg.created_at.isoformat(),
        }


class ConversationDetailSerializer(serializers.ModelSerializer):
    """Full serializer for conversation detail view."""
    
    # Full job details
    job = JobListSerializer(read_only=True)
    
    # Company details
    company = CompanyPublicSerializer(read_only=True)
    
    # Developer details
    developer = DeveloperPublicSerializer(read_only=True)
    
    # Match score if available
    match_score = serializers.SerializerMethodField()
    matching_skills = serializers.SerializerMethodField()
    
    # State info
    state_label = serializers.SerializerMethodField()
    hiring_phase_label = serializers.SerializerMethodField()
    
    # Permissions
    can_message = serializers.SerializerMethodField()
    can_company_act = serializers.BooleanField(read_only=True)
    can_developer_act = serializers.BooleanField(read_only=True)
    
    # Unread count for current user
    unread_count = serializers.SerializerMethodField()
    
    class Meta:
        model = HiringConversation
        fields = [
            'id', 'job', 'company', 'developer',
            'match_score', 'matching_skills',
            'state', 'state_label', 'initiation_type',
            'hiring_phase', 'hiring_phase_label',
            'message_count', 'developer_unread_count', 'company_unread_count',
            'unread_count',
            'last_message_at', 'last_message_by',
            'can_message', 'can_company_act', 'can_developer_act',
            'communication_opened_at', 'interest_expressed_at', 
            'shortlisted_at', 'closed_at', 'close_reason',
            'created_at', 'updated_at'
        ]
    
    def get_match_score(self, obj):
        if obj.match:
            return obj.match.match_score
        return None
    
    def get_matching_skills(self, obj):
        if obj.match:
            return obj.match.matching_skills
        return []
    
    def get_state_label(self, obj):
        return dict(ConversationState.CHOICES).get(obj.state, obj.state)
    
    def get_hiring_phase_label(self, obj):
        phases = dict(HiringConversation._meta.get_field('hiring_phase').choices)
        return phases.get(obj.hiring_phase, obj.hiring_phase)
    
    def get_can_message(self, obj):
        request = self.context.get('request')
        if not request or not request.user:
            return False
        
        if request.user.is_company:
            return obj.can_send_message('company')
        elif request.user.is_developer:
            return obj.can_send_message('developer')
        return False
    
    def get_unread_count(self, obj):
        """Get unread count for current user."""
        request = self.context.get('request')
        if not request or not request.user:
            return 0
        
        if request.user.is_company:
            return obj.company_unread_count
        elif request.user.is_developer:
            return obj.developer_unread_count
        return 0


class ConversationWithMessagesSerializer(ConversationDetailSerializer):
    """Conversation with all messages included."""
    
    messages = ConversationMessageSerializer(many=True, read_only=True)
    recent_events = serializers.SerializerMethodField()
    
    class Meta(ConversationDetailSerializer.Meta):
        fields = ConversationDetailSerializer.Meta.fields + ['messages', 'recent_events']
    
    def get_recent_events(self, obj):
        """Get recent significant events for timeline display."""
        events = obj.events.exclude(event_type='message_sent').order_by('-created_at')[:10]
        return ConversationEventSerializer(events, many=True).data


# ============================================
# ACTION SERIALIZERS
# ============================================

class ExpressInterestSerializer(serializers.Serializer):
    """Serializer for developer expressing interest."""
    
    message = serializers.CharField(
        required=False,
        max_length=2000,
        allow_blank=True,
        help_text="Optional message to include with interest expression"
    )


class AcceptInterestSerializer(serializers.Serializer):
    """Serializer for company accepting developer interest."""
    
    intro_message = serializers.CharField(
        required=False,
        max_length=5000,
        allow_blank=True,
        help_text="Optional introductory message to send to developer"
    )


class RejectInterestSerializer(serializers.Serializer):
    """Serializer for company rejecting developer interest."""
    
    reason = serializers.CharField(
        required=False,
        max_length=500,
        allow_blank=True,
        help_text="Optional reason for rejection (shown to developer)"
    )


class CloseConversationSerializer(serializers.Serializer):
    """Serializer for closing a conversation."""
    
    reason = serializers.CharField(
        required=False,
        max_length=500,
        allow_blank=True,
        help_text="Reason for closing the conversation"
    )


class UpdateHiringPhaseSerializer(serializers.Serializer):
    """Serializer for updating hiring phase."""
    
    phase = serializers.ChoiceField(
        choices=[
            ('initial', 'Initial Contact'),
            ('screening', 'Screening'),
            ('technical', 'Technical Interview'),
            ('final', 'Final Interview'),
            ('offer', 'Offer Stage'),
            ('negotiation', 'Negotiation'),
            ('completed', 'Completed'),
        ]
    )
    notify = serializers.BooleanField(
        default=True,
        help_text="Whether to notify the developer of phase change"
    )
