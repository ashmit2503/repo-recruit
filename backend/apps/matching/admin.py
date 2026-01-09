"""Admin for Matching app."""

from django.contrib import admin
from .models import Match, ContactMessage


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = ['developer', 'job', 'match_score', 'status', 'created_at']
    list_filter = ['status', 'match_score']
    search_fields = ['developer__github_username', 'job__title']
    ordering = ['-match_score']
    readonly_fields = ['match_score', 'skill_overlap_score', 'experience_score', 
                      'project_relevance_score', 'matching_skills', 'missing_skills']


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ['match', 'subject', 'is_read', 'created_at']
    list_filter = ['is_read']
