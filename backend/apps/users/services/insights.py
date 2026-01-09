import logging
from typing import Any, Dict, List
from datetime import timedelta

from django.db.models import Avg, Sum, Q
from django.utils import timezone

logger = logging.getLogger(__name__)


class InsightsEngine:
    def __init__(self, developer):
        self.developer = developer
        self._repos = None
        self._skills = None
        self._metrics = None

    @property
    def repos(self):
        if self._repos is None:
            from apps.repositories.models import Repository
            self._repos = Repository.objects.filter(
                developer=self.developer,
                analyzed_at__isnull=False,
                is_filtered_out=False,
            )
        return self._repos

    @property
    def skills(self):
        if self._skills is None:
            from apps.skills.models import Skill
            self._skills = Skill.objects.filter(developer=self.developer, is_verified=True)
        return self._skills

    @property
    def metrics(self):
        if self._metrics is None:
            try:
                self._metrics = self.developer.intelligence_metrics
            except Exception:
                self._metrics = None
        return self._metrics

    def generate_all_insights(self) -> Dict[str, Any]:
        return {
            'strengths': self._detect_strengths(),
            'improvements': self._detect_improvements(),
            'quick_wins': self._calculate_quick_wins(),
            'career_roadmap': self._build_career_roadmap(),
            'stats': self._calculate_stats(),
        }

    def _detect_strengths(self) -> List[Dict[str, str]]:
        strengths = []
        repo_count = self.repos.count()
        if repo_count == 0:
            return strengths

        repos_with_readme = self.repos.filter(has_readme=True, readme_length__gte=500).count()
        readme_pct = (repos_with_readme / repo_count) * 100
        if readme_pct >= 70:
            strengths.append({
                'icon': 'file-text',
                'title': 'Documentation Champion',
                'detail': f'{readme_pct:.0f}% of projects have detailed READMEs.',
            })

        repos_with_tests = self.repos.filter(has_tests=True).count()
        test_pct = (repos_with_tests / repo_count) * 100
        if test_pct >= 50:
            strengths.append({
                'icon': 'check-circle',
                'title': 'Testing Advocate',
                'detail': f'{test_pct:.0f}% of repositories include tests.',
            })

        repos_with_ci = self.repos.filter(has_ci=True).count()
        ci_pct = (repos_with_ci / repo_count) * 100
        if ci_pct >= 40:
            strengths.append({
                'icon': 'git-branch',
                'title': 'CI/CD Pro',
                'detail': f'{ci_pct:.0f}% of projects use continuous integration.',
            })

        avg_quality = self.repos.aggregate(avg=Avg('quality_score'))['avg'] or 0
        if avg_quality >= 70:
            strengths.append({
                'icon': 'star',
                'title': 'High Code Quality',
                'detail': f'Average quality score ({avg_quality:.0f}/100) exceeds standards.',
            })

        recent_repos = self.repos.filter(pushed_at__gte=timezone.now() - timedelta(days=90)).count()
        if recent_repos >= 3:
            strengths.append({
                'icon': 'activity',
                'title': 'Active Contributor',
                'detail': f'{recent_repos} repos updated in the last 90 days.',
            })

        total_stars = self.repos.aggregate(total=Sum('stars'))['total'] or 0
        if total_stars >= 50:
            strengths.append({
                'icon': 'users',
                'title': 'Community Impact',
                'detail': f'{total_stars} stars from the community.',
            })

        top_skills = self.skills.filter(proficiency__gte=80)[:3]
        if top_skills.exists():
            skill_names = ', '.join([s.name for s in top_skills])
            strengths.append({
                'icon': 'award',
                'title': 'Skill Specialist',
                'detail': f'Strong proficiency in {skill_names}.',
            })

        if self.developer.total_forks >= 20:
            strengths.append({
                'icon': 'share-2',
                'title': 'Open Source Contributor',
                'detail': f'{self.developer.total_forks} forks show real-world utility.',
            })

        return strengths[:5]

    def _detect_improvements(self) -> List[Dict[str, str]]:
        improvements = []
        repo_count = self.repos.count()
        if repo_count == 0:
            return improvements

        repos_without_tests = self.repos.filter(has_tests=False).count()
        if repos_without_tests > repo_count * 0.5:
            improvements.append({
                'icon': 'alert-triangle',
                'title': 'Add Tests to Projects',
                'detail': f'Only {100 - (repos_without_tests/repo_count)*100:.0f}% include tests.',
                'impact': '+10-15 points',
            })

        repos_without_readme = self.repos.filter(Q(has_readme=False) | Q(readme_length__lt=200)).count()
        if repos_without_readme > repo_count * 0.3:
            improvements.append({
                'icon': 'file',
                'title': 'Improve Documentation',
                'detail': f'{repos_without_readme} repos lack proper READMEs.',
                'impact': '+10-20 points',
            })

        repos_without_ci = self.repos.filter(has_ci=False).count()
        if repos_without_ci > repo_count * 0.6:
            improvements.append({
                'icon': 'refresh-cw',
                'title': 'Add CI/CD Pipelines',
                'detail': 'Most repos lack CI. Add GitHub Actions.',
                'impact': '+10 points per repo',
            })

        old_repos = self.repos.filter(pushed_at__lt=timezone.now() - timedelta(days=365)).count()
        if old_repos > 3:
            improvements.append({
                'icon': 'archive',
                'title': 'Archive Stale Projects',
                'detail': f'{old_repos} repos not updated in over a year.',
                'impact': 'Cleaner profile',
            })

        repos_without_license = self.repos.filter(has_license=False).count()
        if repos_without_license > repo_count * 0.5:
            improvements.append({
                'icon': 'shield',
                'title': 'Add Licenses',
                'detail': f'{repos_without_license} repos lack a license.',
                'impact': '+3 points per repo',
            })

        language_count = self.skills.filter(skill_type='language').count()
        if language_count < 3:
            improvements.append({
                'icon': 'layers',
                'title': 'Expand Skill Breadth',
                'detail': f'Only {language_count} languages detected.',
                'impact': 'More job matches',
            })

        return improvements[:5]

    def _calculate_quick_wins(self) -> List[Dict[str, Any]]:
        quick_wins = []

        top_repos_no_readme = list(
            self.repos.filter(Q(has_readme=False) | Q(readme_length__lt=200))
            .order_by('-stars')[:3]
            .values_list('id', 'full_name', 'stars')
        )
        if top_repos_no_readme:
            repo_names = ', '.join([r[1].split('/')[1] for r in top_repos_no_readme])
            quick_wins.append({
                'title': 'Add READMEs to Top Projects',
                'description': f'Add docs to: {repo_names}',
                'impact': 15,
                'action': 'Takes ~1 hour each',
            })

        starred_no_tests = list(
            self.repos.filter(has_tests=False, stars__gte=1)
            .order_by('-stars')[:2]
            .values_list('id', 'full_name', 'stars')
        )
        if starred_no_tests:
            repo_names = ', '.join([r[1].split('/')[1] for r in starred_no_tests])
            quick_wins.append({
                'title': 'Add Tests to Popular Repos',
                'description': f'Add tests to: {repo_names}',
                'impact': 12,
                'action': 'Takes 2-4 hours each',
            })

        tested_no_ci = list(
            self.repos.filter(has_tests=True, has_ci=False)[:3]
            .values_list('id', 'full_name')
        )
        if tested_no_ci:
            repo_names = ', '.join([r[1].split('/')[1] for r in tested_no_ci])
            quick_wins.append({
                'title': 'Add CI to Tested Projects',
                'description': f'Easy CI win: {repo_names}',
                'impact': 10,
                'action': 'Takes ~30 mins each',
            })

        return quick_wins[:3]

    def _build_career_roadmap(self) -> Dict[str, Any]:
        current_level = self.developer.experience_level or 'junior'
        current_score = self.developer.overall_score or 0

        level_configs = {
            'junior': ('mid', 60, '2-3 months', [
                {'task': 'Add tests to 3 projects', 'points': '+12', 'done': False},
                {'task': 'Improve docs on 4 projects', 'points': '+15', 'done': False},
                {'task': 'Add CI/CD to main projects', 'points': '+10', 'done': False},
                {'task': 'Build 1 complete best-practice project', 'points': '+15', 'done': False},
            ]),
            'mid': ('senior', 80, '6-12 months', [
                {'task': 'Maintain a popular OSS library', 'points': '+10', 'done': False},
                {'task': 'Show system design examples', 'points': '+8', 'done': False},
                {'task': 'Demonstrate DevOps capabilities', 'points': '+8', 'done': False},
                {'task': 'Get projects with 50+ stars', 'points': '+5', 'done': False},
            ]),
            'senior': ('staff', 95, '1-2 years', [
                {'task': 'Contribute to major OSS projects', 'points': '+5', 'done': False},
                {'task': 'Create technical content', 'points': '+5', 'done': False},
                {'task': 'Mentor via code reviews', 'points': '+5', 'done': False},
                {'task': 'Build projects with 100+ stars', 'points': '+5', 'done': False},
            ]),
        }

        cfg = level_configs.get(current_level, level_configs['junior'])
        next_level, target_score, estimated_time, milestones = cfg

        repos_with_tests = self.repos.filter(has_tests=True).count()
        if repos_with_tests >= 3:
            for m in milestones:
                if 'tests' in m['task'].lower():
                    m['done'] = True

        return {
            'current_level': current_level,
            'next_level': next_level,
            'current_score': current_score,
            'target_score': target_score,
            'gap': max(0, target_score - current_score),
            'milestones': milestones,
            'estimated_time': estimated_time,
        }

    def _calculate_stats(self) -> Dict[str, Any]:
        repo_count = self.repos.count()
        if repo_count == 0:
            return {
                'total_repos': 0,
                'total_stars': 0,
                'percent_with_tests': 0,
                'percent_with_ci': 0,
                'percent_with_docs': 0,
                'avg_quality': 0,
            }

        repos_with_tests = self.repos.filter(has_tests=True).count()
        repos_with_ci = self.repos.filter(has_ci=True).count()
        repos_with_docs = self.repos.filter(has_readme=True, readme_length__gte=500).count()
        avg_quality = self.repos.aggregate(avg=Avg('quality_score'))['avg'] or 0

        return {
            'total_repos': repo_count,
            'total_stars': self.repos.aggregate(total=Sum('stars'))['total'] or 0,
            'percent_with_tests': round((repos_with_tests / repo_count) * 100),
            'percent_with_ci': round((repos_with_ci / repo_count) * 100),
            'percent_with_docs': round((repos_with_docs / repo_count) * 100),
            'avg_quality': round(avg_quality),
        }


def generate_insights_for_developer(developer) -> Dict[str, Any]:
    engine = InsightsEngine(developer)
    return engine.generate_all_insights()
