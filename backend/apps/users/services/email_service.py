import logging
from typing import Optional

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags

logger = logging.getLogger(__name__)


class EmailService:
    def __init__(self):
        self.from_email = settings.DEFAULT_FROM_EMAIL

    def send_verification_email(self, user, verification_token: str) -> bool:
        verification_url = f"{settings.FRONTEND_URL}/verify-email?token={verification_token}"
        subject = "Verify your RepoRecruit email"
        context = {'user': user, 'verification_url': verification_url}
        return self._send_template_email(
            to_email=user.email,
            subject=subject,
            template='emails/verify_email.html',
            context=context,
        )

    def send_welcome_email(self, user) -> bool:
        subject = "Welcome to RepoRecruit!"
        context = {'user': user, 'login_url': f"{settings.FRONTEND_URL}/login"}
        return self._send_template_email(
            to_email=user.email,
            subject=subject,
            template='emails/welcome.html',
            context=context,
        )

    def send_match_notification(
        self, user, match_score: int, job_title: str, company_name: str
    ) -> bool:
        subject = f"New job match: {job_title} at {company_name}"
        context = {
            'user': user,
            'match_score': match_score,
            'job_title': job_title,
            'company_name': company_name,
            'matches_url': f"{settings.FRONTEND_URL}/developer/matches",
        }
        return self._send_template_email(
            to_email=user.email,
            subject=subject,
            template='emails/new_match.html',
            context=context,
        )

    def send_password_reset(self, user, reset_token: str) -> bool:
        reset_url = f"{settings.FRONTEND_URL}/reset-password?token={reset_token}"
        subject = "Reset your RepoRecruit password"
        context = {'user': user, 'reset_url': reset_url}
        return self._send_template_email(
            to_email=user.email,
            subject=subject,
            template='emails/password_reset.html',
            context=context,
        )

    def _send_template_email(self, to_email: str, subject: str, template: str, context: dict) -> bool:
        try:
            try:
                html_message = render_to_string(template, context)
                plain_message = strip_tags(html_message)
            except Exception:
                html_message = None
                plain_message = f"Hi {context.get('user', {})},\n\n{subject}"

            send_mail(
                subject=subject,
                message=plain_message,
                from_email=self.from_email,
                recipient_list=[to_email],
                html_message=html_message,
                fail_silently=False,
            )
            logger.info(f"Sent email to {to_email}: {subject}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {e}")
            return False


# Singleton
_email_service = None


def get_email_service() -> EmailService:
    global _email_service
    if _email_service is None:
        _email_service = EmailService()
    return _email_service
