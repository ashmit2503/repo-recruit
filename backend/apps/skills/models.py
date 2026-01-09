"""
Skill models for RepoRecruit.
"""

from django.db import models

from apps.users.models import Developer


class Skill(models.Model):
    """
    A skill extracted from a developer's repositories.
    """

    SKILL_TYPE_CHOICES = [
        ('language', 'Programming Language'),
        ('framework', 'Framework/Library'),
        ('database', 'Database'),
        ('cloud', 'Cloud Platform'),
        ('tool', 'Tool/Technology'),
        ('other', 'Other'),
    ]

    developer = models.ForeignKey(
        Developer,
        on_delete=models.CASCADE,
        related_name='skills'
    )

    name = models.CharField(max_length=100)
    normalized_name = models.CharField(max_length=100)  # Lowercase, standardized
    skill_type = models.CharField(
        max_length=20,
        choices=SKILL_TYPE_CHOICES,
        default='other'
    )

    # Proficiency (0-100)
    proficiency = models.IntegerField(default=0)

    # Usage statistics
    project_count = models.IntegerField(default=0)  # Number of projects using this skill
    total_bytes = models.BigIntegerField(default=0)  # For languages: total bytes written

    # Timeline
    first_used = models.DateTimeField(null=True, blank=True)
    last_used = models.DateTimeField(null=True, blank=True)

    # Verification
    is_verified = models.BooleanField(default=True)  # Extracted from code = verified

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'skills'
        verbose_name = 'Skill'
        verbose_name_plural = 'Skills'
        unique_together = ['developer', 'normalized_name']
        ordering = ['-proficiency']
        indexes = [
            models.Index(fields=['developer', '-proficiency']),
            models.Index(fields=['normalized_name']),
            models.Index(fields=['skill_type']),
        ]

    def __str__(self):
        return f"{self.name} ({self.proficiency}%)"

    def save(self, *args, **kwargs):
        # Ensure normalized_name is set
        if not self.normalized_name:
            self.normalized_name = self.name.lower().strip()
        super().save(*args, **kwargs)


class SkillDefinition(models.Model):
    """
    Master list of known skills with categorization.
    Used for autocomplete and standardization.
    """

    SKILL_TYPE_CHOICES = Skill.SKILL_TYPE_CHOICES

    name = models.CharField(max_length=100, unique=True)
    normalized_name = models.CharField(max_length=100, unique=True)
    skill_type = models.CharField(
        max_length=20,
        choices=SKILL_TYPE_CHOICES,
        default='other'
    )
    
    # Alternative names/aliases
    aliases = models.JSONField(default=list)  # ["JS", "ECMAScript"]
    
    # Popularity (for sorting in autocomplete)
    usage_count = models.IntegerField(default=0)

    class Meta:
        db_table = 'skill_definitions'
        verbose_name = 'Skill Definition'
        verbose_name_plural = 'Skill Definitions'
        ordering = ['-usage_count', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.normalized_name:
            self.normalized_name = self.name.lower().strip()
        super().save(*args, **kwargs)
