"""
Celery tasks for notifications.

Provides comprehensive notification handling including:
- Creating and sending notifications
- Email delivery with preference checking
- WebSocket real-time delivery
- Batch digest emails (daily/weekly)
- Cleanup of old notifications
"""

import logging
from datetime import timedelta
from typing import Optional, Dict, Any, List

from celery import shared_task
from django.utils import timezone
from django.db import transaction

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def send_notification(
    self,
    user_id: int, 
    notification_type: str, 
    title: str, 
    body: str, 
    link: str = '',
    priority: str = 'normal',
    channel: str = 'all',
    match_id: Optional[int] = None,
    job_id: Optional[int] = None,
    metadata: Optional[Dict[str, Any]] = None,
    send_email: bool = True,
    send_push: bool = True,
    send_websocket: bool = True,
):
    """
    Create a notification for a user and deliver via appropriate channels.
    
    Args:
        user_id: The user to notify
        notification_type: Type of notification (from TYPE_CHOICES)
        title: Notification title
        body: Notification body text
        link: Optional relative URL for click-through
        priority: Notification priority (low/normal/high/urgent)
        channel: Delivery channel preference
        match_id: Optional related match ID
        job_id: Optional related job ID
        metadata: Optional additional data as dict
        send_email: Whether to attempt email delivery
        send_push: Whether to attempt push delivery
        send_websocket: Whether to attempt WebSocket delivery
    
    Returns:
        notification_id if created successfully
    """
    from django.contrib.auth import get_user_model
    from .models import Notification
    
    User = get_user_model()
    
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        logger.warning(f"User {user_id} not found for notification")
        return None
    
    # Check user notification preferences
    preferences = _get_user_preferences(user)
    
    # Check if this notification type is allowed
    if not _should_send_notification(notification_type, preferences):
        logger.info(f"Notification {notification_type} disabled for user {user_id}")
        return None
    
    # Create the notification
    notification = Notification.objects.create(
        user=user,
        notification_type=notification_type,
        title=title,
        body=body,
        link=link,
        priority=priority,
        channel=channel,
        related_match_id=match_id,
        related_job_id=job_id,
        metadata=metadata or {},
    )
    
    logger.info(f"Created notification {notification.id} for user {user_id}: {notification_type}")
    
    # Send via WebSocket for real-time delivery
    if send_websocket and channel in ('in_app', 'all'):
        try:
            send_websocket_notification.delay(notification.id)
        except Exception as e:
            logger.warning(f"Failed to queue WebSocket notification: {e}")
    
    # Handle email delivery based on preferences
    if send_email and channel in ('email', 'all'):
        email_frequency = preferences.get('email_frequency', 'immediate')
        
        if email_frequency == 'immediate':
            # Send email immediately
            send_notification_email.delay(notification.id)
        elif email_frequency in ('daily', 'weekly'):
            # Queue for batch delivery
            queue_for_batch.delay(notification.id, email_frequency)
        # 'never' - don't send email
    
    # Send push notification if enabled
    if send_push and channel in ('push', 'all') and preferences.get('push_enabled', False):
        send_push_notification.delay(notification.id)
    
    return notification.id


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_notification_email(self, notification_id: int):
    """
    Send email for a single notification.
    
    Uses the EmailService from users app and appropriate templates.
    """
    from .models import Notification
    from apps.users.services.email_service import get_email_service
    
    try:
        notification = Notification.objects.select_related(
            'user', 'related_match', 'related_job'
        ).get(id=notification_id)
    except Notification.DoesNotExist:
        logger.warning(f"Notification {notification_id} not found for email")
        return False
    
    if notification.email_sent:
        logger.info(f"Email already sent for notification {notification_id}")
        return True
    
    email_service = get_email_service()
    user = notification.user
    
    # Send based on notification type
    success = False
    
    if notification.notification_type == 'match_found':
        # Use existing match notification template
        match = notification.related_match
        if match and match.job:
            success = email_service.send_match_notification(
                user=user,
                match_score=match.match_score,
                job_title=match.job.title,
                company_name=match.job.company.name if match.job.company else 'Unknown',
            )
    else:
        # Generic notification email
        success = _send_generic_notification_email(email_service, notification)
    
    if success:
        notification.email_sent = True
        notification.email_sent_at = timezone.now()
        notification.save(update_fields=['email_sent', 'email_sent_at'])
        logger.info(f"Sent email for notification {notification_id}")
    else:
        logger.error(f"Failed to send email for notification {notification_id}")
        # Retry on failure
        raise self.retry(exc=Exception("Email send failed"))
    
    return success


def _send_generic_notification_email(email_service, notification) -> bool:
    """Send a generic notification email."""
    from django.core.mail import send_mail
    from django.conf import settings
    from django.template.loader import render_to_string
    from django.utils.html import strip_tags
    
    try:
        # Try to render a template for this notification type
        template_name = f"emails/notification_{notification.notification_type}.html"
        
        context = {
            'user': notification.user,
            'notification': notification,
            'title': notification.title,
            'body': notification.body,
            'link': f"{settings.FRONTEND_URL}{notification.link}" if notification.link else None,
            'frontend_url': settings.FRONTEND_URL,
        }
        
        try:
            html_message = render_to_string(template_name, context)
        except Exception:
            # Fallback to generic template
            html_message = render_to_string('emails/notification_generic.html', context)
        
        plain_message = strip_tags(html_message)
        
        send_mail(
            subject=notification.title,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[notification.user.email],
            html_message=html_message,
            fail_silently=False,
        )
        return True
    except Exception as e:
        logger.error(f"Error sending generic email: {e}")
        return False


@shared_task
def send_websocket_notification(notification_id: int):
    """
    Send notification via WebSocket for real-time delivery.
    """
    from .models import Notification
    from .serializers import NotificationSerializer
    
    try:
        notification = Notification.objects.select_related(
            'user', 'related_match', 'related_job'
        ).get(id=notification_id)
    except Notification.DoesNotExist:
        logger.warning(f"Notification {notification_id} not found for WebSocket")
        return False
    
    try:
        from channels.layers import get_channel_layer
        from asgiref.sync import async_to_sync
        
        channel_layer = get_channel_layer()
        if channel_layer is None:
            logger.debug("Channel layer not configured, skipping WebSocket delivery")
            return False
        
        # Serialize notification data
        serializer = NotificationSerializer(notification)
        
        # Send to user's notification channel
        group_name = f"notifications_{notification.user.id}"
        
        async_to_sync(channel_layer.group_send)(
            group_name,
            {
                'type': 'notification_message',
                'notification': serializer.data,
            }
        )
        
        notification.websocket_sent = True
        notification.save(update_fields=['websocket_sent'])
        
        logger.info(f"Sent WebSocket notification {notification_id} to user {notification.user.id}")
        return True
        
    except ImportError:
        logger.debug("Channels not installed, skipping WebSocket delivery")
        return False
    except Exception as e:
        logger.warning(f"WebSocket delivery failed for notification {notification_id}: {e}")
        return False


@shared_task
def send_push_notification(notification_id: int):
    """
    Send push notification to all user's registered devices.
    """
    from .models import Notification, DeviceToken
    
    try:
        notification = Notification.objects.get(id=notification_id)
    except Notification.DoesNotExist:
        logger.warning(f"Notification {notification_id} not found for push")
        return False
    
    # Get active device tokens for user
    tokens = DeviceToken.objects.filter(
        user=notification.user,
        is_active=True
    )
    
    if not tokens.exists():
        logger.debug(f"No active device tokens for user {notification.user.id}")
        return False
    
    success_count = 0
    for token in tokens:
        try:
            if token.platform == 'web':
                # Web Push implementation
                _send_web_push(token, notification)
                success_count += 1
            # Add iOS/Android handling here when needed
            
            # Update last used timestamp
            token.last_used_at = timezone.now()
            token.save(update_fields=['last_used_at'])
            
        except Exception as e:
            logger.warning(f"Failed to send push to device {token.id}: {e}")
            # Deactivate invalid tokens
            if 'invalid' in str(e).lower() or 'expired' in str(e).lower():
                token.is_active = False
                token.save(update_fields=['is_active'])
    
    if success_count > 0:
        notification.push_sent = True
        notification.push_sent_at = timezone.now()
        notification.save(update_fields=['push_sent', 'push_sent_at'])
    
    return success_count > 0


def _send_web_push(token, notification):
    """Send Web Push notification."""
    # Web Push requires pywebpush library
    # This is a placeholder for the actual implementation
    import json
    
    try:
        from pywebpush import webpush, WebPushException
        from django.conf import settings
        
        subscription_info = json.loads(token.token)
        
        payload = json.dumps({
            'title': notification.title,
            'body': notification.body,
            'icon': '/icon-192x192.png',
            'badge': '/badge-72x72.png',
            'data': {
                'url': notification.link,
                'notification_id': notification.id,
            }
        })
        
        webpush(
            subscription_info=subscription_info,
            data=payload,
            vapid_private_key=getattr(settings, 'VAPID_PRIVATE_KEY', ''),
            vapid_claims={
                'sub': f"mailto:{settings.DEFAULT_FROM_EMAIL}"
            }
        )
    except ImportError:
        logger.debug("pywebpush not installed, skipping web push")
    except Exception as e:
        logger.warning(f"Web push failed: {e}")
        raise


@shared_task
def queue_for_batch(notification_id: int, frequency: str):
    """
    Queue a notification for batch/digest delivery.
    """
    from .models import Notification, NotificationBatch
    
    try:
        notification = Notification.objects.get(id=notification_id)
    except Notification.DoesNotExist:
        return
    
    # Get or create pending batch for this user and frequency
    now = timezone.now()
    
    if frequency == 'daily':
        period_end = now.replace(hour=9, minute=0, second=0, microsecond=0)
        if now.hour >= 9:
            period_end += timedelta(days=1)
        period_start = period_end - timedelta(days=1)
    else:  # weekly
        # Monday at 9 AM
        days_until_monday = (7 - now.weekday()) % 7
        if days_until_monday == 0 and now.hour >= 9:
            days_until_monday = 7
        period_end = (now + timedelta(days=days_until_monday)).replace(
            hour=9, minute=0, second=0, microsecond=0
        )
        period_start = period_end - timedelta(days=7)
    
    batch, created = NotificationBatch.objects.get_or_create(
        user=notification.user,
        frequency=frequency,
        status='pending',
        period_end=period_end,
        defaults={'period_start': period_start}
    )
    
    notification.batch = batch
    notification.save(update_fields=['batch'])
    
    # Update batch count
    batch.notification_count = batch.notifications.count()
    batch.save(update_fields=['notification_count'])
    
    logger.info(f"Queued notification {notification_id} for {frequency} batch {batch.id}")


@shared_task
def send_batched_digests():
    """
    Send all pending digest emails that are ready.
    Scheduled to run hourly.
    """
    from .models import NotificationBatch
    
    now = timezone.now()
    
    # Get pending batches that are past their delivery time
    pending_batches = NotificationBatch.objects.filter(
        status='pending',
        period_end__lte=now
    ).select_related('user')
    
    sent_count = 0
    for batch in pending_batches:
        try:
            send_digest_email.delay(batch.id)
            sent_count += 1
        except Exception as e:
            logger.error(f"Failed to queue digest email for batch {batch.id}: {e}")
    
    logger.info(f"Queued {sent_count} digest emails")
    return sent_count


@shared_task(bind=True, max_retries=3)
def send_digest_email(self, batch_id: int):
    """
    Send a digest email for a notification batch.
    """
    from .models import NotificationBatch, Notification
    from django.core.mail import send_mail
    from django.template.loader import render_to_string
    from django.utils.html import strip_tags
    from django.conf import settings
    
    try:
        batch = NotificationBatch.objects.select_related('user').get(id=batch_id)
    except NotificationBatch.DoesNotExist:
        logger.warning(f"Batch {batch_id} not found")
        return False
    
    if batch.status != 'pending':
        logger.info(f"Batch {batch_id} already processed (status: {batch.status})")
        return False
    
    # Mark as processing
    batch.status = 'processing'
    batch.save(update_fields=['status'])
    
    try:
        notifications = batch.notifications.order_by('-priority', '-created_at')
        
        if not notifications.exists():
            batch.status = 'sent'
            batch.sent_at = timezone.now()
            batch.save(update_fields=['status', 'sent_at'])
            return True
        
        # Prepare email content
        context = {
            'user': batch.user,
            'notifications': notifications,
            'notification_count': notifications.count(),
            'period_start': batch.period_start,
            'period_end': batch.period_end,
            'frequency': batch.get_frequency_display(),
            'frontend_url': settings.FRONTEND_URL,
        }
        
        template = f'emails/notification_digest_{batch.frequency}.html'
        try:
            html_message = render_to_string(template, context)
        except Exception:
            html_message = render_to_string('emails/notification_digest.html', context)
        
        plain_message = strip_tags(html_message)
        
        frequency_label = 'Daily' if batch.frequency == 'daily' else 'Weekly'
        subject = f"Your {frequency_label} RepoRecruit Summary - {notifications.count()} notifications"
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[batch.user.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        # Mark notifications as email sent
        notifications.update(
            email_sent=True,
            email_sent_at=timezone.now()
        )
        
        batch.status = 'sent'
        batch.sent_at = timezone.now()
        batch.save(update_fields=['status', 'sent_at'])
        
        logger.info(f"Sent digest email for batch {batch_id} with {notifications.count()} notifications")
        return True
        
    except Exception as e:
        batch.status = 'failed'
        batch.error_message = str(e)
        batch.save(update_fields=['status', 'error_message'])
        logger.error(f"Failed to send digest for batch {batch_id}: {e}")
        raise self.retry(exc=e)


@shared_task
def send_match_notification(
    developer_user_id: int,
    match_id: int,
    job_id: int,
    match_score: int,
    job_title: str,
    company_name: str,
):
    """
    Send notification for a new job match.
    Called from matching tasks when a high-quality match is found.
    """
    # Determine priority based on match score
    if match_score >= 90:
        priority = 'high'
    elif match_score >= 80:
        priority = 'normal'
    else:
        priority = 'low'
    
    return send_notification.delay(
        user_id=developer_user_id,
        notification_type='match_found',
        title=f"New {match_score}% match: {job_title}",
        body=f"You have a {match_score}% match with {job_title} at {company_name}. Check out the details and see if it's the right fit for you!",
        link=f"/developer/matches/{match_id}",
        priority=priority,
        match_id=match_id,
        job_id=job_id,
        metadata={
            'match_score': match_score,
            'job_title': job_title,
            'company_name': company_name,
        }
    )


@shared_task
def send_profile_view_notification(
    developer_user_id: int,
    company_name: str,
    company_id: int,
    job_id: Optional[int] = None,
    job_title: Optional[str] = None,
):
    """
    Send notification when a company views a developer's profile.
    """
    if job_title:
        title = f"{company_name} viewed your profile for {job_title}"
        body = f"A recruiter from {company_name} checked out your profile while reviewing candidates for {job_title}."
        link = f"/developer/matches?company={company_id}"
    else:
        title = f"{company_name} viewed your profile"
        body = f"A recruiter from {company_name} is interested in your profile. Keep your profile updated!"
        link = "/developer/profile"
    
    return send_notification.delay(
        user_id=developer_user_id,
        notification_type='profile_viewed',
        title=title,
        body=body,
        link=link,
        priority='low',
        job_id=job_id,
        metadata={
            'company_name': company_name,
            'company_id': company_id,
            'job_title': job_title,
        }
    )


@shared_task
def send_company_contact_notification(
    developer_user_id: int,
    company_name: str,
    company_id: int,
    match_id: int,
    message: Optional[str] = None,
):
    """
    Send notification when a company contacts a developer.
    """
    return send_notification.delay(
        user_id=developer_user_id,
        notification_type='contacted',
        title=f"{company_name} wants to connect with you!",
        body=message or f"{company_name} is interested in talking to you about an opportunity. Check your messages!",
        link=f"/developer/matches/{match_id}",
        priority='high',
        match_id=match_id,
        metadata={
            'company_name': company_name,
            'company_id': company_id,
        }
    )


@shared_task
def send_analysis_complete_notification(developer_user_id: int, overall_score: int):
    """
    Send notification when profile analysis is complete.
    """
    return send_notification.delay(
        user_id=developer_user_id,
        notification_type='analysis_complete',
        title="Your profile analysis is complete!",
        body=f"We've analyzed your GitHub repositories and calculated your developer score: {overall_score}/100. Check out your detailed profile insights!",
        link="/developer/profile",
        priority='high',
        metadata={'overall_score': overall_score}
    )


@shared_task
def send_developer_interest_notification(
    company_user_id: int,
    developer_name: str,
    match_id: int,
    job_id: int,
    job_title: str,
    match_score: int,
):
    """
    Notify company when a developer expresses interest.
    """
    return send_notification.delay(
        user_id=company_user_id,
        notification_type='developer_interested',
        title=f"{developer_name} is interested in {job_title}",
        body=f"A {match_score}% match developer has expressed interest in your {job_title} position. Review their profile now!",
        link=f"/company/jobs/{job_id}/matches?tab=interested&highlight={match_id}",
        priority='high',
        match_id=match_id,
        job_id=job_id,
        metadata={
            'developer_name': developer_name,
            'match_score': match_score,
        }
    )


@shared_task
def send_new_message_notification(
    recipient_user_id: int,
    sender_name: str,
    match_id: int,
    message_preview: str,
):
    """
    Send notification when a new message is received in a match conversation.
    
    Works for both:
    - Company receiving message from developer
    - Developer receiving message from company
    """
    return send_notification.delay(
        user_id=recipient_user_id,
        notification_type='message_received',
        title=f"New message from {sender_name}",
        body=message_preview,
        link=f"/matches/{match_id}/messages",
        priority='high',
        match_id=match_id,
        metadata={
            'sender_name': sender_name,
        }
    )


@shared_task
def send_weekly_match_summary():
    """
    Send weekly match summary to all developers.
    Scheduled to run Monday at 9 AM.
    """
    from apps.users.models import Developer, NotificationPreference
    from apps.matching.models import Match
    
    logger.info("Sending weekly match summaries")
    
    week_ago = timezone.now() - timedelta(days=7)
    
    developers = Developer.objects.filter(
        looking_for_job=True,
        profile_analyzed=True,
    ).select_related('user')
    
    sent_count = 0
    for developer in developers:
        # Check preferences
        try:
            prefs = developer.user.notification_preferences
            if not prefs.email_match_summary:
                continue
        except NotificationPreference.DoesNotExist:
            continue
        
        # Get new matches this week
        new_matches = Match.objects.filter(
            developer=developer,
            created_at__gte=week_ago,
            job__is_active=True
        ).select_related('job', 'job__company').order_by('-match_score')[:5]
        
        if not new_matches:
            continue
        
        top_match = new_matches[0]
        match_count = new_matches.count()
        
        # Build summary body
        summary_lines = []
        for match in new_matches:
            summary_lines.append(
                f"• {match.job.title} at {match.job.company.name} ({match.match_score}% match)"
            )
        
        body = f"You have {match_count} new job matches this week!\n\n"
        body += "\n".join(summary_lines)
        body += "\n\nCheck out all your matches to find your next opportunity."
        
        send_notification.delay(
            user_id=developer.user.id,
            notification_type='match_summary',
            title=f"Weekly Summary: {match_count} new matches",
            body=body,
            link='/developer/matches',
            priority='normal',
            match_id=top_match.id,
            metadata={
                'match_count': match_count,
                'top_match_score': top_match.match_score,
            }
        )
        sent_count += 1
    
    logger.info(f"Sent {sent_count} weekly match summaries")
    return sent_count


@shared_task
def cleanup_old_notifications():
    """
    Delete notifications older than 90 days.
    Keep unread notifications for 180 days.
    """
    from .models import Notification, NotificationBatch
    
    now = timezone.now()
    
    # Delete read notifications older than 90 days
    read_cutoff = now - timedelta(days=90)
    read_deleted, _ = Notification.objects.filter(
        is_read=True,
        created_at__lt=read_cutoff
    ).delete()
    
    # Delete unread notifications older than 180 days
    unread_cutoff = now - timedelta(days=180)
    unread_deleted, _ = Notification.objects.filter(
        is_read=False,
        created_at__lt=unread_cutoff
    ).delete()
    
    # Delete old batches
    batch_cutoff = now - timedelta(days=30)
    batches_deleted, _ = NotificationBatch.objects.filter(
        status='sent',
        created_at__lt=batch_cutoff
    ).delete()
    
    logger.info(
        f"Cleanup: deleted {read_deleted} read, {unread_deleted} unread notifications, "
        f"{batches_deleted} batches"
    )
    
    return {
        'read_deleted': read_deleted,
        'unread_deleted': unread_deleted,
        'batches_deleted': batches_deleted,
    }


def _get_user_preferences(user) -> dict:
    """Get notification preferences for a user."""
    try:
        prefs = user.notification_preferences
        return {
            'email_new_match': prefs.email_new_match,
            'email_profile_viewed': prefs.email_profile_viewed,
            'email_company_contact': prefs.email_company_contact,
            'email_match_summary': prefs.email_match_summary,
            'email_frequency': prefs.email_frequency,
            'push_enabled': prefs.push_enabled,
        }
    except Exception:
        # Return defaults if no preferences exist
        return {
            'email_new_match': True,
            'email_profile_viewed': True,
            'email_company_contact': True,
            'email_match_summary': True,
            'email_frequency': 'immediate',
            'push_enabled': False,
        }


def _should_send_notification(notification_type: str, preferences: dict) -> bool:
    """Check if notification should be sent based on user preferences."""
    type_to_pref = {
        'match_found': 'email_new_match',
        'match_summary': 'email_match_summary',
        'profile_viewed': 'email_profile_viewed',
        'contacted': 'email_company_contact',
        'message_received': 'email_company_contact',
    }
    
    pref_key = type_to_pref.get(notification_type)
    if pref_key:
        return preferences.get(pref_key, True)
    
    # Allow other notification types by default
    return True
