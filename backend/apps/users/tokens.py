"""
Email verification model and utilities.
"""

import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone


class EmailVerificationToken(models.Model):
    """Token for email verification."""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='verification_tokens'
    )
    token = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)

    class Meta:
        db_table = 'email_verification_tokens'

    @classmethod
    def create_for_user(cls, user):
        """Create a new verification token for a user."""
        token = secrets.token_urlsafe(32)
        expires_at = timezone.now() + timedelta(hours=24)
        
        return cls.objects.create(
            user=user,
            token=token,
            expires_at=expires_at
        )

    @property
    def is_valid(self):
        """Check if token is still valid."""
        return not self.used and timezone.now() < self.expires_at

    def use(self):
        """Mark token as used and verify user email."""
        if not self.is_valid:
            return False
        
        self.used = True
        self.save()
        
        self.user.is_email_verified = True
        self.user.save(update_fields=['is_email_verified'])
        
        return True


class PasswordResetToken(models.Model):
    """Token for password reset."""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='password_reset_tokens'
    )
    token = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)

    class Meta:
        db_table = 'password_reset_tokens'

    @classmethod
    def create_for_user(cls, user):
        """Create a new password reset token."""
        token = secrets.token_urlsafe(32)
        expires_at = timezone.now() + timedelta(hours=1)
        
        return cls.objects.create(
            user=user,
            token=token,
            expires_at=expires_at
        )

    @property
    def is_valid(self):
        return not self.used and timezone.now() < self.expires_at

    def use(self, new_password: str):
        """Use token to reset password."""
        if not self.is_valid:
            return False
        
        self.used = True
        self.save()
        
        self.user.set_password(new_password)
        self.user.save()
        
        return True
