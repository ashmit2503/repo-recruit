"""
Admin configuration for Repositories app.
"""

from django.contrib import admin

from .models import Repository


@admin.register(Repository)
class RepositoryAdmin(admin.ModelAdmin):
    """Admin for Repository model."""
    
    list_display = [
        'full_name', 'developer', 'quality_score', 'stars', 
        'primary_language', 'has_tests', 'has_ci', 'is_featured'
    ]
    list_filter = [
        'primary_language', 'has_tests', 'has_ci', 'has_readme',
        'is_featured', 'is_hidden', 'is_fork'
    ]
    search_fields = ['name', 'full_name', 'description', 'developer__github_username']
    ordering = ['-quality_score', '-stars']
    readonly_fields = [
        'github_id', 'analyzed_at', 'quality_score',
        'documentation_score', 'testing_score', 'activity_score',
        'social_score', 'structure_score'
    ]
