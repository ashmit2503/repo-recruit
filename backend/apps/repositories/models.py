"""
Repository models for RepoRecruit.
Stores analyzed GitHub repository data.
"""

from django.db import models

from apps.users.models import Developer


class Repository(models.Model):
    """
    GitHub repository linked to a developer.
    Stores metadata and analysis results.
    """

    developer = models.ForeignKey(
        Developer,
        on_delete=models.CASCADE,
        related_name='repositories'
    )

    # GitHub identifiers
    github_id = models.BigIntegerField(unique=True)
    name = models.CharField(max_length=200)
    full_name = models.CharField(max_length=400)  # owner/repo

    # Basic info
    description = models.TextField(blank=True)
    html_url = models.URLField(max_length=500)
    homepage = models.URLField(max_length=500, null=True, blank=True)
    
    # Status
    is_fork = models.BooleanField(default=False)
    is_private = models.BooleanField(default=False)
    is_archived = models.BooleanField(default=False)
    
    # Dates
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()
    pushed_at = models.DateTimeField(null=True, blank=True)

    # Statistics
    size_kb = models.IntegerField(default=0)
    stars = models.IntegerField(default=0)
    forks = models.IntegerField(default=0)
    watchers = models.IntegerField(default=0)
    open_issues = models.IntegerField(default=0)

    # Languages (JSON: {"Python": 15000, "JavaScript": 8000})
    languages = models.JSONField(default=dict)
    primary_language = models.CharField(max_length=50, null=True, blank=True)

    # Topics/tags
    topics = models.JSONField(default=list)

    # License
    license_name = models.CharField(max_length=100, null=True, blank=True)

    # Default branch
    default_branch = models.CharField(max_length=100, default='main')

    # Analysis Results
    quality_score = models.IntegerField(default=0)  # 0-100
    predicted_quality_score = models.IntegerField(null=True, blank=True)  # ML predicted

    # Score breakdown
    documentation_score = models.IntegerField(default=0)  # 0-30
    testing_score = models.IntegerField(default=0)  # 0-25
    activity_score = models.IntegerField(default=0)  # 0-20
    social_score = models.IntegerField(default=0)  # 0-15
    structure_score = models.IntegerField(default=0)  # 0-10

    # Content Detection
    has_readme = models.BooleanField(default=False)
    readme_length = models.IntegerField(default=0)
    has_docs = models.BooleanField(default=False)
    has_wiki = models.BooleanField(default=False)
    has_tests = models.BooleanField(default=False)
    has_ci = models.BooleanField(default=False)
    has_license = models.BooleanField(default=False)
    
    # CI/CD detected
    ci_tools = models.JSONField(default=list)  # ["github_actions", "travis"]

    # AI-generated summary
    ai_summary = models.TextField(blank=True)

    # User settings
    is_featured = models.BooleanField(default=False)
    is_hidden = models.BooleanField(default=False)

    # ===== ENHANCED CONTRIBUTION SIGNALS =====
    
    # Commit analysis
    total_commits = models.IntegerField(default=0)
    developer_commits = models.IntegerField(default=0)  # Commits by this developer
    commit_frequency_score = models.IntegerField(default=0)  # 0-100
    avg_commit_message_length = models.IntegerField(default=0)
    
    # PR & Issue analysis
    total_prs = models.IntegerField(default=0)
    merged_prs = models.IntegerField(default=0)
    total_issues = models.IntegerField(default=0)
    closed_issues = models.IntegerField(default=0)
    
    # Code complexity metrics
    estimated_loc = models.IntegerField(default=0)  # Lines of code
    file_count = models.IntegerField(default=0)
    avg_file_size = models.IntegerField(default=0)  # in bytes
    directory_depth = models.IntegerField(default=0)  # Max folder nesting
    
    # Ownership classification
    ownership_level = models.CharField(max_length=20, default='unknown')
    # Values: owner, maintainer, contributor, minor_contributor
    ownership_percentage = models.FloatField(default=0.0)  # % of commits by developer
    
    # Project maturity signals
    first_commit_date = models.DateField(null=True, blank=True)
    last_commit_date = models.DateField(null=True, blank=True)
    active_months = models.IntegerField(default=0)  # Months with commits
    is_actively_maintained = models.BooleanField(default=False)
    
    # Community health
    contributor_count = models.IntegerField(default=0)
    has_contributing_guide = models.BooleanField(default=False)
    has_code_of_conduct = models.BooleanField(default=False)
    has_issue_templates = models.BooleanField(default=False)
    
    # Detected patterns
    detected_frameworks = models.JSONField(default=list)  # ["Django", "React"]
    detected_tools = models.JSONField(default=list)  # ["Docker", "Kubernetes"]
    project_type = models.CharField(max_length=50, default='unknown')
    # Values: library, application, cli, api, demo, template, learning

    # ===== REPOSITORY FILTERING =====
    is_filtered_out = models.BooleanField(default=False)  # Excluded from analysis
    filter_reason = models.CharField(max_length=100, blank=True)
    # Reasons: trivial_size, readme_only, archived_old, learning_project, forked_no_contribution, auto_generated

    # ===== ENHANCED CONTENT QUALITY =====
    # README content quality indicators
    readme_content_score = models.IntegerField(default=0)  # Bonus points for content quality
    has_installation_docs = models.BooleanField(default=False)
    has_usage_examples = models.BooleanField(default=False)
    has_api_docs = models.BooleanField(default=False)
    has_screenshots = models.BooleanField(default=False)
    has_badges = models.BooleanField(default=False)

    # Testing metrics
    test_file_count = models.IntegerField(default=0)  # Count for tiered scoring
    has_test_config = models.BooleanField(default=False)  # jest.config, pytest.ini, etc.
    has_coverage_config = models.BooleanField(default=False)  # .coveragerc, codecov.yml

    # Code quality tools
    has_linter_config = models.BooleanField(default=False)  # .eslintrc, .flake8, etc.
    has_formatter_config = models.BooleanField(default=False)  # .prettierrc, .black, etc.
    has_type_checking = models.BooleanField(default=False)  # mypy.ini, tsconfig.json

    # Structure metrics
    has_proper_structure = models.BooleanField(default=False)  # src/, lib/, etc.
    branch_count = models.IntegerField(default=1)
    commit_message_quality_score = models.IntegerField(default=0)  # 0-100

    # Analysis metadata
    analyzed_at = models.DateTimeField(null=True, blank=True)
    analysis_version = models.CharField(max_length=20, default='2.0')

    # Timestamps
    synced_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'repositories'
        verbose_name = 'Repository'
        verbose_name_plural = 'Repositories'
        ordering = ['-quality_score', '-stars']
        indexes = [
            models.Index(fields=['developer', '-quality_score']),
            models.Index(fields=['github_id']),
            models.Index(fields=['-stars']),
            models.Index(fields=['primary_language']),
        ]

    def __str__(self):
        return self.full_name

    @property
    def language_percentages(self):
        """Calculate language percentages from byte counts."""
        if not self.languages:
            return []
        
        total = sum(self.languages.values())
        if total == 0:
            return []
        
        return [
            {
                'name': lang,
                'bytes': bytes_count,
                'percentage': round(bytes_count / total * 100, 1)
            }
            for lang, bytes_count in sorted(
                self.languages.items(),
                key=lambda x: x[1],
                reverse=True
            )
        ]

    def calculate_quality_score(self):
        """Calculate total quality score from components."""
        self.quality_score = min(100, (
            self.documentation_score +
            self.testing_score +
            self.activity_score +
            self.social_score +
            self.structure_score
        ))
        return self.quality_score
