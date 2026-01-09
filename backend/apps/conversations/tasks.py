"""
Celery tasks for Hiring Conversations.

Provides notification delivery for all conversation workflow events.
"""

import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def send_conversation_message_notification(self, conversation_id: int, message_id: int, recipient_type: str):
    """
    Send notification about a new message in a conversation.
    
    Args:
        conversation_id: ID of the conversation
        message_id: ID of the message
        recipient_type: 'company' or 'developer'
    """
    from apps.conversations.models import HiringConversation, ConversationMessage
    from apps.notifications.tasks import send_notification
    
    try:
        conversation = HiringConversation.objects.select_related(
            'job', 'company', 'developer', 'developer__user', 'company__user'
        ).get(id=conversation_id)
        message = ConversationMessage.objects.get(id=message_id)
    except (HiringConversation.DoesNotExist, ConversationMessage.DoesNotExist):
        logger.warning(f"Conversation {conversation_id} or message {message_id} not found")
        return
    
    # Determine recipient
    if recipient_type == 'company':
        recipient_user_id = conversation.company.user.id
        sender_name = conversation.developer.full_name or conversation.developer.github_username or 'A developer'
        link = f"/company/conversations/{conversation_id}"
    else:
        recipient_user_id = conversation.developer.user.id
        sender_name = conversation.company.name
        link = f"/developer/conversations/{conversation_id}"
    
    # Preview message body
    body_preview = message.body[:150] + '...' if len(message.body) > 150 else message.body
    
    send_notification.delay(
        user_id=recipient_user_id,
        notification_type='message_received',
        title=f"New message from {sender_name}",
        body=body_preview,
        link=link,
        priority='normal',
        match_id=conversation.match_id,
        job_id=conversation.job_id,
        metadata={
            'conversation_id': conversation_id,
            'message_id': message_id,
            'sender_type': message.sender_type,
            'job_title': conversation.job.title,
        }
    )


@shared_task(bind=True, max_retries=3)
def send_shortlist_notification(self, conversation_id: int):
    """
    Send notification to developer that they've been shortlisted (Flow A).
    
    This is a high-priority notification as it opens communication.
    """
    from apps.conversations.models import HiringConversation
    from apps.notifications.tasks import send_notification
    
    try:
        conversation = HiringConversation.objects.select_related(
            'job', 'company', 'developer', 'developer__user'
        ).get(id=conversation_id)
    except HiringConversation.DoesNotExist:
        logger.warning(f"Conversation {conversation_id} not found")
        return
    
    send_notification.delay(
        user_id=conversation.developer.user.id,
        notification_type='contacted',
        title=f"You've been shortlisted by {conversation.company.name}!",
        body=f"Great news! {conversation.company.name} has shortlisted you for the {conversation.job.title} position. Click to view and respond.",
        link=f"/developer/conversations/{conversation_id}",
        priority='high',
        match_id=conversation.match_id,
        job_id=conversation.job_id,
        metadata={
            'conversation_id': conversation_id,
            'company_name': conversation.company.name,
            'job_title': conversation.job.title,
            'action': 'shortlisted',
        }
    )


@shared_task(bind=True, max_retries=3)
def send_interest_notification(self, conversation_id: int):
    """
    Send notification to company that a developer expressed interest (Flow B).
    """
    from apps.conversations.models import HiringConversation
    from apps.notifications.tasks import send_notification
    
    try:
        conversation = HiringConversation.objects.select_related(
            'job', 'company', 'company__user', 'developer', 'match'
        ).get(id=conversation_id)
    except HiringConversation.DoesNotExist:
        logger.warning(f"Conversation {conversation_id} not found")
        return
    
    developer_name = conversation.developer.full_name or conversation.developer.github_username or 'A developer'
    match_score = conversation.match.match_score if conversation.match else None
    
    body = f"{developer_name} is interested in your {conversation.job.title} position."
    if match_score:
        body += f" Match score: {match_score}%."
    body += " Review their profile and accept or decline."
    
    send_notification.delay(
        user_id=conversation.company.user.id,
        notification_type='developer_interested',
        title=f"New interested candidate for {conversation.job.title}",
        body=body,
        link=f"/company/conversations/{conversation_id}",
        priority='high',
        match_id=conversation.match_id,
        job_id=conversation.job_id,
        metadata={
            'conversation_id': conversation_id,
            'developer_name': developer_name,
            'job_title': conversation.job.title,
            'match_score': match_score,
            'action': 'interest_expressed',
        }
    )


@shared_task(bind=True, max_retries=3)
def send_interest_accepted_notification(self, conversation_id: int):
    """
    Send notification to developer that their interest was accepted.
    """
    from apps.conversations.models import HiringConversation
    from apps.notifications.tasks import send_notification
    
    try:
        conversation = HiringConversation.objects.select_related(
            'job', 'company', 'developer', 'developer__user'
        ).get(id=conversation_id)
    except HiringConversation.DoesNotExist:
        logger.warning(f"Conversation {conversation_id} not found")
        return
    
    send_notification.delay(
        user_id=conversation.developer.user.id,
        notification_type='application_status',
        title=f"{conversation.company.name} accepted your interest!",
        body=f"Great news! {conversation.company.name} wants to talk to you about the {conversation.job.title} position. You can now communicate directly.",
        link=f"/developer/conversations/{conversation_id}",
        priority='high',
        match_id=conversation.match_id,
        job_id=conversation.job_id,
        metadata={
            'conversation_id': conversation_id,
            'company_name': conversation.company.name,
            'job_title': conversation.job.title,
            'action': 'interest_accepted',
        }
    )


@shared_task(bind=True, max_retries=3)
def send_interest_rejected_notification(self, conversation_id: int):
    """
    Send notification to developer that their interest was declined.
    """
    from apps.conversations.models import HiringConversation
    from apps.notifications.tasks import send_notification
    
    try:
        conversation = HiringConversation.objects.select_related(
            'job', 'company', 'developer', 'developer__user'
        ).get(id=conversation_id)
    except HiringConversation.DoesNotExist:
        logger.warning(f"Conversation {conversation_id} not found")
        return
    
    send_notification.delay(
        user_id=conversation.developer.user.id,
        notification_type='application_status',
        title=f"Update on your interest in {conversation.job.title}",
        body=f"{conversation.company.name} has decided not to proceed with your application for {conversation.job.title}. Don't be discouraged - keep exploring other opportunities!",
        link=f"/developer/conversations/{conversation_id}",
        priority='normal',
        match_id=conversation.match_id,
        job_id=conversation.job_id,
        metadata={
            'conversation_id': conversation_id,
            'company_name': conversation.company.name,
            'job_title': conversation.job.title,
            'action': 'interest_rejected',
        }
    )


@shared_task(bind=True, max_retries=3)
def send_phase_change_notification(self, conversation_id: int, new_phase: str):
    """
    Send notification to developer about hiring phase change.
    """
    from apps.conversations.models import HiringConversation
    from apps.notifications.tasks import send_notification
    
    try:
        conversation = HiringConversation.objects.select_related(
            'job', 'company', 'developer', 'developer__user'
        ).get(id=conversation_id)
    except HiringConversation.DoesNotExist:
        logger.warning(f"Conversation {conversation_id} not found")
        return
    
    phase_labels = {
        'initial': 'Initial Contact',
        'screening': 'Screening',
        'technical': 'Technical Interview',
        'final': 'Final Interview',
        'offer': 'Offer Stage',
        'negotiation': 'Negotiation',
        'completed': 'Completed',
    }
    
    phase_label = phase_labels.get(new_phase, new_phase)
    
    # Determine notification type based on phase
    if new_phase == 'offer':
        notification_type = 'offer_extended'
        priority = 'high'
        title = f"Offer stage reached with {conversation.company.name}!"
    elif new_phase in ['technical', 'final']:
        notification_type = 'interview_scheduled'
        priority = 'high'
        title = f"Interview stage: {phase_label}"
    else:
        notification_type = 'application_status'
        priority = 'normal'
        title = f"Application progress: {phase_label}"
    
    send_notification.delay(
        user_id=conversation.developer.user.id,
        notification_type=notification_type,
        title=title,
        body=f"Your application for {conversation.job.title} at {conversation.company.name} has moved to the {phase_label} stage.",
        link=f"/developer/conversations/{conversation_id}",
        priority=priority,
        match_id=conversation.match_id,
        job_id=conversation.job_id,
        metadata={
            'conversation_id': conversation_id,
            'company_name': conversation.company.name,
            'job_title': conversation.job.title,
            'new_phase': new_phase,
            'action': 'phase_changed',
        }
    )


@shared_task(bind=True, max_retries=3)
def send_hired_notification(self, conversation_id: int):
    """
    Send notification to developer that they've been hired.
    """
    from apps.conversations.models import HiringConversation
    from apps.notifications.tasks import send_notification
    
    try:
        conversation = HiringConversation.objects.select_related(
            'job', 'company', 'developer', 'developer__user'
        ).get(id=conversation_id)
    except HiringConversation.DoesNotExist:
        logger.warning(f"Conversation {conversation_id} not found")
        return
    
    send_notification.delay(
        user_id=conversation.developer.user.id,
        notification_type='offer_accepted',
        title=f"🎉 Congratulations! You're hired at {conversation.company.name}!",
        body=f"Amazing news! You've been hired for the {conversation.job.title} position at {conversation.company.name}. Congratulations on your new role!",
        link=f"/developer/conversations/{conversation_id}",
        priority='urgent',
        match_id=conversation.match_id,
        job_id=conversation.job_id,
        metadata={
            'conversation_id': conversation_id,
            'company_name': conversation.company.name,
            'job_title': conversation.job.title,
            'action': 'hired',
        }
    )
