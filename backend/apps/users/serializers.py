"""
Serializers for User authentication and profiles.
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Company, Developer, NotificationPreference

User = get_user_model()


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration."""

    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )

    class Meta:
        model = User
        fields = ['email', 'password', 'password_confirm', 'user_type', 'first_name', 'last_name']
        extra_kwargs = {
            'first_name': {'required': False},
            'last_name': {'required': False},
        }

    def validate(self, attrs):
        """Validate that passwords match."""
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({
                'password_confirm': 'Passwords do not match.'
            })
        return attrs

    def create(self, validated_data):
        """Create user with hashed password."""
        validated_data.pop('password_confirm')
        user = User.objects.create_user(**validated_data)
        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Custom JWT token serializer with additional user data."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        # Add custom claims
        token['user_type'] = user.user_type
        token['email'] = user.email
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        # Add user info to response
        data['user'] = {
            'id': self.user.id,
            'email': self.user.email,
            'user_type': self.user.user_type,
            'first_name': self.user.first_name,
            'last_name': self.user.last_name,
        }
        return data


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model."""

    class Meta:
        model = User
        fields = ['id', 'email', 'user_type', 'first_name', 'last_name', 
                  'is_email_verified', 'created_at']
        read_only_fields = ['id', 'email', 'user_type', 'is_email_verified', 'created_at']


class DeveloperProfileSerializer(serializers.ModelSerializer):
    """Serializer for Developer profile."""

    user = UserSerializer(read_only=True)
    is_github_connected = serializers.ReadOnlyField()
    primary_languages = serializers.SerializerMethodField()

    class Meta:
        model = Developer
        fields = [
            'id', 'user', 'github_username', 'github_avatar_url', 'github_profile_url',
            'github_connected_at', 'is_github_connected',
            'full_name', 'bio', 'location', 'website',
            'overall_score', 'experience_level', 'specialization',
            'profile_analyzed', 'analysis_date', 'analysis_in_progress',
            'analysis_status', 'analysis_total_repos', 'analysis_completed_repos',
            'total_repositories', 'total_stars', 'total_forks', 'total_commits',
            'contribution_years', 'primary_languages',
            'looking_for_job', 'preferred_locations', 'remote_preference',
            'expected_salary_min', 'expected_salary_max', 'salary_currency',
            'job_types_interested',
            'profile_visibility', 'show_repos', 'allow_contact',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'user', 'github_username', 'github_avatar_url', 'github_profile_url',
            'github_connected_at', 'is_github_connected',
            'overall_score', 'experience_level', 'specialization',
            'profile_analyzed', 'analysis_date', 'analysis_in_progress',
            'analysis_status', 'analysis_total_repos', 'analysis_completed_repos',
            'total_repositories', 'total_stars', 'total_forks', 'total_commits',
            'contribution_years', 'primary_languages',
            'created_at', 'updated_at'
        ]

    def get_primary_languages(self, obj):
        """Convert primary_languages to Record<string, number> format for frontend."""
        languages = obj.primary_languages
        if not languages:
            return {}
        # If it's already a dict, return as-is
        if isinstance(languages, dict):
            return languages
        # If it's a list of dicts with 'name' and 'bytes'/'percentage', convert
        if isinstance(languages, list):
            return {lang.get('name', 'Unknown'): lang.get('bytes', 0) for lang in languages if lang.get('name')}
        return {}


class DeveloperPublicSerializer(serializers.ModelSerializer):
    """Public serializer for Developer (limited fields for companies)."""

    class Meta:
        model = Developer
        fields = [
            'id', 'github_username', 'github_avatar_url',
            'full_name', 'bio', 'location',
            'overall_score', 'experience_level', 'specialization',
            'total_repositories', 'total_stars', 'primary_languages',
            'looking_for_job', 'remote_preference',
            'expected_salary_min', 'expected_salary_max', 'salary_currency'
        ]


class CompanyProfileSerializer(serializers.ModelSerializer):
    """Serializer for Company profile."""

    user = UserSerializer(read_only=True)
    jobs_count = serializers.SerializerMethodField()

    class Meta:
        model = Company
        fields = [
            'id', 'user', 'name', 'description', 'logo', 'website',
            'size', 'founded_year', 'industry', 'headquarters',
            'additional_locations',
            'linkedin_url', 'twitter_url', 'github_url',
            'contact_email', 'allow_direct_messages',
            'jobs_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user', 'jobs_count', 'created_at', 'updated_at']

    def get_jobs_count(self, obj):
        """Get count of active jobs."""
        return obj.jobs.filter(is_active=True).count() if hasattr(obj, 'jobs') else 0


class CompanyPublicSerializer(serializers.ModelSerializer):
    """Public serializer for Company (for job listings)."""

    class Meta:
        model = Company
        fields = [
            'id', 'name', 'description', 'logo', 'website',
            'size', 'industry', 'headquarters'
        ]


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    """Serializer for notification preferences."""

    class Meta:
        model = NotificationPreference
        fields = [
            'email_new_match', 'email_profile_viewed', 'email_company_contact',
            'email_match_summary', 'email_frequency', 'push_enabled'
        ]


class ChangePasswordSerializer(serializers.Serializer):
    """Serializer for password change."""

    old_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(
        required=True,
        write_only=True,
        validators=[validate_password]
    )
    new_password_confirm = serializers.CharField(required=True, write_only=True)

    def validate_old_password(self, value):
        """Validate old password is correct."""
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Current password is incorrect.')
        return value

    def validate(self, attrs):
        """Validate new passwords match."""
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({
                'new_password_confirm': 'New passwords do not match.'
            })
        return attrs

    def save(self):
        """
        Save new password and invalidate all existing sessions.
        This forces re-authentication with the new password.
        """
        from .authentication import invalidate_all_user_sessions
        
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save()
        
        # Invalidate all existing sessions for security
        # This prevents old tokens from being used after password change
        invalidate_all_user_sessions(user.id)
        
        return user
