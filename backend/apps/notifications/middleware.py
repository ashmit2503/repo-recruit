"""
WebSocket authentication middleware for Django Channels.

Provides JWT authentication for WebSocket connections.
"""

import logging
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.middleware import BaseMiddleware
from django.contrib.auth.models import AnonymousUser

logger = logging.getLogger(__name__)


class JWTAuthMiddleware(BaseMiddleware):
    """
    Custom middleware that authenticates WebSocket connections using JWT tokens.
    
    The token can be provided via:
    1. Query string parameter: ws://...?token=<jwt_token>
    2. Subprotocol: Used by some WebSocket clients
    
    Usage in ASGI config:
        JWTAuthMiddleware(URLRouter(websocket_urlpatterns))
    """

    async def __call__(self, scope, receive, send):
        """Process the WebSocket connection and authenticate."""
        # Get the token from query string
        query_string = scope.get('query_string', b'').decode()
        query_params = parse_qs(query_string)
        token = query_params.get('token', [None])[0]
        
        if token:
            # Authenticate using JWT token
            scope['user'] = await self.get_user_from_token(token)
        else:
            # No token provided
            scope['user'] = AnonymousUser()
        
        return await super().__call__(scope, receive, send)

    @database_sync_to_async
    def get_user_from_token(self, token: str):
        """
        Validate JWT token and return the associated user.
        
        Args:
            token: JWT access token string
            
        Returns:
            User object if valid, AnonymousUser otherwise
        """
        from django.contrib.auth import get_user_model
        from rest_framework_simplejwt.tokens import AccessToken
        from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
        
        User = get_user_model()
        
        try:
            # Validate the token
            access_token = AccessToken(token)
            
            # Get user ID from token payload
            user_id = access_token.payload.get('user_id')
            
            if user_id:
                try:
                    user = User.objects.get(id=user_id)
                    if user.is_active:
                        return user
                    else:
                        logger.warning(f"Inactive user {user_id} attempted WebSocket connection")
                except User.DoesNotExist:
                    logger.warning(f"User {user_id} from token not found")
            
        except TokenError as e:
            logger.debug(f"Invalid token: {e}")
        except InvalidToken as e:
            logger.debug(f"Token validation failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error during token validation: {e}")
        
        return AnonymousUser()


class QueryAuthMiddleware(BaseMiddleware):
    """
    Alternative middleware that supports session-based auth from cookies.
    
    Useful for browser-based WebSocket connections where cookies are available.
    Falls back to anonymous if no session is found.
    """

    async def __call__(self, scope, receive, send):
        """Process connection and attach user from session."""
        from channels.auth import AuthMiddlewareStack
        
        # Use Django Channels built-in auth if session is available
        if 'session' in scope:
            from channels.auth import get_user
            scope['user'] = await get_user(scope)
        else:
            scope['user'] = AnonymousUser()
        
        return await super().__call__(scope, receive, send)


def JWTAuthMiddlewareStack(inner):
    """
    Convenience function to create a middleware stack with JWT auth.
    
    Usage:
        application = ProtocolTypeRouter({
            "websocket": JWTAuthMiddlewareStack(
                URLRouter(websocket_urlpatterns)
            ),
        })
    """
    return JWTAuthMiddleware(inner)
