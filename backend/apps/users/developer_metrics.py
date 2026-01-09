"""
Developer Intelligence Metrics model.
Aggregated intelligence scores and analytics for a developer.
"""

from django.db import models
from django.utils import timezone


class DeveloperMetrics(models.Model):
    """
    Comprehensive intelligence metrics for a developer.
    Updated after each profile analysis.
    """

    developer = models.OneToOneField(
        'users.Developer',
        on_delete=models.CASCADE,
        related_name='intelligence_metrics'
    )

    # ===== CORE INTELLIGENCE SCORES (0-100) =====
    
    # Engineering Maturity: Code complexity, architecture, testing, CI/CD
    engineering_maturity_score = models.IntegerField(default=0)
    engineering_maturity_breakdown = models.JSONField(default=dict)
    # Breakdown: {code_complexity: 25, architecture: 25, testing: 25, ci_cd: 25}
    
    # Code Quality: Maintainability, consistency, documentation
    code_quality_score = models.IntegerField(default=0)
    code_quality_breakdown = models.JSONField(default=dict)
    # Breakdown: {maintainability: 35, consistency: 35, documentation: 30}
    
    # Collaboration: PR reviews, issue activity, team contributions
    collaboration_score = models.IntegerField(default=0)
    collaboration_breakdown = models.JSONField(default=dict)
    # Breakdown: {pr_reviews: 30, issue_activity: 30, team_work: 40}
    
    # Project Impact: Stars, forks, dependencies, longevity
    project_impact_score = models.IntegerField(default=0)
    project_impact_breakdown = models.JSONField(default=dict)
    # Breakdown: {popularity: 30, adoption: 30, longevity: 40}
    
    # Growth Trajectory: Learning velocity, skill expansion
    growth_trajectory_score = models.IntegerField(default=0)
    growth_trajectory_breakdown = models.JSONField(default=dict)
    # Breakdown: {new_tech_adoption: 40, skill_expansion: 30, improvement_rate: 30}

    # ===== CONTRIBUTION ANALYTICS =====
    
    # Commit patterns
    total_commits_analyzed = models.IntegerField(default=0)
    avg_commits_per_week = models.FloatField(default=0.0)
    commit_consistency_score = models.IntegerField(default=0)  # 0-100 (consistent vs burst)
    commit_message_quality = models.IntegerField(default=0)  # 0-100
    
    # Contribution heatmap (JSON: day_of_week + hour distribution)
    contribution_heatmap = models.JSONField(default=dict)
    # Format: {"monday": {"00": 5, "01": 2, ...}, ...}
    
    # Work pattern classification
    work_pattern = models.CharField(max_length=50, default='unknown')
    # Values: consistent_contributor, weekend_warrior, burst_coder, maintainer

    # ===== PR & ISSUE ANALYTICS =====
    
    total_prs_opened = models.IntegerField(default=0)
    total_prs_merged = models.IntegerField(default=0)
    pr_merge_rate = models.FloatField(default=0.0)  # percentage
    avg_pr_size_lines = models.IntegerField(default=0)
    
    total_issues_opened = models.IntegerField(default=0)
    total_issues_closed = models.IntegerField(default=0)
    issue_response_time_hours = models.FloatField(default=0.0)  # average
    
    total_code_reviews = models.IntegerField(default=0)
    review_depth_score = models.IntegerField(default=0)  # 0-100 (thorough vs quick)

    # ===== SKILL EVOLUTION =====
    
    # Language evolution over time
    language_timeline = models.JSONField(default=list)
    # Format: [{"year": 2020, "languages": {"Python": 60, "JS": 40}}, ...]
    
    # New technologies adopted (last 12 months)
    new_technologies = models.JSONField(default=list)
    # Format: ["Rust", "Kubernetes", "GraphQL"]
    
    # Specialization vs Generalization (-100 to 100: specialist to generalist)
    specialization_index = models.IntegerField(default=0)
    
    # Top frameworks/libraries detected
    frameworks_detected = models.JSONField(default=list)
    # Format: [{"name": "Django", "repos": 5}, {"name": "React", "repos": 3}]

    # ===== PROJECT OWNERSHIP =====
    
    # Ownership classification
    solo_projects = models.IntegerField(default=0)
    team_projects = models.IntegerField(default=0)
    contribution_projects = models.IntegerField(default=0)  # PRs to others' repos
    
    # Long-term maintenance (repos maintained > 1 year)
    long_maintained_repos = models.IntegerField(default=0)

    # ===== RISK FLAGS =====
    
    risk_flags = models.JSONField(default=list)
    # Format: [{"flag": "inconsistent_commit_history", "severity": "low", "detail": "..."}, ...]
    
    opportunity_flags = models.JSONField(default=list)
    # Format: [{"flag": "rapid_growth", "detail": "..."}, ...]

    # ===== INSIGHTS (from InsightsEngine) =====
    
    # Cached insights for quick retrieval
    cached_strengths = models.JSONField(default=list)
    # Format: [{"icon": "star", "title": "...", "detail": "..."}, ...]
    
    cached_improvements = models.JSONField(default=list)
    # Format: [{"icon": "alert", "title": "...", "detail": "...", "impact": "..."}, ...]
    
    cached_quick_wins = models.JSONField(default=list)
    # Format: [{"title": "...", "detail": "...", "impact": "...", "effort": "..."}, ...]
    
    cached_career_roadmap = models.JSONField(default=dict)
    # Format: {"current_level": "...", "next_level": "...", "milestones": [...], ...}
    
    cached_stats = models.JSONField(default=dict)
    # Format: {"total_repos": 10, "avg_quality": 75, ...}

    # ===== METADATA =====
    
    last_analysis_at = models.DateTimeField(null=True, blank=True)
    analysis_version = models.CharField(max_length=20, default='2.0')
    data_coverage_start = models.DateField(null=True, blank=True)
    data_coverage_end = models.DateField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'developer_metrics'
        verbose_name = 'Developer Metrics'
        verbose_name_plural = 'Developer Metrics'

    def __str__(self):
        return f"Metrics for {self.developer}"

    @property
    def overall_intelligence_score(self):
        """Calculate weighted overall score from all metrics."""
        weights = {
            'engineering': 0.25,
            'code_quality': 0.25,
            'collaboration': 0.20,
            'impact': 0.15,
            'growth': 0.15,
        }
        return int(
            self.engineering_maturity_score * weights['engineering'] +
            self.code_quality_score * weights['code_quality'] +
            self.collaboration_score * weights['collaboration'] +
            self.project_impact_score * weights['impact'] +
            self.growth_trajectory_score * weights['growth']
        )

    def get_radar_chart_data(self):
        """Return data formatted for radar chart visualization."""
        return [
            {"metric": "Engineering", "score": self.engineering_maturity_score},
            {"metric": "Code Quality", "score": self.code_quality_score},
            {"metric": "Collaboration", "score": self.collaboration_score},
            {"metric": "Impact", "score": self.project_impact_score},
            {"metric": "Growth", "score": self.growth_trajectory_score},
        ]


class CommitActivity(models.Model):
    """
    Individual commit activity for detailed timeline analysis.
    Stores aggregated daily commit data.
    """

    developer = models.ForeignKey(
        'users.Developer',
        on_delete=models.CASCADE,
        related_name='commit_activities'
    )

    date = models.DateField()
    commit_count = models.IntegerField(default=0)
    lines_added = models.IntegerField(default=0)
    lines_removed = models.IntegerField(default=0)
    repositories_touched = models.IntegerField(default=0)
    languages_used = models.JSONField(default=list)

    class Meta:
        db_table = 'commit_activity'
        unique_together = ['developer', 'date']
        ordering = ['-date']
        indexes = [
            models.Index(fields=['developer', '-date']),
        ]

    def __str__(self):
        return f"{self.developer} - {self.date}: {self.commit_count} commits"


class LanguageEvolution(models.Model):
    """
    Monthly language usage tracking for skill evolution analysis.
    """

    developer = models.ForeignKey(
        'users.Developer',
        on_delete=models.CASCADE,
        related_name='language_evolution'
    )

    year = models.IntegerField()
    month = models.IntegerField()
    language = models.CharField(max_length=50)
    bytes_written = models.BigIntegerField(default=0)
    repo_count = models.IntegerField(default=0)
    commit_count = models.IntegerField(default=0)

    class Meta:
        db_table = 'language_evolution'
        unique_together = ['developer', 'year', 'month', 'language']
        ordering = ['-year', '-month']

    def __str__(self):
        return f"{self.developer} - {self.year}/{self.month}: {self.language}"
