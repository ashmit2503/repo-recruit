"""Admin for Jobs app."""

from django.contrib import admin
from .models import Job, JobApplication


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = [
        'title', 'company', 'experience_level', 'remote_option',
        'is_active', 'is_filled', 'views_count', 'posted_at'
    ]
    list_filter = ['is_active', 'is_filled', 'experience_level', 'job_type', 'remote_option']
    search_fields = ['title', 'company__name', 'description']
    prepopulated_fields = {'slug': ('title',)}
    ordering = ['-posted_at']


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ['developer', 'job', 'status', 'created_at']
    list_filter = ['status']
    search_fields = ['developer__github_username', 'job__title']
