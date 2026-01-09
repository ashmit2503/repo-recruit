"""
Developer Intelligence Scoring Engine.
Calculates comprehensive metrics from repository and contribution data.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
import statistics

from django.db.models import Avg, Sum, Count, Q
from django.utils import timezone


class ScoringEngine:
    """
    Calculates intelligence scores for a developer based on their GitHub data.
    All scores are 0-100.
    """

    def __init__(self, developer):
        self.developer = developer
        self.repos = list(developer.repositories.filter(is_hidden=False))

    def calculate_all_scores(self) -> Dict:
        """Calculate all intelligence metrics and return as dict."""
        return {
            'engineering_maturity': self._calculate_engineering_maturity(),
            'code_quality': self._calculate_code_quality(),
            'collaboration': self._calculate_collaboration(),
            'project_impact': self._calculate_project_impact(),
            'growth_trajectory': self._calculate_growth_trajectory(),
            'work_pattern': self._classify_work_pattern(),
            'risk_flags': self._detect_risk_flags(),
            'opportunity_flags': self._detect_opportunity_flags(),
        }

    def _calculate_engineering_maturity(self) -> Dict:
        """
        Engineering Maturity Score (0-100):
        - Code complexity & architecture indicators (25%)
        - Testing presence and coverage indicators (25%)
        - CI/CD maturity (25%)
        - Documentation quality (25%)
        """
        if not self.repos:
            return {'score': 0, 'breakdown': {}}

        # Testing score (25 points)
        repos_with_tests = sum(1 for r in self.repos if r.has_tests)
        testing_ratio = repos_with_tests / len(self.repos) if self.repos else 0
        testing_score = int(testing_ratio * 25)

        # CI/CD score (25 points)
        repos_with_ci = sum(1 for r in self.repos if r.has_ci)
        ci_ratio = repos_with_ci / len(self.repos) if self.repos else 0
        ci_score = int(ci_ratio * 25)

        # Documentation score (25 points)
        doc_scores = []
        for repo in self.repos:
            repo_doc = 0
            if repo.has_readme:
                repo_doc += 10
                if repo.readme_length > 500:
                    repo_doc += 5
                if repo.readme_length > 2000:
                    repo_doc += 5
            if repo.has_docs:
                repo_doc += 5
            doc_scores.append(min(repo_doc, 25))
        doc_score = int(statistics.mean(doc_scores)) if doc_scores else 0

        # Architecture score (25 points) - based on structure
        arch_scores = []
        for repo in self.repos:
            arch = 0
            if repo.file_count >= 5:
                arch += 5
            if repo.file_count >= 20:
                arch += 5
            if repo.directory_depth >= 2:
                arch += 5
            if repo.directory_depth >= 4:
                arch += 5
            if repo.detected_frameworks:
                arch += 5
            arch_scores.append(min(arch, 25))
        arch_score = int(statistics.mean(arch_scores)) if arch_scores else 0

        total = testing_score + ci_score + doc_score + arch_score

        return {
            'score': min(100, total),
            'breakdown': {
                'testing': testing_score,
                'cicd': ci_score,
                'documentation': doc_score,
                'architecture': arch_score,
            }
        }

    def _calculate_code_quality(self) -> Dict:
        """
        Code Quality Score (0-100):
        - Maintainability indicators (35%)
        - Consistency across repos (35%)
        - Documentation presence (30%)
        """
        if not self.repos:
            return {'score': 0, 'breakdown': {}}

        # Maintainability (35 points) - based on avg repo score
        avg_quality = statistics.mean([r.quality_score for r in self.repos])
        maintainability = int((avg_quality / 100) * 35)

        # Consistency (35 points) - variance in quality scores
        if len(self.repos) > 1:
            scores = [r.quality_score for r in self.repos]
            variance = statistics.variance(scores)
            # Lower variance = higher consistency
            consistency = max(0, 35 - int(variance / 100))
        else:
            consistency = 25

        # Documentation (30 points)
        readme_ratio = sum(1 for r in self.repos if r.has_readme) / len(self.repos)
        license_ratio = sum(1 for r in self.repos if r.has_license) / len(self.repos)
        documentation = int((readme_ratio * 15) + (license_ratio * 15))

        total = maintainability + consistency + documentation

        return {
            'score': min(100, total),
            'breakdown': {
                'maintainability': maintainability,
                'consistency': consistency,
                'documentation': documentation,
            }
        }

    def _calculate_collaboration(self) -> Dict:
        """
        Collaboration Score (0-100):
        - PR activity (30%)
        - Issue responsiveness (30%)
        - Team contributions (40%)
        """
        if not self.repos:
            return {'score': 0, 'breakdown': {}}

        # PR Activity (30 points)
        total_prs = sum(r.total_prs for r in self.repos)
        merged_prs = sum(r.merged_prs for r in self.repos)
        pr_score = min(30, total_prs * 2)  # Up to 30 points for 15+ PRs

        # Issue Activity (30 points)
        total_issues = sum(r.total_issues for r in self.repos)
        closed_issues = sum(r.closed_issues for r in self.repos)
        close_ratio = closed_issues / total_issues if total_issues > 0 else 0
        issue_score = int(min(15, total_issues) + close_ratio * 15)

        # Team Contributions (40 points)
        contrib_repos = sum(1 for r in self.repos if r.ownership_level == 'contributor')
        team_repos = sum(1 for r in self.repos if r.contributor_count > 1)
        team_score = min(40, (contrib_repos * 10) + (team_repos * 5))

        total = pr_score + issue_score + team_score

        return {
            'score': min(100, total),
            'breakdown': {
                'pr_activity': pr_score,
                'issue_activity': issue_score,
                'team_work': team_score,
            }
        }

    def _calculate_project_impact(self) -> Dict:
        """
        Project Impact Score (0-100):
        - Popularity (30%): stars, forks
        - Adoption (30%): watchers, usage
        - Longevity (40%): maintained over time
        """
        if not self.repos:
            return {'score': 0, 'breakdown': {}}

        # Popularity (30 points)
        total_stars = sum(r.stars for r in self.repos)
        total_forks = sum(r.forks for r in self.repos)
        popularity = min(30, int((total_stars / 10) + (total_forks / 5)))

        # Adoption (30 points)
        total_watchers = sum(r.watchers for r in self.repos)
        adoption = min(30, int(total_watchers / 5))

        # Longevity (40 points)
        long_maintained = sum(1 for r in self.repos if r.is_actively_maintained)
        active_months = sum(r.active_months for r in self.repos)
        longevity = min(40, (long_maintained * 10) + int(active_months / 3))

        total = popularity + adoption + longevity

        return {
            'score': min(100, total),
            'breakdown': {
                'popularity': popularity,
                'adoption': adoption,
                'longevity': longevity,
            }
        }

    def _calculate_growth_trajectory(self) -> Dict:
        """
        Growth Trajectory Score (0-100):
        - New tech adoption (40%)
        - Skill expansion (30%)
        - Improvement rate (30%)
        """
        if not self.repos:
            return {'score': 0, 'breakdown': {}}

        # New tech adoption (40 points) - frameworks & tools diversity
        all_frameworks = set()
        all_tools = set()
        for repo in self.repos:
            all_frameworks.update(repo.detected_frameworks or [])
            all_tools.update(repo.detected_tools or [])
        tech_score = min(40, len(all_frameworks) * 5 + len(all_tools) * 3)

        # Skill expansion (30 points) - language diversity
        all_languages = set()
        for repo in self.repos:
            all_languages.update(repo.languages.keys())
        skill_score = min(30, len(all_languages) * 5)

        # Improvement rate (30 points) - recent activity vs old
        recent_repos = [r for r in self.repos if r.pushed_at and 
                       r.pushed_at > timezone.now() - timedelta(days=180)]
        recent_ratio = len(recent_repos) / len(self.repos) if self.repos else 0
        improvement = int(recent_ratio * 30)

        total = tech_score + skill_score + improvement

        return {
            'score': min(100, total),
            'breakdown': {
                'tech_adoption': tech_score,
                'skill_expansion': skill_score,
                'improvement_rate': improvement,
            }
        }

    def _classify_work_pattern(self) -> str:
        """Classify developer's work pattern based on commit data."""
        if not self.repos:
            return 'unknown'

        total_commits = sum(r.total_commits for r in self.repos)
        active_months = max(1, sum(r.active_months for r in self.repos))
        commits_per_month = total_commits / active_months

        # Check commit consistency
        consistency_scores = [r.commit_frequency_score for r in self.repos if r.commit_frequency_score > 0]
        avg_consistency = statistics.mean(consistency_scores) if consistency_scores else 50

        if avg_consistency > 70 and commits_per_month > 10:
            return 'consistent_contributor'
        elif commits_per_month > 30:
            return 'burst_coder'
        elif sum(1 for r in self.repos if r.is_actively_maintained) > 2:
            return 'maintainer'
        else:
            return 'casual_contributor'

    def _detect_risk_flags(self) -> List[Dict]:
        """Detect potential concerns about the developer."""
        flags = []

        # Inactive for > 6 months
        recent_activity = any(
            r.pushed_at and r.pushed_at > timezone.now() - timedelta(days=180)
            for r in self.repos
        )
        if not recent_activity and self.repos:
            flags.append({
                'flag': 'inactive_recently',
                'severity': 'medium',
                'detail': 'No repository activity in the last 6 months'
            })

        # No testing
        repos_with_tests = sum(1 for r in self.repos if r.has_tests)
        if self.repos and repos_with_tests == 0:
            flags.append({
                'flag': 'no_testing',
                'severity': 'low',
                'detail': 'No test files detected in any repository'
            })

        # No documentation
        repos_with_readme = sum(1 for r in self.repos if r.has_readme)
        if self.repos and repos_with_readme / len(self.repos) < 0.5:
            flags.append({
                'flag': 'poor_documentation',
                'severity': 'low',
                'detail': 'Less than 50% of repositories have README files'
            })

        return flags

    def _detect_opportunity_flags(self) -> List[Dict]:
        """Detect positive indicators about the developer."""
        flags = []

        # High star count
        total_stars = sum(r.stars for r in self.repos)
        if total_stars > 100:
            flags.append({
                'flag': 'popular_projects',
                'detail': f'Projects have accumulated {total_stars} stars'
            })

        # Consistent contributor
        work_pattern = self._classify_work_pattern()
        if work_pattern == 'consistent_contributor':
            flags.append({
                'flag': 'consistent_contributor',
                'detail': 'Shows regular, consistent coding activity'
            })

        # Strong CI/CD adoption
        ci_ratio = sum(1 for r in self.repos if r.has_ci) / len(self.repos) if self.repos else 0
        if ci_ratio > 0.7:
            flags.append({
                'flag': 'devops_mindset',
                'detail': 'Strong CI/CD adoption across projects'
            })

        return flags


def calculate_and_save_metrics(developer):
    """Calculate all metrics and save to DeveloperMetrics model."""
    from apps.users.developer_metrics import DeveloperMetrics

    engine = ScoringEngine(developer)
    results = engine.calculate_all_scores()

    metrics, created = DeveloperMetrics.objects.update_or_create(
        developer=developer,
        defaults={
            'engineering_maturity_score': results['engineering_maturity']['score'],
            'engineering_maturity_breakdown': results['engineering_maturity']['breakdown'],
            'code_quality_score': results['code_quality']['score'],
            'code_quality_breakdown': results['code_quality']['breakdown'],
            'collaboration_score': results['collaboration']['score'],
            'collaboration_breakdown': results['collaboration']['breakdown'],
            'project_impact_score': results['project_impact']['score'],
            'project_impact_breakdown': results['project_impact']['breakdown'],
            'growth_trajectory_score': results['growth_trajectory']['score'],
            'growth_trajectory_breakdown': results['growth_trajectory']['breakdown'],
            'work_pattern': results['work_pattern'],
            'risk_flags': results['risk_flags'],
            'opportunity_flags': results['opportunity_flags'],
            'last_analysis_at': timezone.now(),
        }
    )

    # Update developer's overall score
    developer.overall_score = metrics.overall_intelligence_score
    developer.save(update_fields=['overall_score'])

    return metrics
