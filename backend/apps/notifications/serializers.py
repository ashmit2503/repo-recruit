"""Serializers for Notifications app."""

from rest_framework import serializers
from .models import Notification, NotificationBatch, DeviceToken


class NotificationSerializer(serializers.ModelSerializer):
    """Serializer for notifications."""
    
    # Include related object details if available
    job_title = serializers.SerializerMethodField()
    company_name = serializers.SerializerMethodField()
    match_score = serializers.SerializerMethodField()
    
    class Meta:
        model = Notification
        fields = [
            'id', 'notification_type', 'title', 'body', 'link',
            'priority', 'channel', 'metadata',
            'related_match', 'related_job',
            'job_title', 'company_name', 'match_score',
            'is_read', 'is_archived', 'created_at', 'read_at'
        ]
        read_only_fields = fields
    
    def get_job_title(self, obj):
        """Get job title from related job or match."""
        if obj.related_job:
            return obj.related_job.title
        if obj.related_match and obj.related_match.job:
            return obj.related_match.job.title
        return None
    
    def get_company_name(self, obj):
        """Get company name from related job or match."""
        if obj.related_job and obj.related_job.company:
            return obj.related_job.company.name
        if obj.related_match and obj.related_match.job and obj.related_match.job.company:
            return obj.related_match.job.company.name
        return None
    
    def get_match_score(self, obj):
        """Get match score if applicable."""
        if obj.related_match:
            return obj.related_match.match_score
        return None


class NotificationListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for notification lists."""
    
    class Meta:
        model = Notification
        fields = [
            'id', 'notification_type', 'title', 'link',
            'priority', 'is_read', 'created_at'
        ]
        read_only_fields = fields


class NotificationBatchSerializer(serializers.ModelSerializer):
    """Serializer for notification batches."""
    
    class Meta:
        model = NotificationBatch
        fields = [
            'id', 'frequency', 'status', 
            'period_start', 'period_end',
            'notification_count', 'sent_at',
            'created_at'
        ]
        read_only_fields = fields


class DeviceTokenSerializer(serializers.ModelSerializer):
    """Serializer for device tokens (push notifications)."""
    
    class Meta:
        model = DeviceToken
        fields = [
            'id', 'platform', 'token', 
            'device_name', 'device_id',
            'is_active', 'last_used_at', 'created_at'
        ]
        read_only_fields = ['id', 'last_used_at', 'created_at']
    
    def create(self, validated_data):
        """Create or update device token."""
        user = self.context['request'].user
        device_id = validated_data.get('device_id', '')
        
        # If device_id exists, update existing token
        if device_id:
            token, created = DeviceToken.objects.update_or_create(
                user=user,
                device_id=device_id,
                defaults={
                    'platform': validated_data['platform'],
                    'token': validated_data['token'],
                    'device_name': validated_data.get('device_name', ''),
                    'is_active': True,
                }
            )
            return token
        
        # Otherwise create new token
        validated_data['user'] = user
        return super().create(validated_data)


class NotificationPreferencesSerializer(serializers.Serializer):
    """Serializer for notification preferences from users app."""
    
    email_new_match = serializers.BooleanField()
    email_profile_viewed = serializers.BooleanField()
    email_company_contact = serializers.BooleanField()
    email_match_summary = serializers.BooleanField()
    email_frequency = serializers.ChoiceField(
        choices=['immediate', 'daily', 'weekly', 'never']
    )
    push_enabled = serializers.BooleanField()


class MarkReadSerializer(serializers.Serializer):
    """Serializer for marking notifications as read."""
    
    notification_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        allow_empty=True
    )
    mark_all = serializers.BooleanField(default=False)
