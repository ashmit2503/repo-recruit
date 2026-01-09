"""
Custom authentication classes and token management for secure auth flow.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, Tuple

from django.conf import settings
from django.core.cache import cache
from rest_framework import authentication, exceptions
from rest_framework.request import Request
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken, AccessToken

logger = logging.getLogger(__name__)

# Cache key prefix for blacklisted access tokens
ACCESS_TOKEN_BLACKLIST_PREFIX = "blacklisted_access_token:"
# Cache key prefix for user session tracking
USER_SESSION_PREFIX = "user_session:"


class SecureJWTAuthentication(JWTAuthentication):
    """
    Enhanced JWT authentication that:
    - Checks if access token is blacklisted (for immediate revocation)
    - Validates user session is still active
    - Supports token extraction from httpOnly cookies
    """

    def authenticate(self, request: Request) -> Optional[Tuple]:
        # First try to get token from httpOnly cookie
        raw_token = request.COOKIES.get(settings.AUTH_COOKIE_NAME)
        
        # Fall back to Authorization header if no cookie
        if not raw_token:
            header = self.get_header(request)
            if header is None:
                return None
            raw_token = self.get_raw_token(header)
            if raw_token is None:
                return None
            raw_token = raw_token.decode('utf-8') if isinstance(raw_token, bytes) else raw_token

        # Check if this access token has been explicitly blacklisted
        if self._is_token_blacklisted(raw_token):
            logger.warning("Attempted use of blacklisted access token")
            raise exceptions.AuthenticationFailed("Token has been revoked")

        try:
            validated_token = self.get_validated_token(raw_token)
        except TokenError as e:
            raise InvalidToken(str(e))

        user = self.get_user(validated_token)
        
        # Verify the user's session is still valid
        if not self._is_session_valid(user.id, validated_token):
            logger.warning(f"Invalid session for user {user.id}")
            raise exceptions.AuthenticationFailed("Session has been invalidated")

        return (user, validated_token)

    def _is_token_blacklisted(self, token: str) -> bool:
        """Check if an access token has been explicitly blacklisted."""
        # Use a hash of the token to save cache space
        import hashlib
        token_hash = hashlib.sha256(token.encode()).hexdigest()[:32]
        return cache.get(f"{ACCESS_TOKEN_BLACKLIST_PREFIX}{token_hash}") is not None

    def _is_session_valid(self, user_id: int, token) -> bool:
        """
        Check if the user's session is still valid.
        This allows invalidating all sessions for a user (e.g., on password change).
        """
        session_invalidated_at = cache.get(f"{USER_SESSION_PREFIX}{user_id}:invalidated_at")
        if session_invalidated_at:
            # Get token issued time
            token_iat = token.get('iat')
            if token_iat and token_iat < session_invalidated_at:
                return False
        return True


def blacklist_access_token(token: str, expiry_seconds: Optional[int] = None) -> None:
    """
    Blacklist an access token to prevent its use until it expires.
    
    Args:
        token: The raw access token string
        expiry_seconds: How long to keep in blacklist (defaults to ACCESS_TOKEN_LIFETIME)
    """
    import hashlib
    token_hash = hashlib.sha256(token.encode()).hexdigest()[:32]
    
    if expiry_seconds is None:
        expiry_seconds = int(settings.SIMPLE_JWT['ACCESS_TOKEN_LIFETIME'].total_seconds())
    
    cache.set(
        f"{ACCESS_TOKEN_BLACKLIST_PREFIX}{token_hash}",
        True,
        timeout=expiry_seconds
    )
    logger.info(f"Access token blacklisted (hash: {token_hash[:8]}...)")


def invalidate_all_user_sessions(user_id: int) -> None:
    """
    Invalidate all existing sessions for a user.
    Useful for password changes, security events, etc.
    """
    import time
    cache.set(
        f"{USER_SESSION_PREFIX}{user_id}:invalidated_at",
        int(time.time()),
        timeout=int(settings.SIMPLE_JWT['REFRESH_TOKEN_LIFETIME'].total_seconds())
    )
    logger.info(f"All sessions invalidated for user {user_id}")


def get_tokens_for_user(user) -> dict:
    """
    Generate access and refresh tokens for a user with enhanced claims.
    """
    refresh = RefreshToken.for_user(user)
    
    # Add custom claims
    refresh['user_type'] = user.user_type
    refresh['email'] = user.email
    
    # Add a unique token ID for tracking
    import uuid
    refresh['jti'] = str(uuid.uuid4())
    refresh.access_token['jti'] = str(uuid.uuid4())
    
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
        'access_expiry': int((datetime.utcnow() + settings.SIMPLE_JWT['ACCESS_TOKEN_LIFETIME']).timestamp()),
        'refresh_expiry': int((datetime.utcnow() + settings.SIMPLE_JWT['REFRESH_TOKEN_LIFETIME']).timestamp()),
    }


def set_auth_cookies(response, tokens: dict) -> None:
    """
    Set secure httpOnly cookies for authentication tokens.
    """
    access_max_age = int(settings.SIMPLE_JWT['ACCESS_TOKEN_LIFETIME'].total_seconds())
    refresh_max_age = int(settings.SIMPLE_JWT['REFRESH_TOKEN_LIFETIME'].total_seconds())
    
    # Set access token cookie
    response.set_cookie(
        key=settings.AUTH_COOKIE_NAME,
        value=tokens['access'],
        max_age=access_max_age,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        path='/',
    )
    
    # Set refresh token cookie with more restricted path
    response.set_cookie(
        key=settings.AUTH_COOKIE_REFRESH_NAME,
        value=tokens['refresh'],
        max_age=refresh_max_age,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        path='/api/v1/auth/',  # Only sent to auth endpoints
    )


def clear_auth_cookies(response) -> None:
    """
    Clear all authentication cookies.
    """
    response.delete_cookie(
        key=settings.AUTH_COOKIE_NAME,
        path='/',
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )
    response.delete_cookie(
        key=settings.AUTH_COOKIE_REFRESH_NAME,
        path='/api/v1/auth/',
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )
