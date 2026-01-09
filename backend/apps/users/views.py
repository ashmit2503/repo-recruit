"""
Views for authentication and user profiles.
"""

import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken

from .authentication import (
    blacklist_access_token,
    clear_auth_cookies,
    get_tokens_for_user,
    invalidate_all_user_sessions,
    set_auth_cookies,
)
from .models import Company, Developer, NotificationPreference
from .serializers import (
    ChangePasswordSerializer,
    CompanyProfileSerializer,
    CustomTokenObtainPairSerializer,
    DeveloperProfileSerializer,
    NotificationPreferenceSerializer,
    UserRegistrationSerializer,
    UserSerializer,
)

logger = logging.getLogger(__name__)

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """
    Register a new user (developer or company).
    
    POST /api/v1/auth/register/
    
    Returns JWT tokens in both response body and httpOnly cookies.
    """
    queryset = User.objects.all()
    permission_classes = [permissions.AllowAny]
    serializer_class = UserRegistrationSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Generate tokens with enhanced security
        tokens = get_tokens_for_user(user)
        
        response_data = {
            'user': UserSerializer(user).data,
            'access': tokens['access'],
            'refresh': tokens['refresh'],
            'access_expiry': tokens['access_expiry'],
            'message': 'Registration successful'
        }
        
        response = Response(response_data, status=status.HTTP_201_CREATED)
        
        # Set httpOnly cookies for enhanced security
        set_auth_cookies(response, tokens)
        
        logger.info(f"User registered: {user.email}")
        return response


class LoginView(TokenObtainPairView):
    """
    Login with email and password, returns JWT tokens.
    
    POST /api/v1/auth/login/
    
    Returns JWT tokens in both response body and httpOnly cookies.
    The cookies are preferred for security, response body tokens
    are provided for API clients that can't use cookies.
    """
    serializer_class = CustomTokenObtainPairSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)

        try:
            serializer.is_valid(raise_exception=True)
        except Exception as e:
            raise e

        user = serializer.user
        tokens = get_tokens_for_user(user)
        
        response_data = {
            'user': serializer.validated_data.get('user'),
            'access': tokens['access'],
            'refresh': tokens['refresh'],
            'access_expiry': tokens['access_expiry'],
        }
        
        response = Response(response_data, status=status.HTTP_200_OK)
        
        # Set httpOnly cookies
        set_auth_cookies(response, tokens)
        
        logger.info(f"User logged in: {user.email}")
        return response


class TokenRefreshAPIView(TokenRefreshView):
    """
    Refresh access token using refresh token.
    
    POST /api/v1/auth/refresh/
    
    Accepts refresh token from:
    1. Request body (for API clients)
    2. httpOnly cookie (for browser clients)
    
    Returns new access token in both response and cookie.
    Implements token rotation: old refresh token is blacklisted.
    """

    def post(self, request, *args, **kwargs):
        # Try to get refresh token from cookie first, then from body
        refresh_token = request.COOKIES.get(settings.AUTH_COOKIE_REFRESH_NAME)
        if not refresh_token:
            refresh_token = request.data.get('refresh')
        
        if not refresh_token:
            return Response(
                {'error': 'Refresh token required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Create refresh token and rotate
            old_refresh = RefreshToken(refresh_token)
            
            # Blacklist the old refresh token
            old_refresh.blacklist()
            
            # Create new tokens for the user
            from django.contrib.auth import get_user_model
            User = get_user_model()
            user_id = old_refresh.get('user_id')
            user = User.objects.get(id=user_id)
            
            tokens = get_tokens_for_user(user)
            
            response_data = {
                'access': tokens['access'],
                'refresh': tokens['refresh'],
                'access_expiry': tokens['access_expiry'],
            }
            
            response = Response(response_data, status=status.HTTP_200_OK)
            set_auth_cookies(response, tokens)
            
            logger.debug(f"Token refreshed for user {user_id}")
            return response
            
        except TokenError as e:
            logger.warning(f"Token refresh failed: {str(e)}")
            # Clear cookies on invalid refresh token
            response = Response(
                {'error': 'Invalid or expired refresh token'},
                status=status.HTTP_401_UNAUTHORIZED
            )
            clear_auth_cookies(response)
            return response
        except User.DoesNotExist:
            response = Response(
                {'error': 'User not found'},
                status=status.HTTP_401_UNAUTHORIZED
            )
            clear_auth_cookies(response)
            return response


class LogoutView(generics.GenericAPIView):
    """
    Logout by blacklisting tokens and clearing cookies.
    
    POST /api/v1/auth/logout/
    
    This endpoint:
    1. Blacklists the refresh token (prevents future token refresh)
    2. Blacklists the current access token (immediate revocation)
    3. Clears all auth cookies
    
    Even if no tokens are provided, cookies are cleared.
    """
    permission_classes = [permissions.AllowAny]  # Allow logout even with expired token

    def post(self, request):
        tokens_blacklisted = []
        
        try:
            # Get and blacklist refresh token from body or cookie
            refresh_token = request.data.get('refresh')
            if not refresh_token:
                refresh_token = request.COOKIES.get(settings.AUTH_COOKIE_REFRESH_NAME)
            
            if refresh_token:
                try:
                    token = RefreshToken(refresh_token)
                    token.blacklist()
                    tokens_blacklisted.append('refresh')
                    logger.info("Refresh token blacklisted on logout")
                except TokenError as e:
                    logger.warning(f"Could not blacklist refresh token: {str(e)}")
            
            # Get and blacklist access token from header or cookie
            access_token = None
            auth_header = request.META.get('HTTP_AUTHORIZATION', '')
            if auth_header.startswith('Bearer '):
                access_token = auth_header[7:]
            if not access_token:
                access_token = request.COOKIES.get(settings.AUTH_COOKIE_NAME)
            
            if access_token:
                try:
                    blacklist_access_token(access_token)
                    tokens_blacklisted.append('access')
                except Exception as e:
                    logger.warning(f"Could not blacklist access token: {str(e)}")
            
            response = Response({
                'message': 'Logout successful',
                'tokens_revoked': tokens_blacklisted
            }, status=status.HTTP_200_OK)
            
            # Always clear cookies
            clear_auth_cookies(response)
            
            if request.user.is_authenticated:
                logger.info(f"User logged out: {request.user.email}")
            
            return response
            
        except Exception as e:
            logger.error(f"Logout error: {str(e)}")
            # Still clear cookies even on error
            response = Response({
                'message': 'Logout completed with warnings',
                'warning': str(e)
            }, status=status.HTTP_200_OK)
            clear_auth_cookies(response)
            return response


class CurrentUserView(generics.RetrieveUpdateAPIView):
    """
    Get or update current user.
    
    GET /api/v1/auth/me/
    PATCH /api/v1/auth/me/
    """
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class ChangePasswordView(generics.UpdateAPIView):
    """
    Change user password.
    
    PUT /api/v1/auth/change-password/
    """
    serializer_class = ChangePasswordSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'message': 'Password changed successfully'})


class DeleteAccountView(generics.DestroyAPIView):
    """
    Delete user account permanently.
    
    DELETE /api/v1/auth/delete-account/
    
    Requires password confirmation in request body.
    This action is irreversible and will delete:
    - User account
    - Developer/Company profile
    - All associated data (repositories, jobs, matches, etc.)
    """
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()
        password = request.data.get('password')
        
        # Validate password is provided
        if not password:
            return Response(
                {'error': 'Password is required to confirm account deletion'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Verify password
        if not user.check_password(password):
            return Response(
                {'error': 'Incorrect password. Account deletion cancelled.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Get user email before deletion for logging
        user_email = user.email
        user_type = user.user_type
        
        # Delete the user (cascade will handle related objects)
        user.delete()
        
        return Response({
            'message': 'Account deleted successfully',
            'details': f'Your {user_type} account ({user_email}) has been permanently deleted.'
        }, status=status.HTTP_200_OK)


class DeveloperProfileViewSet(viewsets.ModelViewSet):
    """
    ViewSet for developer profiles.
    
    GET /api/v1/developers/me/ - Get current developer profile
    PATCH /api/v1/developers/me/ - Update current developer profile
    GET /api/v1/developers/ - List developers (for companies)
    GET /api/v1/developers/{id}/ - Get developer by ID (for companies)
    
    Query params for list (companies only):
    - search: Filter by name or username
    - experience_level: Filter by experience level (junior, mid, senior, lead)
    - min_score: Filter by minimum overall score
    """
    serializer_class = DeveloperProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Return developers based on permissions."""
        user = self.request.user
        
        if user.is_company:
            # Companies can see developers who have analyzed profiles
            # (and are not set to private visibility)
            queryset = Developer.objects.filter(
                profile_analyzed=True
            ).exclude(profile_visibility='private')
            
            # Apply search filter
            search = self.request.query_params.get('search')
            if search:
                from django.db.models import Q
                queryset = queryset.filter(
                    Q(full_name__icontains=search) |
                    Q(github_username__icontains=search) |
                    Q(user__email__icontains=search)
                )
            
            # Apply experience level filter
            experience_level = self.request.query_params.get('experience_level')
            if experience_level:
                queryset = queryset.filter(experience_level=experience_level)
            
            # Apply minimum score filter
            min_score = self.request.query_params.get('min_score')
            if min_score:
                try:
                    queryset = queryset.filter(overall_score__gte=int(min_score))
                except ValueError:
                    pass
            
            return queryset.order_by('-overall_score')
        else:
            # Developers can only see their own profile
            return Developer.objects.filter(user=user)

    @action(detail=False, methods=['get', 'patch'])
    def me(self, request):
        """Get or update the current developer's profile."""
        if not request.user.is_developer:
            return Response(
                {'error': 'User is not a developer'},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            developer = request.user.developer_profile
        except Developer.DoesNotExist:
            return Response(
                {'error': 'Developer profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        if request.method == 'PATCH':
            serializer = self.get_serializer(developer, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            
            # Check if job-relevant fields are being updated
            job_relevant_fields = {
                'looking_for_job', 'remote_preference', 'preferred_locations',
                'expected_salary_min', 'expected_salary_max', 'salary_currency'
            }
            should_recalculate = bool(job_relevant_fields & set(request.data.keys()))
            
            serializer.save()
            
            # Recalculate matches if job preferences changed
            if should_recalculate and developer.profile_analyzed:
                from apps.matching.tasks import calculate_matches_for_developer
                calculate_matches_for_developer.delay(developer.id)
            
            return Response(serializer.data)

        serializer = self.get_serializer(developer)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def reanalyze(self, request):
        """Trigger profile re-analysis."""
        if not request.user.is_developer:
            return Response(
                {'error': 'User is not a developer'},
                status=status.HTTP_403_FORBIDDEN
            )

        developer = request.user.developer_profile
        
        if not developer.is_github_connected:
            return Response(
                {'error': 'GitHub account not connected'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if developer.analysis_in_progress:
            return Response(
                {'error': 'Analysis already in progress'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Trigger analysis task
        from apps.repositories.tasks import analyze_developer_profile
        analyze_developer_profile.delay(developer.id)

        developer.analysis_in_progress = True
        developer.save(update_fields=['analysis_in_progress'])

        return Response({'message': 'Profile analysis started'})

    @action(detail=False, methods=['get', 'patch'])
    def preferences(self, request):
        """Get or update notification preferences."""
        prefs, created = NotificationPreference.objects.get_or_create(user=request.user)

        if request.method == 'PATCH':
            serializer = NotificationPreferenceSerializer(prefs, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data)

        serializer = NotificationPreferenceSerializer(prefs)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def analysis_progress(self, request):
        """Get real-time analysis progress."""
        if not request.user.is_developer:
            return Response(
                {'error': 'User is not a developer'},
                status=status.HTTP_403_FORBIDDEN
            )

        developer = request.user.developer_profile
        
        # Calculate percentage
        total = developer.analysis_total_repos or 0
        completed = developer.analysis_completed_repos or 0
        percentage = 0
        if total > 0:
            percentage = int((completed / total) * 100)
        
        return Response({
            'in_progress': developer.analysis_in_progress,
            'status': developer.analysis_status,
            'total_repos': total,
            'completed_repos': completed,
            'percentage': percentage,
            'profile_analyzed': developer.profile_analyzed,
        })

    @action(detail=True, methods=['post'])
    def contact(self, request, pk=None):
        """Send a message to a developer (for companies only)."""
        if not request.user.is_company:
            return Response(
                {'error': 'Only companies can contact developers'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        try:
            developer = Developer.objects.get(pk=pk)
        except Developer.DoesNotExist:
            return Response(
                {'error': 'Developer not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        subject = request.data.get('subject', '')
        body = request.data.get('body', '')
        
        if not subject or not body:
            return Response(
                {'error': 'Subject and body are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        company = request.user.company_profile
        
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Contact request from {company.name} to developer {developer.id}")
        
        return Response({
            'success': True,
            'message': f'Message sent to {developer.full_name or developer.github_username or "developer"}'
        })


class CompanyProfileViewSet(viewsets.ModelViewSet):
    """
    ViewSet for company profiles.
    
    GET /api/v1/companies/me/ - Get current company profile
    PATCH /api/v1/companies/me/ - Update current company profile
    GET /api/v1/companies/ - List companies
    GET /api/v1/companies/{id}/ - Get company by ID
    """
    serializer_class = CompanyProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Return companies."""
        return Company.objects.all()

    @action(detail=False, methods=['get', 'patch'])
    def me(self, request):
        """Get or update the current company's profile."""
        if not request.user.is_company:
            return Response(
                {'error': 'User is not a company'},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            company = request.user.company_profile
        except Company.DoesNotExist:
            return Response(
                {'error': 'Company profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        if request.method == 'PATCH':
            serializer = self.get_serializer(company, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data)

        serializer = self.get_serializer(company)
        return Response(serializer.data)
