"""
Signals for Users app.
Automatically creates Developer or Company profile when a User is created.
"""

from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Company, Developer, NotificationPreference


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_profile(sender, instance, created, **kwargs):
    """
    Create Developer or Company profile when a User is created.
    """
    if created:
        if instance.user_type == 'developer':
            Developer.objects.create(user=instance)
        elif instance.user_type == 'company':
            Company.objects.create(user=instance, name=instance.email.split('@')[0])
        
        # Create notification preferences for all users
        NotificationPreference.objects.create(user=instance)
