"""Celery tasks for Users app."""

import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task
def cleanup_expired_tokens():
    """Clean up expired JWT tokens."""
    from rest_framework_simplejwt.token_blacklist.models import OutstandingToken
    from django.utils import timezone
    
    expired = OutstandingToken.objects.filter(expires_at__lt=timezone.now())
    count = expired.count()
    expired.delete()
    
    logger.info(f"Cleaned up {count} expired tokens")
    return count
