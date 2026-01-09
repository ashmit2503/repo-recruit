"""
Serializers for Repository app.
"""

from rest_framework import serializers

from .models import Repository


class RepositorySerializer(serializers.ModelSerializer):
    """Full serializer for Repository model with enhanced contribution data."""
    
    # Override to return dictionary format: {"Python": 45.5, "JavaScript": 30.2}
    language_percentages = serializers.SerializerMethodField()
    
    class Meta:
        model = Repository
        fields = [
            # Basic info
            'id', 'github_id', 'name', 'full_name', 'description',
            'html_url', 'homepage',
            'is_fork', 'is_private', 'is_archived',
            'created_at', 'updated_at', 'pushed_at',
            
            # Statistics
            'size_kb', 'stars', 'forks', 'watchers', 'open_issues',
            'languages', 'language_percentages', 'primary_language',
            'topics', 'license_name',
            
            # Quality scores
            'quality_score', 'predicted_quality_score',
            'documentation_score', 'testing_score', 'activity_score',
            'social_score', 'structure_score',
            
            # Feature flags
            'has_readme', 'has_docs', 'has_wiki', 'has_tests',
            'has_ci', 'has_license', 'ci_tools',
            
            # Enhanced content quality
            'readme_content_score', 'has_installation_docs', 'has_usage_examples',
            'has_api_docs', 'has_screenshots', 'has_badges',
            
            # Testing metrics
            'test_file_count', 'has_test_config', 'has_coverage_config',
            
            # Code quality tools
            'has_linter_config', 'has_formatter_config', 'has_type_checking',
            
            # Structure
            'has_proper_structure', 'branch_count', 'commit_message_quality_score',
            
            # Commit analysis
            'total_commits', 'developer_commits', 'commit_frequency_score',
            'avg_commit_message_length',
            
            # PR & Issue analysis
            'total_prs', 'merged_prs', 'total_issues', 'closed_issues',
            
            # Code complexity
            'estimated_loc', 'file_count', 'avg_file_size', 'directory_depth',
            
            # Ownership
            'ownership_level', 'ownership_percentage',
            
            # Project maturity
            'first_commit_date', 'last_commit_date', 'active_months',
            'is_actively_maintained',
            
            # Community health
            'contributor_count', 'has_contributing_guide',
            'has_code_of_conduct', 'has_issue_templates',
            
            # Detected patterns
            'detected_frameworks', 'detected_tools', 'project_type',
            
            # Summary & metadata
            'ai_summary',
            'is_featured', 'is_hidden',
            'analyzed_at',
        ]
        read_only_fields = [
            'id', 'github_id', 'name', 'full_name', 'description',
            'html_url', 'homepage', 'is_fork', 'is_private', 'is_archived',
            'created_at', 'updated_at', 'pushed_at',
            'size_kb', 'stars', 'forks', 'watchers', 'open_issues',
            'languages', 'language_percentages', 'primary_language',
            'topics', 'license_name',
            'quality_score', 'predicted_quality_score',
            'documentation_score', 'testing_score', 'activity_score',
            'social_score', 'structure_score',
            'has_readme', 'has_docs', 'has_wiki', 'has_tests',
            'has_ci', 'has_license', 'ci_tools',
            'readme_content_score', 'has_installation_docs', 'has_usage_examples',
            'has_api_docs', 'has_screenshots', 'has_badges',
            'test_file_count', 'has_test_config', 'has_coverage_config',
            'has_linter_config', 'has_formatter_config', 'has_type_checking',
            'has_proper_structure', 'branch_count', 'commit_message_quality_score',
            'total_commits', 'developer_commits', 'commit_frequency_score',
            'avg_commit_message_length',
            'total_prs', 'merged_prs', 'total_issues', 'closed_issues',
            'estimated_loc', 'file_count', 'avg_file_size', 'directory_depth',
            'ownership_level', 'ownership_percentage',
            'first_commit_date', 'last_commit_date', 'active_months',
            'is_actively_maintained',
            'contributor_count', 'has_contributing_guide',
            'has_code_of_conduct', 'has_issue_templates',
            'detected_frameworks', 'detected_tools', 'project_type',
            'ai_summary', 'analyzed_at',
        ]
    
    def get_language_percentages(self, obj):
        """Return language percentages as a dictionary for frontend compatibility."""
        if not obj.languages:
            return {}
        
        total = sum(obj.languages.values())
        if total == 0:
            return {}
        
        return {
            lang: round(bytes_count / total * 100, 1)
            for lang, bytes_count in obj.languages.items()
        }


class RepositoryListSerializer(serializers.ModelSerializer):
    """Compact serializer for repository lists."""
    
    class Meta:
        model = Repository
        fields = [
            'id', 'name', 'full_name', 'description',
            'html_url', 'primary_language',
            'stars', 'forks', 'quality_score',
            'is_featured', 'is_hidden',
            'updated_at',
        ]


class RepositoryUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating repository settings."""
    
    class Meta:
        model = Repository
        fields = ['is_featured', 'is_hidden']
