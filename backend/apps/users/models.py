"""
User models for RepoRecruit.

Includes:
- Custom User model (email-based authentication)
- Developer profile model (GitHub integration)
- Company profile model
"""

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    """Custom user manager using email as the unique identifier."""

    def create_user(self, email, password=None, **extra_fields):
        """Create and save a regular user with the given email and password."""
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """Create and save a superuser with the given email and password."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('user_type', 'developer')

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """
    Custom User model using email as the primary identifier.
    Users can be either 'developer' or 'company' type.
    """

    USER_TYPE_CHOICES = [
        ('developer', 'Developer'),
        ('company', 'Company'),
    ]

    # Remove username field, use email instead
    username = None
    email = models.EmailField('email address', unique=True)
    
    # User type determines which profile to create
    user_type = models.CharField(
        max_length=20,
        choices=USER_TYPE_CHOICES,
        default='developer'
    )
    
    # Additional fields
    is_email_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Use email as the username field
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['user_type']),
        ]

    def __str__(self):
        return self.email

    @property
    def is_developer(self):
        """Check if user is a developer."""
        return self.user_type == 'developer'

    @property
    def is_company(self):
        """Check if user is a company."""
        return self.user_type == 'company'


class Developer(models.Model):
    """
    Developer profile linked to a User.
    Stores GitHub OAuth data and analyzed profile information.
    """

    EXPERIENCE_CHOICES = [
        ('junior', 'Junior (0-2 years)'),
        ('mid', 'Mid (2-5 years)'),
        ('senior', 'Senior (5+ years)'),
        ('lead', 'Lead (10+ years)'),
    ]

    SPECIALIZATION_CHOICES = [
        ('frontend', 'Frontend'),
        ('backend', 'Backend'),
        ('fullstack', 'Full-stack'),
        ('mobile', 'Mobile'),
        ('ml', 'Machine Learning'),
        ('devops', 'DevOps'),
    ]

    REMOTE_PREFERENCE_CHOICES = [
        ('required', 'Remote Required'),
        ('preferred', 'Remote Preferred'),
        ('no_preference', 'No Preference'),
        ('onsite', 'On-site Preferred'),
    ]

    VISIBILITY_CHOICES = [
        ('public', 'Public'),
        ('matched_only', 'Matched Companies Only'),
        ('private', 'Private'),
    ]

    # Link to User
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='developer_profile'
    )

    # GitHub OAuth data
    github_id = models.BigIntegerField(unique=True, null=True, blank=True)
    github_username = models.CharField(max_length=100, unique=True, null=True, blank=True)
    github_access_token = models.CharField(max_length=500, null=True, blank=True)  # Encrypted
    github_avatar_url = models.URLField(max_length=500, null=True, blank=True)
    github_profile_url = models.URLField(max_length=500, null=True, blank=True)
    github_connected_at = models.DateTimeField(null=True, blank=True)

    # Bio and personal info
    full_name = models.CharField(max_length=200, blank=True)
    bio = models.TextField(blank=True)
    location = models.CharField(max_length=200, blank=True)
    website = models.URLField(max_length=500, null=True, blank=True)

    # Profile Analysis Results
    overall_score = models.IntegerField(default=0)  # 0-100
    experience_level = models.CharField(
        max_length=20,
        choices=EXPERIENCE_CHOICES,
        default='junior'
    )
    specialization = models.CharField(
        max_length=20,
        choices=SPECIALIZATION_CHOICES,
        default='fullstack'
    )
    profile_analyzed = models.BooleanField(default=False)
    analysis_date = models.DateTimeField(null=True, blank=True)
    analysis_in_progress = models.BooleanField(default=False)
    
    # Analysis progress tracking
    analysis_total_repos = models.IntegerField(default=0)
    analysis_completed_repos = models.IntegerField(default=0)
    analysis_status = models.CharField(max_length=100, blank=True)  # Current status message

    # Aggregated Statistics
    total_repositories = models.IntegerField(default=0)
    total_stars = models.IntegerField(default=0)
    total_forks = models.IntegerField(default=0)
    total_commits = models.IntegerField(default=0)
    contribution_years = models.IntegerField(default=0)
    primary_languages = models.JSONField(default=list)  # Top 5 languages with percentages

    # Job Preferences
    looking_for_job = models.BooleanField(default=True)
    preferred_locations = models.JSONField(default=list)
    remote_preference = models.CharField(
        max_length=20,
        choices=REMOTE_PREFERENCE_CHOICES,
        default='no_preference'
    )
    expected_salary_min = models.IntegerField(null=True, blank=True)
    expected_salary_max = models.IntegerField(null=True, blank=True)
    salary_currency = models.CharField(max_length=3, default='USD')
    job_types_interested = models.JSONField(default=list)  # ['full_time', 'contract']

    # Privacy Settings
    profile_visibility = models.CharField(
        max_length=20,
        choices=VISIBILITY_CHOICES,
        default='matched_only'
    )
    show_repos = models.CharField(max_length=20, default='all')  # all, featured
    allow_contact = models.BooleanField(default=True)

    # AI-generated biography
    ai_bio = models.TextField(blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'developers'
        verbose_name = 'Developer'
        verbose_name_plural = 'Developers'
        indexes = [
            models.Index(fields=['github_id']),
            models.Index(fields=['github_username']),
            models.Index(fields=['-overall_score']),
            models.Index(fields=['looking_for_job']),
            models.Index(fields=['experience_level']),
            models.Index(fields=['specialization']),
        ]

    def __str__(self):
        return self.github_username or self.user.email

    @property
    def is_github_connected(self):
        """Check if GitHub account is connected."""
        return self.github_id is not None


class Company(models.Model):
    """
    Company profile linked to a User.
    Companies can post jobs and search for developers.
    """

    SIZE_CHOICES = [
        ('startup', 'Startup (1-10)'),
        ('small', 'Small (11-50)'),
        ('medium', 'Medium (51-200)'),
        ('large', 'Large (201-1000)'),
        ('enterprise', 'Enterprise (1000+)'),
    ]

    # Link to User
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='company_profile'
    )

    # Company Information
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    logo = models.ImageField(upload_to='company_logos/', null=True, blank=True)
    website = models.URLField(max_length=500, null=True, blank=True)

    # Company Details
    size = models.CharField(
        max_length=20,
        choices=SIZE_CHOICES,
        null=True,
        blank=True
    )
    founded_year = models.IntegerField(null=True, blank=True)
    industry = models.CharField(max_length=100, null=True, blank=True)
    headquarters = models.CharField(max_length=200, null=True, blank=True)
    additional_locations = models.JSONField(default=list)

    # Social Links
    linkedin_url = models.URLField(max_length=500, null=True, blank=True)
    twitter_url = models.URLField(max_length=500, null=True, blank=True)
    github_url = models.URLField(max_length=500, null=True, blank=True)

    # Contact Settings
    contact_email = models.EmailField(null=True, blank=True)
    allow_direct_messages = models.BooleanField(default=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'companies'
        verbose_name = 'Company'
        verbose_name_plural = 'Companies'
        indexes = [
            models.Index(fields=['name']),
        ]

    def __str__(self):
        return self.name


class NotificationPreference(models.Model):
    """User notification preferences."""

    FREQUENCY_CHOICES = [
        ('immediate', 'Immediately'),
        ('daily', 'Daily Digest'),
        ('weekly', 'Weekly Digest'),
        ('never', 'Never'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='notification_preferences'
    )

    # Email notifications
    email_new_match = models.BooleanField(default=True)
    email_profile_viewed = models.BooleanField(default=True)
    email_company_contact = models.BooleanField(default=True)
    email_match_summary = models.BooleanField(default=True)
    email_frequency = models.CharField(
        max_length=20,
        choices=FREQUENCY_CHOICES,
        default='immediate'
    )

    # Push notifications (future)
    push_enabled = models.BooleanField(default=False)

    class Meta:
        db_table = 'notification_preferences'

    def __str__(self):
        return f"Preferences for {self.user.email}"


# Import additional models so Django discovers them
from .developer_metrics import DeveloperMetrics, CommitActivity, LanguageEvolution
