"""Serializers for Skills app."""

from rest_framework import serializers

from .models import Skill, SkillDefinition


class SkillSerializer(serializers.ModelSerializer):
    """Full serializer for Skill model."""
    
    class Meta:
        model = Skill
        fields = [
            'id', 'name', 'normalized_name', 'skill_type',
            'proficiency', 'project_count', 'total_bytes',
            'first_used', 'last_used', 'is_verified',
            'created_at', 'updated_at'
        ]
        read_only_fields = fields


class SkillListSerializer(serializers.ModelSerializer):
    """Compact serializer for skill lists."""
    category = serializers.CharField(source='skill_type', read_only=True)
    
    class Meta:
        model = Skill
        fields = ['id', 'name', 'skill_type', 'category', 'proficiency', 'project_count', 'is_verified']


class SkillDefinitionSerializer(serializers.ModelSerializer):
    """Serializer for skill definitions (autocomplete)."""
    
    class Meta:
        model = SkillDefinition
        fields = ['id', 'name', 'skill_type', 'aliases']
