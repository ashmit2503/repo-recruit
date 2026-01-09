"""Views for Jobs app."""

from django.utils import timezone
from django_filters import rest_framework as filters
from rest_framework import permissions, viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Job, JobApplication
from .serializers import (
    JobSerializer, JobCreateSerializer, JobListSerializer,
    JobApplicationSerializer, JobApplicationCreateSerializer
)


class IsCompanyOrReadOnly(permissions.BasePermission):
    """Allow companies to create/edit, others to read."""
    
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_authenticated and request.user.is_company

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.company.user == request.user


class JobFilter(filters.FilterSet):
    """Filters for job list."""
    
    remote = filters.ChoiceFilter(
        field_name='remote_option',
        choices=Job.REMOTE_CHOICES
    )
    experience = filters.ChoiceFilter(
        field_name='experience_level',
        choices=Job.EXPERIENCE_CHOICES
    )
    job_type = filters.ChoiceFilter(choices=Job.JOB_TYPE_CHOICES)
    min_salary = filters.NumberFilter(field_name='salary_min', lookup_expr='gte')
    skill = filters.CharFilter(method='filter_by_skill')
    
    class Meta:
        model = Job
        fields = ['remote', 'experience', 'job_type', 'min_salary', 'skill']
    
    def filter_by_skill(self, queryset, name, value):
        """Filter jobs that require a specific skill."""
        return queryset.filter(required_skills__icontains=value)


class JobViewSet(viewsets.ModelViewSet):
    """
    ViewSet for job postings.
    """
    permission_classes = [IsCompanyOrReadOnly]
    filterset_class = JobFilter
    search_fields = ['title', 'description', 'location']
    ordering_fields = ['posted_at', 'salary_min']
    ordering = ['-posted_at']
    lookup_field = 'slug'

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return JobCreateSerializer
        elif self.action == 'list':
            return JobListSerializer
        return JobSerializer

    def get_queryset(self):
        """Return active jobs, or all jobs for the company owner."""
        user = self.request.user
        
        if user.is_authenticated and user.is_company and hasattr(user, 'company_profile'):
            # Company sees their own jobs
            if self.action in ['list', 'retrieve']:
                return Job.objects.filter(is_active=True) | Job.objects.filter(company=user.company_profile)
            return Job.objects.filter(company=user.company_profile)
        
        # Public sees only active jobs
        return Job.objects.filter(is_active=True)

    def perform_create(self, serializer):
        """Set company when creating job."""
        if not hasattr(self.request.user, 'company_profile'):
            from rest_framework.exceptions import ValidationError
            raise ValidationError("Company profile is missing.")
        serializer.save(company=self.request.user.company_profile)

    def create(self, request, *args, **kwargs):
        """Override create to return the full JobSerializer data (includes id/slug).

        The view uses `JobCreateSerializer` for input validation which does not
        include read-only fields like `id` and `slug`. The frontend expects the
        created job object (with `id`/`slug`) so return the serialized Job
        using `JobSerializer` after saving.
        
        Jobs are automatically published (is_active=True) when created with
        required skills, triggering the matching algorithm.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        job = serializer.instance
        
        # Auto-publish if job has required skills
        if job.required_skills:
            job.is_active = True
            job.posted_at = timezone.now()
            job.save()
            
            # Trigger matching for the newly published job
            from apps.matching.tasks import calculate_matches_for_job
            calculate_matches_for_job.delay(job.id)
        
        # Use full serializer for response
        full = JobSerializer(job)
        headers = self.get_success_headers(serializer.data)
        return Response(full.data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=False, methods=['get'])
    def my_jobs(self, request):
        """Get jobs posted by current company."""
        if not request.user.is_company:
            return Response({'error': 'User is not a company'}, status=403)
        
        if not hasattr(request.user, 'company_profile'):
             return Response({'error': 'Company profile not found'}, status=404)
        
        jobs = Job.objects.filter(company=request.user.company_profile)
        serializer = JobListSerializer(jobs, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def publish(self, request, slug=None):
        """Publish a job (make it active)."""
        job = self.get_object()
        
        if job.company.user != request.user:
            return Response({'error': 'Not authorized'}, status=403)
        
        if not job.required_skills:
            return Response(
                {'error': 'Job must have required skills'},
                status=400
            )
        
        job.is_active = True
        job.posted_at = timezone.now()
        job.save()
        
        # Trigger matching
        from apps.matching.tasks import calculate_matches_for_job
        calculate_matches_for_job.delay(job.id)
        
        return Response({'message': 'Job published', 'posted_at': job.posted_at})

    @action(detail=True, methods=['post'])
    def unpublish(self, request, slug=None):
        """Unpublish a job (make it inactive)."""
        job = self.get_object()
        
        if job.company.user != request.user:
            return Response({'error': 'Not authorized'}, status=403)
        
        job.is_active = False
        job.save()
        
        return Response({'message': 'Job unpublished'})

    @action(detail=True, methods=['post'])
    def mark_filled(self, request, slug=None):
        """Mark job as filled."""
        job = self.get_object()
        
        if job.company.user != request.user:
            return Response({'error': 'Not authorized'}, status=403)
        
        job.is_filled = True
        job.is_active = False
        job.filled_at = timezone.now()
        job.save()
        
        return Response({'message': 'Job marked as filled'})

    def retrieve(self, request, *args, **kwargs):
        """Increment view count on retrieve."""
        instance = self.get_object()
        instance.views_count += 1
        instance.save(update_fields=['views_count'])
        return super().retrieve(request, *args, **kwargs)

    @action(detail=True, methods=['post'])
    def apply(self, request, slug=None):
        """Apply to a job (internal applications)."""
        job = self.get_object()
        
        if not request.user.is_developer:
            return Response({'error': 'Only developers can apply'}, status=403)
        
        if not job.use_internal_apply:
            return Response(
                {'error': 'This job uses external applications'},
                status=400
            )
        
        # Check if already applied
        if JobApplication.objects.filter(
            job=job, 
            developer=request.user.developer_profile
        ).exists():
            return Response({'error': 'Already applied'}, status=400)
        
        serializer = JobApplicationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        application = JobApplication.objects.create(
            job=job,
            developer=request.user.developer_profile,
            **serializer.validated_data
        )
        
        job.applications_count += 1
        job.save(update_fields=['applications_count'])
        
        return Response(
            JobApplicationSerializer(application).data,
            status=201
        )
