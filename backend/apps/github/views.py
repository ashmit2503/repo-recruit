"""
GitHub OAuth views for RepoRecruit.
Handles the OAuth flow to connect developer's GitHub account.
"""

import logging
from urllib.parse import urlencode
import sys

import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.shortcuts import redirect
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.users.models import Developer

from .client import GitHubClient
from .utils import encrypt_token, decrypt_token, generate_oauth_state, validate_oauth_state

logger = logging.getLogger(__name__)

User = get_user_model()

GITHUB_AUTHORIZE_URL = 'https://github.com/login/oauth/authorize'
GITHUB_TOKEN_URL = 'https://github.com/login/oauth/access_token'


class GitHubAuthView(APIView):
    """
    Initiate GitHub OAuth flow.
    
    GET /api/v1/github/auth/
    
    Returns the GitHub authorization URL for the frontend to redirect to.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        # Only developers can connect GitHub
        if not request.user.is_developer:
            return Response(
                {'error': 'Only developers can connect GitHub'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Generate state that includes user ID (stored in cache)
        state = generate_oauth_state(request.user.id)

        # Build GitHub authorization URL
        params = {
            'client_id': settings.GITHUB_CLIENT_ID,
            'redirect_uri': settings.GITHUB_CALLBACK_URL,
            'scope': ' '.join(settings.GITHUB_SCOPES),
            'state': state,
        }
        
        auth_url = f"{GITHUB_AUTHORIZE_URL}?{urlencode(params)}"
        
        return Response({
            'authorization_url': auth_url,
            'message': 'Redirect user to this URL to authorize GitHub access'
        })


class GitHubCallbackView(APIView):
    """
    Handle GitHub OAuth callback.
    
    GET /api/v1/github/callback/?code=xxx&state=xxx
    
    Exchanges the authorization code for an access token,
    fetches user data, and updates the developer profile.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        try:
            # Get code and state from query params
            code = request.query_params.get('code')
            state = request.query_params.get('state')
            error = request.query_params.get('error')

            # Handle error from GitHub
            if error:
                error_description = request.query_params.get('error_description', 'Unknown error')
                logger.warning(f"GitHub OAuth error: {error} - {error_description}")
                return redirect(f"{settings.FRONTEND_URL}/developer/profile?error=github_denied")

            # Validate required parameters
            if not code:
                return redirect(f"{settings.FRONTEND_URL}/developer/profile?error=no_code")

            # Validate state and get user ID from cache
            is_valid, user_id = validate_oauth_state(state)
            if not is_valid:
                logger.warning("GitHub OAuth state invalid or expired")
                return redirect(f"{settings.FRONTEND_URL}/developer/profile?error=invalid_state")

            # Get the user
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                logger.error(f"User {user_id} not found for OAuth callback")
                return redirect(f"{settings.FRONTEND_URL}/login?error=user_not_found")

            if not user.is_developer:
                return redirect(f"{settings.FRONTEND_URL}/developer/profile?error=not_developer")

            # Exchange code for access token
            try:
                token_response = requests.post(
                    GITHUB_TOKEN_URL,
                    data={
                        'client_id': settings.GITHUB_CLIENT_ID,
                        'client_secret': settings.GITHUB_CLIENT_SECRET,
                        'code': code,
                        'redirect_uri': settings.GITHUB_CALLBACK_URL,
                    },
                    headers={'Accept': 'application/json'},
                    timeout=10
                )
                token_response.raise_for_status()
                token_data = token_response.json()
            except requests.RequestException as e:
                logger.error(f"Error exchanging code for token: {e}")
                return redirect(f"{settings.FRONTEND_URL}/developer/profile?error=token_exchange_failed")

            if 'error' in token_data:
                logger.error(f"GitHub token error: {token_data}")
                return redirect(f"{settings.FRONTEND_URL}/developer/profile?error=token_error")

            access_token = token_data.get('access_token')
            if not access_token:
                return redirect(f"{settings.FRONTEND_URL}/developer/profile?error=no_token")

            # Fetch GitHub user data
            try:
                github_client = GitHubClient(access_token)
                user_info = github_client.get_user_info()
            except Exception as e:
                logger.error(f"Error fetching GitHub user info: {e}")
                return redirect(f"{settings.FRONTEND_URL}/developer/profile?error=fetch_failed")

            # Check if this GitHub account is already connected to another user
            github_id = int(user_info['id'])
            existing = Developer.objects.filter(github_id=github_id).exclude(user=user).first()
            if existing:
                return redirect(f"{settings.FRONTEND_URL}/developer/profile?error=github_already_connected")

            # Encrypt and store the access token
            try:
                encrypted_token = encrypt_token(access_token)
            except Exception as e:
                logger.error(f"Token encryption failed: {e}")
                encrypted_token = access_token

            # Get fresh developer profile
            try:
                developer = Developer.objects.get(user=user)
            except Developer.DoesNotExist:
                developer = Developer.objects.create(user=user)

            # Update fields
            developer.github_id = github_id
            developer.github_username = user_info['login']
            developer.github_access_token = encrypted_token
            developer.github_avatar_url = user_info.get('avatar_url')
            developer.github_profile_url = user_info.get('html_url')
            developer.github_connected_at = timezone.now()
            
            # Optional fields
            if not developer.full_name:
                developer.full_name = user_info.get('name') or ''
            if not developer.bio:
                developer.bio = user_info.get('bio') or ''
            if not developer.location:
                developer.location = user_info.get('location') or ''
            if not developer.website:
                developer.website = user_info.get('blog') or ''

            developer.analysis_in_progress = True
            
            developer.save()

            # Trigger profile analysis task
            from apps.repositories.tasks import analyze_developer_profile
            analyze_developer_profile.delay(developer.id)

            logger.info(f"GitHub connected for developer {developer.id}: {user_info['login']}")

            # Redirect to frontend with success
            return redirect(f"{settings.FRONTEND_URL}/developer/profile?github=connected")

        except Exception as e:
            logger.error(f"Error updating developer profile: {e}")
            return redirect(f"{settings.FRONTEND_URL}/developer/profile?error=update_failed")


class GitHubDisconnectView(APIView):
    """
    Disconnect GitHub account.
    
    POST /api/v1/github/disconnect/
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if not request.user.is_developer:
            return Response(
                {'error': 'Only developers can disconnect GitHub'},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            developer = request.user.developer_profile
            
            if not developer.is_github_connected:
                return Response(
                    {'error': 'GitHub account not connected'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Attempt to revoke the token at GitHub if we have one stored
            revoked = False
            if developer.github_access_token:
                try:
                    # Decrypt token if encrypted
                    token = decrypt_token(developer.github_access_token) or developer.github_access_token

                    revoke_url = f"https://api.github.com/applications/{settings.GITHUB_CLIENT_ID}/token"
                    # Use HTTP Basic auth with client_id:client_secret as required by GitHub
                    resp = requests.delete(
                        revoke_url,
                        auth=(settings.GITHUB_CLIENT_ID, settings.GITHUB_CLIENT_SECRET),
                        json={"access_token": token},
                        headers={"Accept": "application/vnd.github+json"},
                        timeout=10
                    )

                    if resp.status_code in (204, 200):
                        logger.info(f"GitHub token revoked for developer {developer.id}")
                        revoked = True
                    else:
                        logger.warning(f"GitHub token revocation returned {resp.status_code}: {resp.text}")
                except Exception as e:
                    logger.error(f"Error revoking GitHub token for developer {developer.id}: {e}")

            # Clear GitHub data (but keep analysis results)
            developer.github_id = None
            developer.github_username = None
            developer.github_access_token = None
            developer.github_avatar_url = None
            developer.github_profile_url = None
            developer.github_connected_at = None
            developer.save()

            if revoked:
                return Response({'message': 'GitHub account disconnected and token revoked'})
            else:
                return Response({'message': 'GitHub account disconnected (token revocation may have failed)'})

        except Exception as e:
            logger.error(f"Error disconnecting GitHub: {e}")
            return Response(
                {'error': 'Failed to disconnect GitHub account'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class GitHubStatusView(APIView):
    """
    Check GitHub connection status.
    
    GET /api/v1/github/status/
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not request.user.is_developer:
            return Response(
                {'error': 'Only developers have GitHub connection'},
                status=status.HTTP_403_FORBIDDEN
            )

        developer = request.user.developer_profile
        
        data = {
            'connected': developer.is_github_connected,
            'username': developer.github_username,
            'avatar_url': developer.github_avatar_url,
            'profile_url': developer.github_profile_url,
            'connected_at': developer.github_connected_at,
            'profile_analyzed': developer.profile_analyzed,
            'analysis_in_progress': developer.analysis_in_progress,
        }

        # Check rate limit if connected
        if developer.is_github_connected and developer.github_access_token:
            try:
                client = GitHubClient(developer.github_access_token)
                data['rate_limit'] = client.check_rate_limit()
            except Exception:
                data['rate_limit'] = None

        return Response(data)
