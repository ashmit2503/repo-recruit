"""Serializers for Matching app."""

from rest_framework import serializers

from apps.jobs.serializers import JobListSerializer, JobSerializer
from apps.users.serializers import DeveloperPublicSerializer
from apps.repositories.serializers import RepositoryListSerializer

from .models import Match, MatchMessage, MatchCommunicationEvent, ContactMessage


# ============================================
# MATCH MESSAGE SERIALIZERS
# ============================================

class MatchMessageSerializer(serializers.ModelSerializer):
    """Serializer for match messages."""
    
    sender_name = serializers.SerializerMethodField()
    
    class Meta:
        model = MatchMessage
        fields = [
            'id', 'sender_type', 'sender_name', 'message_type',
            'subject', 'body', 'metadata',
            'is_read', 'read_at', 'created_at'
        ]
        read_only_fields = [
            'id', 'sender_type', 'sender_name', 'message_type',
            'is_read', 'read_at', 'created_at'
        ]
    
    def get_sender_name(self, obj):
        """Get the name of the sender."""
        if obj.sender_type == 'company':
            return obj.match.job.company.name
        else:
            dev = obj.match.developer
            return dev.github_username or f"Developer #{dev.id}"


class MatchMessageCreateSerializer(serializers.Serializer):
    """Serializer for creating match messages."""
    
    subject = serializers.CharField(max_length=200, required=False, allow_blank=True)
    body = serializers.CharField(min_length=10, max_length=5000)
    message_type = serializers.ChoiceField(
        choices=[
            ('initial_contact', 'Initial Contact'),
            ('reply', 'Reply'),
            ('interview_request', 'Interview Request'),
            ('interview_details', 'Interview Details'),
            ('offer', 'Job Offer'),
            ('offer_response', 'Offer Response'),
            ('general', 'General Message'),
        ],
        default='general'
    )
    metadata = serializers.JSONField(required=False, default=dict)
    
    def validate_body(self, value):
        """Validate message body is not empty/spam."""
        if value.strip().lower() in ['test', 'hi', 'hello', 'hey', '.']:
            raise serializers.ValidationError("Please provide a meaningful message")
        return value
    
    def validate(self, data):
        """Validate message based on type."""
        message_type = data.get('message_type', 'general')
        
        # Initial contact and interview requests should have subjects
        if message_type in ['initial_contact', 'interview_request', 'offer']:
            if not data.get('subject'):
                raise serializers.ValidationError({
                    'subject': f"Subject is required for {message_type.replace('_', ' ')} messages"
                })
        
        return data


class MatchCommunicationEventSerializer(serializers.ModelSerializer):
    """Serializer for communication events (audit trail)."""
    
    class Meta:
        model = MatchCommunicationEvent
        fields = ['id', 'event_type', 'actor_type', 'metadata', 'created_at']
        read_only_fields = fields


# ============================================
# COMMUNICATION STATE MIXIN
# ============================================

class CommunicationStateMixin(serializers.Serializer):
    """Mixin to add communication state fields to Match serializers."""
    
    communication_opened_at = serializers.DateTimeField(read_only=True)
    last_message_at = serializers.DateTimeField(read_only=True)
    message_count = serializers.IntegerField(read_only=True)
    is_communication_open = serializers.BooleanField(read_only=True)
    can_communicate = serializers.BooleanField(read_only=True)


# ============================================
# MATCH SERIALIZERS
# ============================================


class MatchListSerializer(serializers.ModelSerializer):
    """Compact match serializer for lists (developer view)."""
    
    job_title = serializers.CharField(source='job.title', read_only=True)
    company_name = serializers.CharField(source='job.company.name', read_only=True)
    company_logo = serializers.ImageField(source='job.company.logo', read_only=True)
    location = serializers.CharField(source='job.location', read_only=True)
    remote_option = serializers.CharField(source='job.remote_option', read_only=True)
    salary_range_display = serializers.CharField(source='job.salary_range_display', read_only=True)
    experience_level = serializers.CharField(source='job.experience_level', read_only=True)
    is_high_quality = serializers.BooleanField(read_only=True)
    
    # Communication state
    has_messages = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    last_message_at = serializers.DateTimeField(read_only=True)
    
    class Meta:
        model = Match
        fields = [
            'id', 'job_title', 'company_name', 'company_logo',
            'location', 'remote_option', 'salary_range_display', 'experience_level',
            'match_score', 'matching_skills', 'missing_skills',
            'developer_status', 'company_status', 'status',
            'is_high_quality', 'created_at', 'viewed_at',
            # Communication fields
            'has_messages', 'unread_count', 'last_message_at'
        ]
    
    def get_has_messages(self, obj):
        return obj.message_count > 0
    
    def get_unread_count(self, obj):
        """Return unread count based on who is viewing."""
        request = self.context.get('request')
        if request and hasattr(request.user, 'developer'):
            return obj.developer_unread_count
        return obj.company_unread_count


class MatchSerializer(serializers.ModelSerializer):
    """Standard serializer for Match model (developer view)."""
    
    job = JobListSerializer(read_only=True)
    relevant_projects = serializers.SerializerMethodField()
    is_high_quality = serializers.BooleanField(read_only=True)
    is_mutual_interest = serializers.BooleanField(read_only=True)
    
    # Communication state
    is_communication_open = serializers.BooleanField(read_only=True)
    can_communicate = serializers.BooleanField(read_only=True)
    can_send_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Match
        fields = [
            'id', 'job', 'match_score',
            'skill_overlap_score', 'experience_score', 'location_score',
            'project_relevance_score', 'salary_score',
            'matching_skills', 'missing_skills',
            'relevant_projects', 'explanation',
            'developer_status', 'company_status', 'status',
            'is_high_quality', 'is_mutual_interest',
            'created_at', 'viewed_at', 'contacted_at',
            # Communication fields
            'is_communication_open', 'can_communicate', 'can_send_message',
            'communication_opened_at', 'last_message_at', 'message_count', 'unread_count'
        ]
        read_only_fields = fields

    def get_relevant_projects(self, obj):
        from apps.repositories.models import Repository
        if not obj.relevant_project_ids:
            return []
        repos = Repository.objects.filter(id__in=obj.relevant_project_ids)
        return RepositoryListSerializer(repos, many=True).data
    
    def get_can_send_message(self, obj):
        """Check if the current user can send a message."""
        request = self.context.get('request')
        if request and hasattr(request.user, 'developer'):
            return obj.can_developer_send_message()
        return obj.can_company_send_message()
    
    def get_unread_count(self, obj):
        """Return unread count based on who is viewing."""
        request = self.context.get('request')
        if request and hasattr(request.user, 'developer'):
            return obj.developer_unread_count
        return obj.company_unread_count


class MatchDetailSerializer(MatchSerializer):
    """Detailed serializer with full job info (developer view)."""
    
    job = JobSerializer(read_only=True)
    score_breakdown = serializers.SerializerMethodField()
    
    class Meta(MatchSerializer.Meta):
        fields = MatchSerializer.Meta.fields + ['score_breakdown']
    
    def get_score_breakdown(self, obj):
        """Return detailed score breakdown."""
        return {
            'skills': {
                'score': round(obj.skill_overlap_score * 100, 1),
                'weight': 50,
                'contribution': round(obj.skill_overlap_score * 50, 1),
                'matching_count': len(obj.matching_skills),
                'missing_count': len(obj.missing_skills),
            },
            'experience': {
                'score': round(obj.experience_score * 100, 1),
                'weight': 15,
                'contribution': round(obj.experience_score * 15, 1),
            },
            'location': {
                'score': round(obj.location_score * 100, 1),
                'weight': 15,
                'contribution': round(obj.location_score * 15, 1),
            },
            'projects': {
                'score': round(obj.project_relevance_score * 100, 1),
                'weight': 10,
                'contribution': round(obj.project_relevance_score * 10, 1),
                'relevant_count': len(obj.relevant_project_ids),
            },
            'salary': {
                'score': round(obj.salary_score * 100, 1),
                'weight': 10,
                'contribution': round(obj.salary_score * 10, 1),
            },
        }


class MatchCompanySerializer(serializers.ModelSerializer):
    """Match serializer for company view (shows developer info)."""
    
    developer = DeveloperPublicSerializer(read_only=True)
    job_title = serializers.CharField(source='job.title', read_only=True)
    is_high_quality = serializers.BooleanField(read_only=True)
    is_mutual_interest = serializers.BooleanField(read_only=True)
    relevant_projects = serializers.SerializerMethodField()
    
    # Communication state
    is_communication_open = serializers.BooleanField(read_only=True)
    can_communicate = serializers.BooleanField(read_only=True)
    can_send_message = serializers.SerializerMethodField()
    unread_count = serializers.IntegerField(source='company_unread_count', read_only=True)
    
    class Meta:
        model = Match
        fields = [
            'id', 'developer', 'job_title', 'match_score',
            'skill_overlap_score', 'experience_score', 'location_score',
            'project_relevance_score', 'salary_score',
            'matching_skills', 'missing_skills',
            'relevant_projects', 'explanation',
            'developer_status', 'company_status', 'status',
            'company_notes', 'is_high_quality', 'is_mutual_interest',
            'created_at', 'developer_responded_at', 'contacted_at',
            'interview_scheduled_at',
            # Communication fields
            'is_communication_open', 'can_communicate', 'can_send_message',
            'communication_opened_at', 'last_message_at', 'message_count', 'unread_count'
        ]
    
    def get_relevant_projects(self, obj):
        from apps.repositories.models import Repository
        if not obj.relevant_project_ids:
            return []
        repos = Repository.objects.filter(id__in=obj.relevant_project_ids)
        return RepositoryListSerializer(repos, many=True).data
    
    def get_can_send_message(self, obj):
        """Company can send if communication is allowed."""
        return obj.can_company_send_message()


class MatchStatusUpdateSerializer(serializers.Serializer):
    """Serializer for updating match status."""
    
    status = serializers.ChoiceField(choices=[
        ('interested', 'Interested'),
        ('not_interested', 'Not Interested'),
    ])


class ContactMessageSerializer(serializers.ModelSerializer):
    """
    DEPRECATED: Use MatchMessageSerializer instead.
    Kept for migration compatibility.
    """
    
    class Meta:
        model = ContactMessage
        fields = ['id', 'subject', 'body', 'is_read', 'read_at', 'created_at']
        read_only_fields = ['id', 'is_read', 'read_at', 'created_at']


class ContactMessageCreateSerializer(serializers.Serializer):
    """
    DEPRECATED: Use MatchMessageCreateSerializer instead.
    Kept for backward compatibility.
    """
    
    subject = serializers.CharField(max_length=200, min_length=3)
    body = serializers.CharField(min_length=10, max_length=5000)
    
    def validate_subject(self, value):
        """Validate subject is not generic spam."""
        spam_subjects = ['test', 'hi', 'hello', 'hey']
        if value.lower().strip() in spam_subjects:
            raise serializers.ValidationError("Please provide a more descriptive subject")
        return value


# ============================================
# MATCH DETAIL WITH MESSAGES
# ============================================

class MatchDetailWithMessagesSerializer(MatchDetailSerializer):
    """Match detail serializer that includes recent messages."""
    
    recent_messages = serializers.SerializerMethodField()
    communication_events = serializers.SerializerMethodField()
    can_send_message = serializers.SerializerMethodField()
    
    class Meta(MatchDetailSerializer.Meta):
        fields = MatchDetailSerializer.Meta.fields + [
            'recent_messages', 'communication_events', 'can_send_message'
        ]
    
    def get_recent_messages(self, obj):
        """Get the most recent messages for this match."""
        messages = obj.match_messages.order_by('-created_at')[:20]
        return MatchMessageSerializer(messages, many=True).data
    
    def get_communication_events(self, obj):
        """Get recent communication events."""
        events = obj.communication_events.order_by('-created_at')[:10]
        return MatchCommunicationEventSerializer(events, many=True).data
    
    def get_can_send_message(self, obj):
        """Check if the current user can send a message."""
        request = self.context.get('request')
        if request and hasattr(request.user, 'developer'):
            return obj.can_developer_send_message()
        return obj.can_company_send_message()
