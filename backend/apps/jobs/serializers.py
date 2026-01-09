"""Serializers for Jobs app."""

from rest_framework import serializers
from django.utils import timezone

from apps.users.serializers import CompanyPublicSerializer
from .models import Job, JobApplication


class JobSerializer(serializers.ModelSerializer):
    """Full serializer for Job model."""
    
    company = CompanyPublicSerializer(read_only=True)
    salary_range_display = serializers.ReadOnlyField()
    
    class Meta:
        model = Job
        fields = [
            'id', 'company', 'title', 'slug', 'description',
            'job_type', 'experience_level', 'years_experience',
            'location', 'remote_option', 'remote_regions',
            'salary_min', 'salary_max', 'salary_currency', 'salary_range_display',
            'equity_offered', 'benefits',
            'required_skills', 'nice_to_have_skills',
            'responsibilities', 'requirements',
            'application_url', 'application_email', 'use_internal_apply',
            'is_active', 'posted_at', 'expires_at',
            'views_count', 'applications_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'company', 'slug', 'salary_range_display',
            'is_active', 'posted_at', 'views_count', 'applications_count',
            'created_at', 'updated_at'
        ]


class JobCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating jobs."""
    # Accept legacy choice keys from older migrations/seeds and map to current choices
    REMOTE_LEGACY_MAP = {
        'not_remote': 'onsite',
        'fully_remote': 'remote',
        'remote_region': 'remote',
    }

    # Override default ChoiceField so we can normalize legacy values before validation
    remote_option = serializers.CharField(required=False, allow_blank=True)
    
    class Meta:
        model = Job
        fields = [
            'title', 'description', 'job_type', 'experience_level',
            'years_experience', 'location', 'remote_option', 'remote_regions',
            'salary_min', 'salary_max', 'salary_currency',
            'equity_offered', 'benefits',
            'required_skills', 'nice_to_have_skills',
            'responsibilities', 'requirements',
            'application_url', 'application_email', 'use_internal_apply',
            'expires_at'
        ]

    def validate_required_skills(self, value):
        if len(value) > 15:
            raise serializers.ValidationError("Maximum 15 required skills allowed")
        return [s.strip() for s in value if s.strip()]

    def validate_remote_option(self, value):
        # Map legacy values to current model choices
        if not value:
            return value
        if value in self.REMOTE_LEGACY_MAP:
            return self.REMOTE_LEGACY_MAP[value]
        valid_keys = {k for k, _ in Job.REMOTE_CHOICES}
        if value in valid_keys:
            return value
        raise serializers.ValidationError("Invalid remote option")

    def validate_nice_to_have_skills(self, value):
        if len(value) > 10:
            raise serializers.ValidationError("Maximum 10 nice-to-have skills allowed")
        return [s.strip() for s in value if s.strip()]


class JobListSerializer(serializers.ModelSerializer):
    """Compact serializer for job lists."""
    
    company_name = serializers.CharField(source='company.name', read_only=True)
    company_logo = serializers.ImageField(source='company.logo', read_only=True)
    salary_range_display = serializers.ReadOnlyField()
    
    class Meta:
        model = Job
        fields = [
            'id', 'title', 'slug', 'company_name', 'company_logo',
            'job_type', 'experience_level',
            'location', 'remote_option',
            'salary_range_display',
            'required_skills', 'posted_at', 'is_active'
        ]


class JobApplicationSerializer(serializers.ModelSerializer):
    """Serializer for job applications."""
    
    class Meta:
        model = JobApplication
        fields = [
            'id', 'job', 'status', 'cover_letter', 'resume_url',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'job', 'status', 'created_at', 'updated_at']


class JobApplicationCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating job applications."""
    
    class Meta:
        model = JobApplication
        fields = ['cover_letter', 'resume_url']
