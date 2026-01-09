"""
Admin configuration for Users app.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Company, Developer, NotificationPreference, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin for custom User model."""
    
    list_display = ['email', 'user_type', 'is_email_verified', 'is_active', 'created_at']
    list_filter = ['user_type', 'is_email_verified', 'is_active', 'is_staff']
    search_fields = ['email', 'first_name', 'last_name']
    ordering = ['-created_at']
    
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('first_name', 'last_name', 'user_type')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'is_email_verified')}),
        ('Important dates', {'fields': ('last_login',)}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'user_type', 'password1', 'password2'),
        }),
    )


@admin.register(Developer)
class DeveloperAdmin(admin.ModelAdmin):
    """Admin for Developer model."""
    
    list_display = ['github_username', 'user', 'overall_score', 'experience_level', 
                    'specialization', 'profile_analyzed', 'looking_for_job']
    list_filter = ['experience_level', 'specialization', 'profile_analyzed', 'looking_for_job']
    search_fields = ['github_username', 'user__email', 'full_name']
    ordering = ['-overall_score']
    readonly_fields = ['github_id', 'github_access_token', 'analysis_date']


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    """Admin for Company model."""
    
    list_display = ['name', 'user', 'size', 'industry', 'headquarters', 'created_at']
    list_filter = ['size', 'industry']
    search_fields = ['name', 'user__email']
    ordering = ['-created_at']


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    """Admin for NotificationPreference model."""
    
    list_display = ['user', 'email_new_match', 'email_frequency']
    list_filter = ['email_frequency', 'email_new_match']
