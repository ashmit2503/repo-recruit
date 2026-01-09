"""
Match models for RepoRecruit.

This module implements the Match-Centric Communication System where all
communication is tied to a specific Match (job + company + developer).
"""

from django.db import models
from django.utils import timezone

from apps.users.models import Developer
from apps.jobs.models import Job


class Match(models.Model):
    """
    A match between a developer and a job.
    Created by the matching algorithm.
    
    Communication is always bound to a Match - there is no generic messaging.
    All messages, events, and hiring workflows flow through this model.
    """

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('viewed', 'Viewed'),
        ('interested', 'Interested'),
        ('not_interested', 'Not Interested'),
        ('contacted', 'Contacted'),
        ('interviewing', 'Interviewing'),
        ('offered', 'Offer Extended'),
        ('hired', 'Hired'),
        ('declined', 'Declined'),
    ]

    developer = models.ForeignKey(
        Developer,
        on_delete=models.CASCADE,
        related_name='matches'
    )
    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name='matches'
    )

    # Overall match score (0-100)
    match_score = models.IntegerField(default=0, db_index=True)

    # Score breakdown (0.0 - 1.0)
    skill_overlap_score = models.FloatField(default=0.0)
    experience_score = models.FloatField(default=0.0)
    location_score = models.FloatField(default=0.0)
    project_relevance_score = models.FloatField(default=0.0)
    salary_score = models.FloatField(default=0.0)

    # Skill analysis
    matching_skills = models.JSONField(default=list)
    missing_skills = models.JSONField(default=list)

    # Relevant projects
    relevant_project_ids = models.JSONField(default=list)

    # AI-generated explanation
    explanation = models.TextField(blank=True)

    # Developer status (what the developer thinks)
    developer_status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('interested', 'Interested'),
            ('not_interested', 'Not Interested'),
            ('applied', 'Applied'),
        ],
        default='pending'
    )

    # Company status (what the company thinks)
    company_status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('shortlisted', 'Shortlisted'),
            ('contacted', 'Contacted'),
            ('interviewing', 'Interviewing'),
            ('offered', 'Offer Extended'),
            ('rejected', 'Rejected'),
            ('hired', 'Hired'),
        ],
        default='pending'
    )

    # Overall status (computed from developer_status and company_status)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    # Notes from company
    company_notes = models.TextField(blank=True)

    # ============================================
    # COMMUNICATION STATE
    # ============================================
    
    # When communication was first opened (first message sent)
    communication_opened_at = models.DateTimeField(null=True, blank=True)
    
    # When the last message was sent (for sorting)
    last_message_at = models.DateTimeField(null=True, blank=True)
    
    # Unread message counts for each party
    developer_unread_count = models.PositiveIntegerField(default=0)
    company_unread_count = models.PositiveIntegerField(default=0)
    
    # Total message count (for quick access)
    message_count = models.PositiveIntegerField(default=0)

    # ============================================
    # TIMESTAMPS
    # ============================================
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    viewed_at = models.DateTimeField(null=True, blank=True)
    developer_responded_at = models.DateTimeField(null=True, blank=True)
    contacted_at = models.DateTimeField(null=True, blank=True)
    interview_scheduled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'matches'
        verbose_name = 'Match'
        verbose_name_plural = 'Matches'
        unique_together = ['developer', 'job']
        ordering = ['-match_score', '-created_at']
        indexes = [
            models.Index(fields=['developer', '-match_score']),
            models.Index(fields=['job', '-match_score']),
            models.Index(fields=['status']),
            models.Index(fields=['developer_status']),
            models.Index(fields=['company_status']),
            models.Index(fields=['created_at']),
            models.Index(fields=['last_message_at']),
            models.Index(fields=['developer_unread_count']),
            models.Index(fields=['company_unread_count']),
        ]

    def __str__(self):
        username = self.developer.github_username or f"Dev#{self.developer.id}"
        return f"{username} <-> {self.job.title} ({self.match_score}%)"
    
    def update_overall_status(self):
        """Update overall status based on developer and company statuses."""
        # Priority order for status determination
        if self.company_status == 'hired':
            self.status = 'hired'
        elif self.company_status == 'offered':
            self.status = 'offered'
        elif self.developer_status == 'not_interested' or self.company_status == 'rejected':
            self.status = 'declined'
        elif self.company_status == 'interviewing':
            self.status = 'interviewing'
        elif self.company_status == 'contacted':
            self.status = 'contacted'
        elif self.developer_status == 'interested' or self.company_status == 'shortlisted':
            self.status = 'interested'
        elif self.viewed_at:
            self.status = 'viewed'
        else:
            self.status = 'pending'
    
    def save(self, *args, **kwargs):
        # Auto-update overall status
        self.update_overall_status()
        super().save(*args, **kwargs)
    
    @property
    def is_high_quality(self):
        """Check if this is a high-quality match (80%+)."""
        return self.match_score >= 80
    
    @property
    def is_mutual_interest(self):
        """Check if both developer and company have shown interest."""
        dev_interested = self.developer_status == 'interested'
        company_interested = self.company_status in ['shortlisted', 'contacted', 'interviewing', 'offered']
        return dev_interested and company_interested
    
    @property
    def is_communication_open(self):
        """Check if communication channel is currently open."""
        return self.communication_opened_at is not None and self.can_communicate
    
    @property
    def can_communicate(self):
        """
        Check if communication is allowed on this match.
        
        Communication is closed when:
        - Developer marked not_interested
        - Company rejected the match
        - Match is hired (completed)
        """
        closed_dev_statuses = ['not_interested']
        closed_company_statuses = ['rejected', 'hired']
        
        if self.developer_status in closed_dev_statuses:
            return False
        if self.company_status in closed_company_statuses:
            return False
        return True
    
    def can_company_send_message(self):
        """
        Check if the company can send a message.
        
        Companies can message any match that isn't closed.
        """
        return self.can_communicate
    
    def can_developer_send_message(self):
        """
        Check if the developer can send a message.
        
        Developers can message when:
        - Communication is open AND
        - (Company has contacted them OR developer expressed interest)
        """
        if not self.can_communicate:
            return False
        
        # Developer can respond if company contacted
        if self.company_status in ['contacted', 'interviewing', 'offered']:
            return True
        
        # Developer can initiate if they expressed interest
        if self.developer_status == 'interested':
            return True
        
        return False
    
    def open_communication(self):
        """Mark communication as opened (called on first message)."""
        if not self.communication_opened_at:
            self.communication_opened_at = timezone.now()
            self.save(update_fields=['communication_opened_at'])
    
    def update_message_stats(self, sender_type: str):
        """
        Update message statistics after a new message.
        
        Args:
            sender_type: 'company' or 'developer'
        """
        self.message_count += 1
        self.last_message_at = timezone.now()
        
        # Increment unread count for the recipient
        if sender_type == 'company':
            self.developer_unread_count += 1
        else:
            self.company_unread_count += 1
        
        self.save(update_fields=[
            'message_count', 'last_message_at',
            'developer_unread_count', 'company_unread_count'
        ])
    
    def mark_messages_read(self, reader_type: str):
        """
        Mark all messages as read for a party.
        
        Args:
            reader_type: 'company' or 'developer'
        """
        if reader_type == 'company':
            self.company_unread_count = 0
        else:
            self.developer_unread_count = 0
        
        self.save(update_fields=['developer_unread_count', 'company_unread_count'])


class MatchMessage(models.Model):
    """
    A message within a Match context.
    
    This replaces the old ContactMessage model with bidirectional messaging.
    Every message is tied to a Match and triggers workflow events.
    """
    
    SENDER_TYPE_CHOICES = [
        ('company', 'Company'),
        ('developer', 'Developer'),
    ]
    
    MESSAGE_TYPE_CHOICES = [
        ('initial_contact', 'Initial Contact'),
        ('reply', 'Reply'),
        ('interview_request', 'Interview Request'),
        ('interview_details', 'Interview Details'),
        ('offer', 'Job Offer'),
        ('offer_response', 'Offer Response'),
        ('general', 'General Message'),
        ('system', 'System Message'),
    ]
    
    match = models.ForeignKey(
        Match,
        on_delete=models.CASCADE,
        related_name='match_messages'
    )
    
    # Who sent this message
    sender_type = models.CharField(
        max_length=20,
        choices=SENDER_TYPE_CHOICES
    )
    
    # Type of message (affects workflow)
    message_type = models.CharField(
        max_length=20,
        choices=MESSAGE_TYPE_CHOICES,
        default='general'
    )
    
    # Message content
    subject = models.CharField(max_length=200, blank=True)
    body = models.TextField()
    
    # Read tracking
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata (for special message types)
    metadata = models.JSONField(default=dict, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'match_messages'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['match', 'created_at']),
            models.Index(fields=['match', 'sender_type']),
            models.Index(fields=['match', 'is_read']),
        ]
    
    def __str__(self):
        return f"{self.sender_type} message on {self.match} ({self.message_type})"
    
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        if is_new:
            # Open communication if this is the first message
            self.match.open_communication()
            
            # Update match message stats
            self.match.update_message_stats(self.sender_type)
            
            # Trigger workflow changes based on message type
            self._trigger_workflow_changes()
    
    def _trigger_workflow_changes(self):
        """Trigger status changes based on message type."""
        match = self.match
        
        if self.sender_type == 'company':
            # Company sending first message -> mark as contacted
            if self.message_type == 'initial_contact':
                if match.company_status == 'pending':
                    match.company_status = 'contacted'
                    match.contacted_at = timezone.now()
                    match.save(update_fields=['company_status', 'contacted_at'])
            
            # Interview request -> mark as interviewing
            elif self.message_type == 'interview_request':
                if match.company_status in ['contacted', 'shortlisted']:
                    match.company_status = 'interviewing'
                    match.interview_scheduled_at = timezone.now()
                    match.save(update_fields=['company_status', 'interview_scheduled_at'])
            
            # Offer sent -> mark as offered
            elif self.message_type == 'offer':
                match.company_status = 'offered'
                match.save(update_fields=['company_status'])
        
        # Create audit event
        MatchCommunicationEvent.objects.create(
            match=match,
            event_type='message_sent',
            actor_type=self.sender_type,
            metadata={
                'message_id': self.id,
                'message_type': self.message_type,
            }
        )
    
    def mark_as_read(self):
        """Mark this message as read."""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])


class MatchCommunicationEvent(models.Model):
    """
    Audit trail for all communication-related events on a Match.
    
    This provides a complete history of the hiring communication workflow.
    """
    
    EVENT_TYPE_CHOICES = [
        # Communication events
        ('communication_opened', 'Communication Opened'),
        ('message_sent', 'Message Sent'),
        ('message_read', 'Message Read'),
        ('messages_marked_read', 'Messages Marked Read'),
        
        # Status change events
        ('developer_interested', 'Developer Expressed Interest'),
        ('developer_not_interested', 'Developer Not Interested'),
        ('company_shortlisted', 'Company Shortlisted'),
        ('company_contacted', 'Company Contacted'),
        ('interview_scheduled', 'Interview Scheduled'),
        ('offer_extended', 'Offer Extended'),
        ('offer_accepted', 'Offer Accepted'),
        ('offer_declined', 'Offer Declined'),
        ('company_rejected', 'Company Rejected'),
        ('hired', 'Hired'),
    ]
    
    ACTOR_TYPE_CHOICES = [
        ('company', 'Company'),
        ('developer', 'Developer'),
        ('system', 'System'),
    ]
    
    match = models.ForeignKey(
        Match,
        on_delete=models.CASCADE,
        related_name='communication_events'
    )
    
    event_type = models.CharField(
        max_length=30,
        choices=EVENT_TYPE_CHOICES
    )
    
    actor_type = models.CharField(
        max_length=20,
        choices=ACTOR_TYPE_CHOICES
    )
    
    # Additional context for the event
    metadata = models.JSONField(default=dict, blank=True)
    
    # Timestamp
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'match_communication_events'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['match', '-created_at']),
            models.Index(fields=['match', 'event_type']),
        ]
    
    def __str__(self):
        return f"{self.event_type} on {self.match} by {self.actor_type}"


# ============================================
# DEPRECATED: Keep for migration compatibility
# ============================================

class ContactMessage(models.Model):
    """
    DEPRECATED: Use MatchMessage instead.
    
    This model is kept for migration compatibility only.
    Data should be migrated to MatchMessage.
    """
    
    match = models.ForeignKey(
        Match,
        on_delete=models.CASCADE,
        related_name='legacy_messages'
    )
    
    subject = models.CharField(max_length=200)
    body = models.TextField()
    
    # Tracking
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'contact_messages'
        ordering = ['-created_at']

    def __str__(self):
        return f"[DEPRECATED] Message for {self.match}"
