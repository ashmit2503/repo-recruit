"""
Job models for RepoRecruit.
"""

from django.db import models
from django.utils.text import slugify

from apps.users.models import Company


class Job(models.Model):
    """Job posting by a company."""

    JOB_TYPE_CHOICES = [
        ('full_time', 'Full-time'),
        ('part_time', 'Part-time'),
        ('contract', 'Contract'),
        ('internship', 'Internship'),
    ]

    EXPERIENCE_CHOICES = [
        ('junior', 'Junior (0-2 years)'),
        ('mid', 'Mid (2-5 years)'),
        ('senior', 'Senior (5+ years)'),
        ('lead', 'Lead (10+ years)'),
    ]

    REMOTE_CHOICES = [
        ('onsite', 'On-site'),
        ('hybrid', 'Hybrid'),
        ('remote', 'Remote'),
    ]

    # Company relationship
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='jobs'
    )

    # Basic Information
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=250, unique=True)
    description = models.TextField()  # Markdown supported

    # Job Type
    job_type = models.CharField(
        max_length=20,
        choices=JOB_TYPE_CHOICES,
        default='full_time'
    )

    # Experience Level
    experience_level = models.CharField(
        max_length=20,
        choices=EXPERIENCE_CHOICES,
        default='mid'
    )
    years_experience = models.IntegerField(default=0)

    # Location
    location = models.CharField(max_length=200, blank=True)
    remote_option = models.CharField(
        max_length=20,
        choices=REMOTE_CHOICES,
        default='onsite'
    )
    remote_regions = models.JSONField(default=list)  # ['US', 'Europe']

    # Compensation
    salary_min = models.IntegerField(null=True, blank=True)
    salary_max = models.IntegerField(null=True, blank=True)
    salary_currency = models.CharField(max_length=3, default='USD')
    equity_offered = models.BooleanField(default=False)
    benefits = models.JSONField(default=list)  # ['Health', '401k']

    # Skills (Critical for matching)
    required_skills = models.JSONField(default=list)  # Must-have skills
    nice_to_have_skills = models.JSONField(default=list)  # Bonus skills

    # Additional Information
    responsibilities = models.TextField(blank=True)
    requirements = models.TextField(blank=True)

    # Application Method
    application_url = models.URLField(max_length=500, null=True, blank=True)
    application_email = models.EmailField(null=True, blank=True)
    use_internal_apply = models.BooleanField(default=False)

    # Status
    is_active = models.BooleanField(default=False)
    is_filled = models.BooleanField(default=False)
    posted_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    filled_at = models.DateTimeField(null=True, blank=True)

    # Analytics
    views_count = models.IntegerField(default=0)
    applications_count = models.IntegerField(default=0)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'jobs'
        verbose_name = 'Job'
        verbose_name_plural = 'Jobs'
        ordering = ['-posted_at']
        indexes = [
            models.Index(fields=['is_active']),
            models.Index(fields=['company', 'is_active']),
            models.Index(fields=['-posted_at']),
            models.Index(fields=['experience_level']),
        ]

    def __str__(self):
        return f"{self.title} at {self.company.name}"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(f"{self.title}-{self.company.name}")
            slug = base_slug
            counter = 1
            while Job.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def salary_range_display(self):
        """Get formatted salary range."""
        if self.salary_min and self.salary_max:
            return f"{self.salary_currency} {self.salary_min:,} - {self.salary_max:,}"
        elif self.salary_min:
            return f"{self.salary_currency} {self.salary_min:,}+"
        elif self.salary_max:
            return f"Up to {self.salary_currency} {self.salary_max:,}"
        return None


class JobApplication(models.Model):
    """Internal job application (when use_internal_apply is True)."""
    
    STATUS_CHOICES = [
        ('submitted', 'Submitted'),
        ('reviewing', 'Under Review'),
        ('interviewing', 'Interviewing'),
        ('offer', 'Offer Extended'),
        ('rejected', 'Rejected'),
        ('withdrawn', 'Withdrawn'),
    ]

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    developer = models.ForeignKey(
        'users.Developer',
        on_delete=models.CASCADE,
        related_name='applications'
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='submitted'
    )
    
    cover_letter = models.TextField(blank=True)
    resume_url = models.URLField(max_length=500, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'job_applications'
        unique_together = ['job', 'developer']

    def __str__(self):
        return f"{self.developer} applied to {self.job.title}"
