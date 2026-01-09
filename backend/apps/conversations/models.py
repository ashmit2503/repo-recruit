"""
Hiring Conversation Models for RepoRecruit.

This module implements a workflow-driven hiring communication system where:
- All communication is explicitly tied to a job opportunity
- Conversations have clear business states and transitions
- Messages flow through defined hiring workflows
- Full auditability and access control

Core Principles:
1. Messaging is NOT free-form - it's tied to hiring intent
2. Conversations only exist within job + developer + company context
3. Every conversation has a business reason, state, and history
"""

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError

from apps.users.models import Developer, Company
from apps.jobs.models import Job


class ConversationState:
    """
    Conversation state machine states.
    
    State Flow:
    
    Company-initiated (Flow A):
        PENDING_SHORTLIST -> Company shortlists developer
        ACTIVE -> Communication is open
        
    Developer-initiated (Flow B):
        PENDING_INTEREST -> Developer expresses interest
        PENDING_ACCEPTANCE -> Waiting for company decision
        ACTIVE -> Company accepts, communication opens
        REJECTED -> Company rejects interest
    
    Terminal States:
        HIRED -> Position filled by this candidate
        CLOSED -> Conversation closed (position filled by another, withdrawn, etc.)
        ARCHIVED -> Conversation archived for record-keeping
    """
    # Initial states
    PENDING_SHORTLIST = 'pending_shortlist'  # Match exists, no communication yet
    PENDING_INTEREST = 'pending_interest'    # Developer viewing job, hasn't expressed interest
    PENDING_ACCEPTANCE = 'pending_acceptance'  # Developer expressed interest, waiting company decision
    
    # Active states
    ACTIVE = 'active'  # Two-way communication is open
    
    # Terminal states
    REJECTED = 'rejected'  # Company rejected developer's interest
    HIRED = 'hired'  # Developer was hired for this position
    CLOSED = 'closed'  # Conversation closed (job filled, withdrawn, etc.)
    ARCHIVED = 'archived'  # Archived for record-keeping

    CHOICES = [
        (PENDING_SHORTLIST, 'Pending - No Communication'),
        (PENDING_INTEREST, 'Pending - Developer Viewing'),
        (PENDING_ACCEPTANCE, 'Pending - Awaiting Company Decision'),
        (ACTIVE, 'Active - Communication Open'),
        (REJECTED, 'Rejected'),
        (HIRED, 'Hired'),
        (CLOSED, 'Closed'),
        (ARCHIVED, 'Archived'),
    ]
    
    # States where new messages can be sent
    MESSAGEABLE_STATES = [ACTIVE]
    
    # States where company can take action
    COMPANY_ACTIONABLE_STATES = [PENDING_SHORTLIST, PENDING_ACCEPTANCE, ACTIVE]
    
    # States where developer can take action  
    DEVELOPER_ACTIONABLE_STATES = [PENDING_SHORTLIST, PENDING_INTEREST, ACTIVE]
    
    # Terminal states where no further action is possible
    TERMINAL_STATES = [REJECTED, HIRED, CLOSED, ARCHIVED]


class InitiationType:
    """Who initiated the conversation."""
    COMPANY = 'company'  # Company shortlisted/contacted developer
    DEVELOPER = 'developer'  # Developer expressed interest in job
    
    CHOICES = [
        (COMPANY, 'Company Initiated'),
        (DEVELOPER, 'Developer Initiated'),
    ]


class HiringConversation(models.Model):
    """
    A workflow-driven hiring conversation between a company and developer.
    
    Each conversation is permanently tied to:
    - One job posting
    - One company
    - One developer
    - The current hiring/application state
    
    Conversations are created when:
    - A company shortlists a developer for a job (Flow A)
    - A developer expresses interest in a job (Flow B)
    """
    
    # ============================================
    # CORE RELATIONSHIPS (immutable after creation)
    # ============================================
    
    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name='conversations',
        help_text='The job this conversation is about'
    )
    
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='hiring_conversations',
        help_text='The company in this conversation'
    )
    
    developer = models.ForeignKey(
        Developer,
        on_delete=models.CASCADE,
        related_name='job_conversations',
        help_text='The developer/candidate in this conversation'
    )
    
    # Link to Match if one exists (for preserving match scoring context)
    match = models.OneToOneField(
        'matching.Match',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='conversation',
        help_text='Associated match record if created from matching'
    )
    
    # ============================================
    # WORKFLOW STATE
    # ============================================
    
    state = models.CharField(
        max_length=30,
        choices=ConversationState.CHOICES,
        default=ConversationState.PENDING_SHORTLIST,
        db_index=True,
        help_text='Current state in hiring workflow'
    )
    
    initiation_type = models.CharField(
        max_length=20,
        choices=InitiationType.CHOICES,
        help_text='Who initiated this conversation'
    )
    
    # ============================================
    # HIRING PHASE TRACKING
    # ============================================
    
    hiring_phase = models.CharField(
        max_length=30,
        choices=[
            ('initial', 'Initial Contact'),
            ('screening', 'Screening'),
            ('technical', 'Technical Interview'),
            ('final', 'Final Interview'),
            ('offer', 'Offer Stage'),
            ('negotiation', 'Negotiation'),
            ('completed', 'Completed'),
        ],
        default='initial',
        help_text='Current phase in hiring process'
    )
    
    # ============================================
    # MESSAGE COUNTERS & TRACKING
    # ============================================
    
    message_count = models.PositiveIntegerField(
        default=0,
        help_text='Total number of messages'
    )
    
    developer_unread_count = models.PositiveIntegerField(
        default=0,
        help_text='Unread messages for developer'
    )
    
    company_unread_count = models.PositiveIntegerField(
        default=0,
        help_text='Unread messages for company'
    )
    
    last_message_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When the last message was sent'
    )
    
    last_message_by = models.CharField(
        max_length=20,
        choices=[('company', 'Company'), ('developer', 'Developer'), ('system', 'System')],
        null=True,
        blank=True,
        help_text='Who sent the last message'
    )
    
    # ============================================
    # WORKFLOW TIMESTAMPS
    # ============================================
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # When developer expressed interest (if developer-initiated)
    interest_expressed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When developer expressed interest'
    )
    
    # When company shortlisted (if company-initiated) or accepted interest
    shortlisted_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When company shortlisted or accepted'
    )
    
    # When communication was actually opened (first message possible)
    communication_opened_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When two-way communication became possible'
    )
    
    # When conversation was closed/resolved
    closed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When conversation was closed'
    )
    
    # Reason for closing
    close_reason = models.CharField(
        max_length=100,
        blank=True,
        help_text='Reason for closing conversation'
    )
    
    # ============================================
    # NOTES & METADATA
    # ============================================
    
    company_notes = models.TextField(
        blank=True,
        help_text='Private notes from company'
    )
    
    developer_notes = models.TextField(
        blank=True,
        help_text='Private notes from developer'
    )
    
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text='Additional structured metadata'
    )

    class Meta:
        db_table = 'hiring_conversations'
        verbose_name = 'Hiring Conversation'
        verbose_name_plural = 'Hiring Conversations'
        unique_together = ['job', 'developer']  # One conversation per job-developer pair
        ordering = ['-last_message_at', '-updated_at']
        indexes = [
            models.Index(fields=['job', 'state']),
            models.Index(fields=['company', 'state']),
            models.Index(fields=['developer', 'state']),
            models.Index(fields=['state', '-last_message_at']),
            models.Index(fields=['-last_message_at']),
            models.Index(fields=['developer_unread_count']),
            models.Index(fields=['company_unread_count']),
        ]

    def __str__(self):
        dev_name = self.developer.github_username or f"Dev#{self.developer.id}"
        return f"{dev_name} <-> {self.job.title} ({self.state})"

    def clean(self):
        """Validate conversation relationships."""
        if self.job.company != self.company:
            raise ValidationError("Job must belong to the conversation's company")

    def save(self, *args, **kwargs):
        # Auto-populate company from job if not set
        if not self.company_id and self.job_id:
            self.company = self.job.company
        self.clean()
        super().save(*args, **kwargs)
    
    # ============================================
    # STATE TRANSITION METHODS
    # ============================================
    
    def can_transition_to(self, new_state: str) -> bool:
        """Check if transition to new state is valid."""
        valid_transitions = {
            ConversationState.PENDING_SHORTLIST: [
                ConversationState.ACTIVE,  # Company shortlists and opens communication
                ConversationState.PENDING_ACCEPTANCE,  # Developer expresses interest
                ConversationState.CLOSED,  # Job closed without action
            ],
            ConversationState.PENDING_INTEREST: [
                ConversationState.PENDING_ACCEPTANCE,  # Developer expresses interest
                ConversationState.CLOSED,  # Job closed
            ],
            ConversationState.PENDING_ACCEPTANCE: [
                ConversationState.ACTIVE,  # Company accepts
                ConversationState.REJECTED,  # Company rejects
                ConversationState.CLOSED,  # Job closed
            ],
            ConversationState.ACTIVE: [
                ConversationState.HIRED,  # Developer hired
                ConversationState.CLOSED,  # Conversation ended
                ConversationState.ARCHIVED,  # Archived
            ],
            ConversationState.REJECTED: [
                ConversationState.ARCHIVED,  # Archive rejected
            ],
            ConversationState.HIRED: [
                ConversationState.ARCHIVED,  # Archive after hire
            ],
            ConversationState.CLOSED: [
                ConversationState.ARCHIVED,  # Archive closed
            ],
            ConversationState.ARCHIVED: [],  # Terminal state
        }
        return new_state in valid_transitions.get(self.state, [])
    
    def transition_to(self, new_state: str, reason: str = '', actor: str = 'system') -> bool:
        """
        Transition conversation to a new state.
        
        Args:
            new_state: Target state
            reason: Optional reason for transition
            actor: Who triggered the transition ('company', 'developer', 'system')
            
        Returns:
            True if transition succeeded
        """
        if not self.can_transition_to(new_state):
            return False
        
        old_state = self.state
        self.state = new_state
        
        # Set timestamps based on new state
        now = timezone.now()
        if new_state == ConversationState.ACTIVE and not self.communication_opened_at:
            self.communication_opened_at = now
        elif new_state in ConversationState.TERMINAL_STATES:
            self.closed_at = now
            self.close_reason = reason
        
        self.save()
        
        # Create audit event
        ConversationEvent.objects.create(
            conversation=self,
            event_type='state_changed',
            actor_type=actor,
            metadata={
                'old_state': old_state,
                'new_state': new_state,
                'reason': reason,
            }
        )
        
        return True
    
    # ============================================
    # PERMISSION METHODS
    # ============================================
    
    def can_send_message(self, user_type: str) -> bool:
        """
        Check if a party can send messages.
        
        Args:
            user_type: 'company' or 'developer'
        """
        if self.state not in ConversationState.MESSAGEABLE_STATES:
            return False
        return True
    
    def can_company_act(self) -> bool:
        """Check if company can take actions on this conversation."""
        return self.state in ConversationState.COMPANY_ACTIONABLE_STATES
    
    def can_developer_act(self) -> bool:
        """Check if developer can take actions on this conversation."""
        return self.state in ConversationState.DEVELOPER_ACTIONABLE_STATES
    
    # ============================================
    # WORKFLOW ACTIONS
    # ============================================
    
    @classmethod
    def create_from_shortlist(cls, job: Job, developer: Developer, match=None) -> 'HiringConversation':
        """
        Create conversation when company shortlists a developer (Flow A).
        
        This immediately opens communication.
        """
        conversation = cls.objects.create(
            job=job,
            company=job.company,
            developer=developer,
            match=match,
            initiation_type=InitiationType.COMPANY,
            state=ConversationState.ACTIVE,
            shortlisted_at=timezone.now(),
            communication_opened_at=timezone.now(),
        )
        
        # Create system message about shortlisting
        ConversationMessage.create_system_message(
            conversation=conversation,
            message_type='shortlisted',
            body=f"You have been shortlisted for {job.title} at {job.company.name}.",
            metadata={'job_title': job.title, 'company_name': job.company.name}
        )
        
        return conversation
    
    @classmethod
    def create_from_interest(cls, job: Job, developer: Developer, match=None) -> 'HiringConversation':
        """
        Create conversation when developer expresses interest (Flow B).
        
        Communication is NOT yet open - waiting for company acceptance.
        """
        conversation = cls.objects.create(
            job=job,
            company=job.company,
            developer=developer,
            match=match,
            initiation_type=InitiationType.DEVELOPER,
            state=ConversationState.PENDING_ACCEPTANCE,
            interest_expressed_at=timezone.now(),
        )
        
        return conversation
    
    def accept_interest(self, intro_message: str = '') -> bool:
        """
        Company accepts developer's interest - opens communication (Flow B).
        
        Args:
            intro_message: Optional introductory message from company
        """
        if self.state != ConversationState.PENDING_ACCEPTANCE:
            return False
        
        if not self.transition_to(ConversationState.ACTIVE, actor='company'):
            return False
        
        self.shortlisted_at = timezone.now()
        self.save(update_fields=['shortlisted_at'])
        
        # Create system message about acceptance
        ConversationMessage.create_system_message(
            conversation=self,
            message_type='interest_accepted',
            body=f"{self.company.name} has accepted your interest in {self.job.title}. You can now communicate directly.",
            metadata={'job_title': self.job.title, 'company_name': self.company.name}
        )
        
        # If company provided intro message, send it
        if intro_message:
            ConversationMessage.objects.create(
                conversation=self,
                sender_type='company',
                message_type='initial_contact',
                body=intro_message,
            )
        
        return True
    
    def reject_interest(self, reason: str = '') -> bool:
        """
        Company rejects developer's interest (Flow B).
        """
        if self.state != ConversationState.PENDING_ACCEPTANCE:
            return False
        
        if not self.transition_to(ConversationState.REJECTED, reason=reason, actor='company'):
            return False
        
        # Create system message about rejection
        rejection_message = f"Unfortunately, {self.company.name} has decided not to proceed with your application for {self.job.title}."
        if reason:
            rejection_message += f" Reason: {reason}"
        
        ConversationMessage.create_system_message(
            conversation=self,
            message_type='interest_rejected',
            body=rejection_message,
            metadata={'job_title': self.job.title, 'company_name': self.company.name, 'reason': reason}
        )
        
        return True
    
    def mark_hired(self) -> bool:
        """Mark this candidate as hired for this position."""
        if self.state != ConversationState.ACTIVE:
            return False
        
        if not self.transition_to(ConversationState.HIRED, actor='company'):
            return False
        
        # Create system message about hiring
        ConversationMessage.create_system_message(
            conversation=self,
            message_type='hired',
            body=f"Congratulations! You have been hired for {self.job.title} at {self.company.name}.",
            metadata={'job_title': self.job.title, 'company_name': self.company.name}
        )
        
        return True
    
    def close_conversation(self, reason: str = '', actor: str = 'system') -> bool:
        """Close conversation without hiring."""
        if self.state in ConversationState.TERMINAL_STATES:
            return False
        
        if not self.transition_to(ConversationState.CLOSED, reason=reason, actor=actor):
            return False
        
        # Create system message about closing
        close_msg = f"This conversation has been closed."
        if reason:
            close_msg += f" Reason: {reason}"
        
        ConversationMessage.create_system_message(
            conversation=self,
            message_type='closed',
            body=close_msg,
            metadata={'reason': reason, 'closed_by': actor}
        )
        
        return True
    
    # ============================================
    # MESSAGE MANAGEMENT
    # ============================================
    
    def update_message_stats(self, sender_type: str):
        """Update message statistics after a new message."""
        self.message_count += 1
        self.last_message_at = timezone.now()
        self.last_message_by = sender_type
        
        # Increment unread count for the OTHER party
        if sender_type == 'company':
            self.developer_unread_count += 1
        elif sender_type == 'developer':
            self.company_unread_count += 1
        # System messages don't increment unread counts
        
        self.save(update_fields=[
            'message_count', 'last_message_at', 'last_message_by',
            'developer_unread_count', 'company_unread_count'
        ])
    
    def mark_read_by(self, reader_type: str) -> int:
        """
        Mark all messages as read for a party.
        
        Args:
            reader_type: 'company' or 'developer'
            
        Returns:
            Number of messages marked read
        """
        if reader_type == 'company':
            count = self.company_unread_count
            self.company_unread_count = 0
            # Mark individual messages from developer as read
            self.messages.filter(
                sender_type='developer',
                is_read=False
            ).update(is_read=True, read_at=timezone.now())
        else:
            count = self.developer_unread_count
            self.developer_unread_count = 0
            # Mark individual messages from company/system as read
            self.messages.filter(
                sender_type__in=['company', 'system'],
                is_read=False
            ).update(is_read=True, read_at=timezone.now())
        
        self.save(update_fields=['developer_unread_count', 'company_unread_count'])
        return count


class ConversationMessage(models.Model):
    """
    A message within a hiring conversation.
    
    Messages are always tied to a conversation and have semantic types
    that affect the hiring workflow.
    """
    
    MESSAGE_TYPE_CHOICES = [
        # Regular messages
        ('initial_contact', 'Initial Contact'),
        ('reply', 'Reply'),
        ('general', 'General Message'),
        
        # Interview-related
        ('interview_request', 'Interview Request'),
        ('interview_details', 'Interview Details'),
        ('interview_feedback', 'Interview Feedback'),
        
        # Offer-related
        ('offer', 'Job Offer'),
        ('offer_response', 'Offer Response'),
        ('offer_negotiation', 'Offer Negotiation'),
        
        # System messages (injected into timeline)
        ('shortlisted', 'Shortlisted Notification'),
        ('interest_accepted', 'Interest Accepted'),
        ('interest_rejected', 'Interest Rejected'),
        ('phase_changed', 'Hiring Phase Changed'),
        ('hired', 'Hired Notification'),
        ('closed', 'Conversation Closed'),
        ('system', 'System Message'),
    ]
    
    SENDER_TYPE_CHOICES = [
        ('company', 'Company'),
        ('developer', 'Developer'),
        ('system', 'System'),
    ]
    
    conversation = models.ForeignKey(
        HiringConversation,
        on_delete=models.CASCADE,
        related_name='messages'
    )
    
    sender_type = models.CharField(
        max_length=20,
        choices=SENDER_TYPE_CHOICES
    )
    
    message_type = models.CharField(
        max_length=30,
        choices=MESSAGE_TYPE_CHOICES,
        default='general'
    )
    
    # Message content
    subject = models.CharField(max_length=200, blank=True)
    body = models.TextField()
    
    # Structured data for special message types
    metadata = models.JSONField(default=dict, blank=True)
    
    # Read tracking
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    
    # Delivery tracking
    delivered = models.BooleanField(default=True)
    delivered_at = models.DateTimeField(auto_now_add=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'conversation_messages'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['conversation', 'created_at']),
            models.Index(fields=['conversation', 'sender_type']),
            models.Index(fields=['conversation', 'is_read']),
            models.Index(fields=['message_type']),
        ]

    def __str__(self):
        return f"{self.sender_type} message on {self.conversation} ({self.message_type})"
    
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        if is_new:
            # Update conversation stats
            self.conversation.update_message_stats(self.sender_type)
            
            # Create audit event
            ConversationEvent.objects.create(
                conversation=self.conversation,
                event_type='message_sent',
                actor_type=self.sender_type,
                metadata={
                    'message_id': self.id,
                    'message_type': self.message_type,
                }
            )
    
    @classmethod
    def create_system_message(
        cls,
        conversation: HiringConversation,
        message_type: str,
        body: str,
        metadata: dict = None
    ) -> 'ConversationMessage':
        """Create a system-generated message."""
        return cls.objects.create(
            conversation=conversation,
            sender_type='system',
            message_type=message_type,
            body=body,
            metadata=metadata or {},
            is_read=False,  # System messages start unread
        )
    
    def mark_as_read(self):
        """Mark this message as read."""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])


class ConversationEvent(models.Model):
    """
    Audit trail for conversation events.
    
    Tracks all significant events for compliance, debugging, and timeline display.
    """
    
    EVENT_TYPE_CHOICES = [
        # State transitions
        ('state_changed', 'State Changed'),
        ('phase_changed', 'Hiring Phase Changed'),
        
        # Communication events
        ('message_sent', 'Message Sent'),
        ('message_read', 'Message Read'),
        ('messages_marked_read', 'Messages Marked Read'),
        
        # Interest/shortlist events
        ('interest_expressed', 'Developer Expressed Interest'),
        ('interest_accepted', 'Interest Accepted'),
        ('interest_rejected', 'Interest Rejected'),
        ('shortlisted', 'Developer Shortlisted'),
        
        # Hiring events
        ('interview_scheduled', 'Interview Scheduled'),
        ('offer_extended', 'Offer Extended'),
        ('offer_accepted', 'Offer Accepted'),
        ('offer_declined', 'Offer Declined'),
        ('hired', 'Developer Hired'),
        
        # Admin events
        ('conversation_closed', 'Conversation Closed'),
        ('conversation_archived', 'Conversation Archived'),
        ('note_added', 'Note Added'),
    ]
    
    ACTOR_TYPE_CHOICES = [
        ('company', 'Company'),
        ('developer', 'Developer'),
        ('system', 'System'),
    ]
    
    conversation = models.ForeignKey(
        HiringConversation,
        on_delete=models.CASCADE,
        related_name='events'
    )
    
    event_type = models.CharField(
        max_length=30,
        choices=EVENT_TYPE_CHOICES
    )
    
    actor_type = models.CharField(
        max_length=20,
        choices=ACTOR_TYPE_CHOICES
    )
    
    metadata = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'conversation_events'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['conversation', '-created_at']),
            models.Index(fields=['conversation', 'event_type']),
        ]

    def __str__(self):
        return f"{self.event_type} on {self.conversation} by {self.actor_type}"
