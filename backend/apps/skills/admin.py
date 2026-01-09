"""Admin for Skills app."""

from django.contrib import admin
from .models import Skill, SkillDefinition


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ['name', 'developer', 'skill_type', 'proficiency', 'project_count']
    list_filter = ['skill_type', 'is_verified']
    search_fields = ['name', 'developer__github_username']
    ordering = ['-proficiency']


@admin.register(SkillDefinition)
class SkillDefinitionAdmin(admin.ModelAdmin):
    list_display = ['name', 'skill_type', 'usage_count']
    list_filter = ['skill_type']
    search_fields = ['name', 'aliases']
    ordering = ['-usage_count']
