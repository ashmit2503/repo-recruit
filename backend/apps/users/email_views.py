"""
Email verification and password reset views.
"""

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .tokens import EmailVerificationToken, PasswordResetToken
from .email_service import get_email_service


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_verification_email(request):
    """
    Send email verification link to current user.
    """
    user = request.user
    
    if user.is_email_verified:
        return Response(
            {'detail': 'Email is already verified'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Create token
    token = EmailVerificationToken.create_for_user(user)
    
    # Send email
    email_service = get_email_service()
    success = email_service.send_verification_email(user, token.token)
    
    if success:
        return Response({'detail': 'Verification email sent'})
    return Response(
        {'detail': 'Failed to send email'},
        status=status.HTTP_500_INTERNAL_SERVER_ERROR
    )


@api_view(['POST'])
@permission_classes([AllowAny])
def verify_email(request):
    """
    Verify email with token.
    """
    token_value = request.data.get('token')
    
    if not token_value:
        return Response(
            {'detail': 'Token is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        token = EmailVerificationToken.objects.get(token=token_value)
    except EmailVerificationToken.DoesNotExist:
        return Response(
            {'detail': 'Invalid token'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if not token.is_valid:
        return Response(
            {'detail': 'Token has expired'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    token.use()
    
    # Send welcome email
    email_service = get_email_service()
    email_service.send_welcome_email(token.user)
    
    return Response({'detail': 'Email verified successfully'})


@api_view(['POST'])
@permission_classes([AllowAny])
def request_password_reset(request):
    """
    Request password reset email.
    """
    from django.contrib.auth import get_user_model
    User = get_user_model()
    
    email = request.data.get('email')
    
    if not email:
        return Response(
            {'detail': 'Email is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        # Don't reveal if user exists
        return Response({'detail': 'If the email exists, a reset link has been sent'})
    
    # Create token
    token = PasswordResetToken.create_for_user(user)
    
    # Send email
    email_service = get_email_service()
    email_service.send_password_reset(user, token.token)
    
    return Response({'detail': 'If the email exists, a reset link has been sent'})


@api_view(['POST'])
@permission_classes([AllowAny])
def reset_password(request):
    """
    Reset password with token.
    """
    token_value = request.data.get('token')
    new_password = request.data.get('password')
    
    if not token_value or not new_password:
        return Response(
            {'detail': 'Token and password are required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if len(new_password) < 8:
        return Response(
            {'detail': 'Password must be at least 8 characters'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        token = PasswordResetToken.objects.get(token=token_value)
    except PasswordResetToken.DoesNotExist:
        return Response(
            {'detail': 'Invalid token'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if not token.is_valid:
        return Response(
            {'detail': 'Token has expired'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    token.use(new_password)
    
    return Response({'detail': 'Password reset successfully'})
