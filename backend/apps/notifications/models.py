"""
Notification models for RepoRecruit.

Provides a comprehensive notification system with:
- Multiple notification types and priorities
- Multi-channel delivery (in-app, email, push)
- Batch/digest support for email notifications
- Real-time delivery via WebSockets
"""

from django.conf import settings
from django.db import models


class Notification(models.Model):
    """
    User notification with multi-channel delivery support.
    
    Notifications can be delivered via multiple channels (in-app, email, push)
    and support priority levels for proper ordering and urgency handling.
    """

    TYPE_CHOICES = [
        # Match-related
        ('match_found', 'High-Quality Match Found'),
        ('match_summary', 'Weekly Match Summary'),
        ('match_updated', 'Match Status Updated'),
        
        # Profile-related
        ('profile_viewed', 'Company Viewed Profile'),
        ('analysis_complete', 'Profile Analysis Completed'),
        ('analysis_started', 'Profile Analysis Started'),
        
        # Communication
        ('contacted', 'Company Contacted You'),
        ('message_received', 'New Message Received'),
        ('message', 'New Message'),
        ('developer_interested', 'Developer Marked Interested'),
        ('developer_responded', 'Developer Responded'),
        
        # Job-related
        ('job_posted', 'New Job Posted'),
        ('job_updated', 'Job Updated'),
        ('job_closed', 'Job Closed'),
        ('application_received', 'Application Received'),
        ('application_status', 'Application Status Changed'),
        
        # Interview/Offer
        ('interview_scheduled', 'Interview Scheduled'),
        ('interview_reminder', 'Interview Reminder'),
        ('offer_extended', 'Offer Extended'),
        ('offer_accepted', 'Offer Accepted'),
        ('offer_declined', 'Offer Declined'),
        
        # System
        ('system_announcement', 'System Announcement'),
        ('account_update', 'Account Update'),
    ]

    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('normal', 'Normal'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]

    CHANNEL_CHOICES = [
        ('in_app', 'In-App Only'),
        ('email', 'Email'),
        ('push', 'Push Notification'),
        ('all', 'All Channels'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )

    notification_type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    title = models.CharField(max_length=200)
    body = models.TextField()
    link = models.CharField(max_length=500, blank=True)  # Relative URL
    
    # Priority for ordering and urgency
    priority = models.CharField(
        max_length=10, 
        choices=PRIORITY_CHOICES, 
        default='normal',
        db_index=True
    )
    
    # Delivery channel tracking
    channel = models.CharField(
        max_length=10,
        choices=CHANNEL_CHOICES,
        default='all'
    )

    # Related objects using ForeignKeys for better integrity
    related_match = models.ForeignKey(
        'matching.Match',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications'
    )
    related_job = models.ForeignKey(
        'jobs.Job',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications'
    )
    
    # Additional metadata as JSON (flexible for different notification types)
    metadata = models.JSONField(default=dict, blank=True)

    # Status tracking
    is_read = models.BooleanField(default=False)
    is_archived = models.BooleanField(default=False)
    
    # Delivery status
    email_sent = models.BooleanField(default=False)
    email_sent_at = models.DateTimeField(null=True, blank=True)
    push_sent = models.BooleanField(default=False)
    push_sent_at = models.DateTimeField(null=True, blank=True)
    websocket_sent = models.BooleanField(default=False)
    
    # Batch reference (for digest emails)
    batch = models.ForeignKey(
        'NotificationBatch',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['user', 'is_read']),
            models.Index(fields=['user', 'priority', '-created_at']),
            models.Index(fields=['user', 'notification_type']),
            models.Index(fields=['email_sent', 'created_at']),
        ]

    def __str__(self):
        return f"{self.notification_type}: {self.title}"
    
    @property
    def is_urgent(self):
        """Check if notification requires immediate attention."""
        return self.priority in ('high', 'urgent')


class NotificationBatch(models.Model):
    """
    Batch container for digest emails.
    
    Groups multiple notifications together for sending as a single digest email
    based on user's email_frequency preference (daily/weekly).
    """

    FREQUENCY_CHOICES = [
        ('daily', 'Daily Digest'),
        ('weekly', 'Weekly Digest'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('sent', 'Sent'),
        ('failed', 'Failed'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notification_batches'
    )
    
    frequency = models.CharField(max_length=10, choices=FREQUENCY_CHOICES)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')
    
    # Batch period
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    
    # Processing info
    notification_count = models.IntegerField(default=0)
    sent_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'notification_batches'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['status', 'period_end']),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.frequency} batch ({self.status})"


class NotificationTemplate(models.Model):
    """
    Reusable notification templates.
    
    Allows customization of notification content for different types
    without code changes.
    """

    notification_type = models.CharField(
        max_length=30,
        choices=Notification.TYPE_CHOICES,
        unique=True
    )
    
    # Template content with placeholders
    title_template = models.CharField(max_length=200)
    body_template = models.TextField()
    email_subject_template = models.CharField(max_length=200, blank=True)
    email_body_template = models.TextField(blank=True)
    
    # Default settings
    default_priority = models.CharField(
        max_length=10,
        choices=Notification.PRIORITY_CHOICES,
        default='normal'
    )
    default_channel = models.CharField(
        max_length=10,
        choices=Notification.CHANNEL_CHOICES,
        default='all'
    )
    
    # Control flags
    is_active = models.BooleanField(default=True)
    can_be_batched = models.BooleanField(default=True)  # Can be included in digests
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'notification_templates'

    def __str__(self):
        return f"Template: {self.notification_type}"
    
    def render_title(self, context: dict) -> str:
        """Render title with context variables."""
        try:
            return self.title_template.format(**context)
        except KeyError:
            return self.title_template
    
    def render_body(self, context: dict) -> str:
        """Render body with context variables."""
        try:
            return self.body_template.format(**context)
        except KeyError:
            return self.body_template


class DeviceToken(models.Model):
    """
    Push notification device tokens.
    
    Stores device tokens for web push and mobile push notifications.
    """

    PLATFORM_CHOICES = [
        ('web', 'Web Push'),
        ('ios', 'iOS'),
        ('android', 'Android'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='device_tokens'
    )
    
    platform = models.CharField(max_length=10, choices=PLATFORM_CHOICES)
    token = models.TextField()  # Push subscription JSON for web, device token for mobile
    
    # Device info
    device_name = models.CharField(max_length=100, blank=True)
    device_id = models.CharField(max_length=255, blank=True)  # Unique device identifier
    
    # Status
    is_active = models.BooleanField(default=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'device_tokens'
        unique_together = ['user', 'device_id']
        indexes = [
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['platform', 'is_active']),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.platform} ({self.device_name or 'Unknown'})"
