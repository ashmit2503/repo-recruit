"""
Celery tasks for repository analysis.
"""

import logging
from datetime import datetime
from typing import List

from celery import shared_task, chord, group
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def analyze_developer_profile(self, developer_id: int):
    """
    Main task to analyze a developer's GitHub profile.
    Fetches all repositories and dispatches parallel analysis tasks.
    
    Args:
        developer_id: The developer's ID
    """
    from apps.users.models import Developer
    from apps.github.client import GitHubClient
    from .models import Repository
    
    logger.info(f"Starting profile analysis for developer {developer_id}")
    
    try:
        developer = Developer.objects.get(id=developer_id)
    except Developer.DoesNotExist:
        logger.error(f"Developer {developer_id} not found")
        return
    
    if not developer.github_access_token:
        logger.error(f"Developer {developer_id} has no GitHub token")
        developer.analysis_in_progress = False
        developer.analysis_status = 'Error: No GitHub token'
        developer.save(update_fields=['analysis_in_progress', 'analysis_status'])
        return
    
    # Update status: Fetching repos
    developer.analysis_status = 'Fetching repositories from GitHub...'
    developer.save(update_fields=['analysis_status'])
    
    try:
        # Initialize GitHub client
        client = GitHubClient(developer.github_access_token)
        
        # Fetch all repositories
        repos_data = client.get_repositories(max_repos=100)
        logger.info(f"Fetched {len(repos_data)} repositories for developer {developer_id}")
        
        if not repos_data:
            developer.analysis_in_progress = False
            developer.profile_analyzed = True
            developer.analysis_date = timezone.now()
            developer.total_repositories = 0
            developer.analysis_status = 'Complete - No repositories found'
            developer.save()
            
            # Send analysis complete notification
            from apps.notifications.tasks import send_analysis_complete_notification
            send_analysis_complete_notification.delay(
                developer_id=developer_id,
                total_repos=0,
                overall_score=0
            )
            return
        
        # Update status: Creating records
        developer.analysis_status = f'Found {len(repos_data)} repositories, creating records...'
        developer.analysis_total_repos = len(repos_data)
        developer.analysis_completed_repos = 0
        developer.save(update_fields=['analysis_status', 'analysis_total_repos', 'analysis_completed_repos'])
        
        # Create or update repository records
        repo_ids = []
        for repo_data in repos_data:
            repo, created = Repository.objects.update_or_create(
                github_id=repo_data['id'],
                defaults={
                    'developer': developer,
                    'name': repo_data['name'],
                    'full_name': repo_data['full_name'],
                    'description': repo_data.get('description') or '',
                    'html_url': repo_data['html_url'],
                    'homepage': repo_data.get('homepage'),
                    'is_fork': repo_data.get('fork', False),
                    'is_private': repo_data.get('private', False),
                    'is_archived': repo_data.get('archived', False),
                    'created_at': repo_data['created_at'],
                    'updated_at': repo_data['updated_at'],
                    'pushed_at': repo_data.get('pushed_at'),
                    'size_kb': repo_data.get('size', 0),
                    'stars': repo_data.get('stargazers_count', 0),
                    'forks': repo_data.get('forks_count', 0),
                    'watchers': repo_data.get('watchers_count', 0),
                    'open_issues': repo_data.get('open_issues_count', 0),
                    'primary_language': repo_data.get('language'),
                    'license_name': repo_data.get('license'),
                    'default_branch': repo_data.get('default_branch', 'main'),
                }
            )
            repo_ids.append(repo.id)
        
        # Update status: Analyzing
        developer.analysis_status = f'Analyzing {len(repo_ids)} repositories...'
        developer.save(update_fields=['analysis_status'])
        
        # Dispatch parallel analysis tasks and aggregate when done
        analysis_tasks = group(
            analyze_single_repository.s(repo_id, developer.github_access_token, developer_id)
            for repo_id in repo_ids
        )
        
        # Use chord to run aggregation after all repos are analyzed
        callback = aggregate_developer_stats.s(developer_id)
        chord(analysis_tasks)(callback)
        
        logger.info(f"Dispatched {len(repo_ids)} analysis tasks for developer {developer_id}")
        
    except Exception as e:
        logger.error(f"Error analyzing profile for developer {developer_id}: {e}")
        developer.analysis_in_progress = False
        developer.analysis_status = f'Error: {str(e)[:80]}'
        developer.save(update_fields=['analysis_in_progress', 'analysis_status'])
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def analyze_single_repository(self, repo_id: int, access_token: str, developer_id: int = None):
    """
    Analyze a single repository using the enhanced RepoRecruit methodology.
    
    Args:
        repo_id: Repository ID
        access_token: GitHub access token (encrypted)
        developer_id: Developer ID for progress tracking
    """
    from apps.github.client import GitHubClient
    from apps.users.models import Developer
    from .models import Repository
    from .analyzer import RepositoryAnalyzer
    
    try:
        repo = Repository.objects.get(id=repo_id)
    except Repository.DoesNotExist:
        logger.error(f"Repository {repo_id} not found")
        return {'id': repo_id, 'success': False}
    
    # Get developer's GitHub username for contribution tracking
    github_username = None
    if developer_id:
        try:
            developer = Developer.objects.get(id=developer_id)
            github_username = developer.github_username
        except Developer.DoesNotExist:
            pass
    
    try:
        client = GitHubClient(access_token)
        
        # Get full repository data
        repo_data = client.get_repository(repo.full_name)
        if not repo_data:
            logger.warning(f"Could not fetch repo data for {repo.full_name}")
            return {'id': repo_id, 'success': False}
        
        # Analyze the repository with enhanced methodology
        analyzer = RepositoryAnalyzer(client, repo_data, developer_username=github_username)
        results = analyzer.analyze()
        
        # === Filtering status ===
        repo.is_filtered_out = results.get('is_filtered_out', False)
        repo.filter_reason = results.get('filter_reason', '')
        
        # === Core scores ===
        repo.documentation_score = results['documentation_score']
        repo.testing_score = results['testing_score']
        repo.activity_score = results['activity_score']
        repo.social_score = results['social_score']
        repo.structure_score = results['structure_score']
        repo.quality_score = results['quality_score']
        
        # === Documentation details ===
        repo.has_readme = results['has_readme']
        repo.readme_length = results['readme_length']
        repo.readme_content_score = results.get('readme_content_score', 0)
        repo.has_installation_docs = results.get('has_installation_docs', False)
        repo.has_usage_examples = results.get('has_usage_examples', False)
        repo.has_api_docs = results.get('has_api_docs', False)
        repo.has_screenshots = results.get('has_screenshots', False)
        repo.has_badges = results.get('has_badges', False)
        repo.has_docs = results['has_docs']
        repo.has_wiki = results['has_wiki']
        
        # === Testing details ===
        repo.has_tests = results['has_tests']
        repo.test_file_count = results.get('test_file_count', 0)
        repo.has_test_config = results.get('has_test_config', False)
        repo.has_coverage_config = results.get('has_coverage_config', False)
        repo.has_ci = results['has_ci']
        repo.ci_tools = results['ci_tools']
        
        # === Code quality tools ===
        repo.has_linter_config = results.get('has_linter_config', False)
        repo.has_formatter_config = results.get('has_formatter_config', False)
        repo.has_type_checking = results.get('has_type_checking', False)
        
        # === Structure details ===
        repo.has_license = results['has_license']
        repo.has_proper_structure = results.get('has_proper_structure', False)
        repo.branch_count = results.get('branch_count', 1)
        repo.commit_message_quality_score = results.get('commit_message_quality_score', 0)
        
        # === Languages and topics ===
        repo.languages = results['languages']
        repo.primary_language = results['primary_language']
        repo.topics = results['topics']
        
        # === Contribution metrics (from GitHub API) ===
        repo.total_commits = results.get('total_commits', 0)
        repo.developer_commits = results.get('developer_commits', 0)
        repo.ownership_percentage = results.get('ownership_percentage', 0.0)
        repo.ownership_level = results.get('ownership_level', 'unknown')
        repo.contributor_count = results.get('contributor_count', 0)
        
        # === Repository stats (PRs, issues) ===
        repo.total_prs = results.get('total_prs', 0)
        repo.merged_prs = results.get('merged_prs', 0)
        repo.total_issues = results.get('total_issues', 0)
        repo.closed_issues = results.get('closed_issues', 0)
        
        # === Analysis metadata ===
        repo.analyzed_at = timezone.now()
        repo.analysis_version = '2.0'
        repo.save()
        
        # Update progress on developer
        if developer_id:
            try:
                from django.db.models import F
                Developer.objects.filter(id=developer_id).update(
                    analysis_completed_repos=F('analysis_completed_repos') + 1
                )
            except Exception:
                pass  # Don't fail the whole task on progress update
        
        # Log result with filtering status
        if repo.is_filtered_out:
            logger.info(f"Repository {repo.full_name}: FILTERED ({repo.filter_reason})")
        else:
            logger.info(f"Analyzed repository {repo.full_name}: score={repo.quality_score}")
        
        return {
            'id': repo_id,
            'success': True,
            'quality_score': repo.quality_score,
            'is_filtered': repo.is_filtered_out,
            'filter_reason': repo.filter_reason,
            'languages': list(results['languages'].keys()),
        }
        
    except Exception as e:
        logger.error(f"Error analyzing repository {repo_id}: {e}")
        raise self.retry(exc=e)


@shared_task
def aggregate_developer_stats(results: List[dict], developer_id: int):
    """
    Aggregate statistics after all repositories are analyzed.
    
    Args:
        results: List of results from analyze_single_repository tasks
        developer_id: Developer ID
    """
    from apps.users.models import Developer
    from apps.skills.services import extract_skills_from_repositories
    from .models import Repository
    
    logger.info(f"Aggregating stats for developer {developer_id}")
    
    try:
        developer = Developer.objects.get(id=developer_id)
    except Developer.DoesNotExist:
        logger.error(f"Developer {developer_id} not found")
        return
    
    try:
        # Get all analyzed repositories
        repos = Repository.objects.filter(
            developer=developer,
            analyzed_at__isnull=False
        )
        
        if not repos.exists():
            developer.analysis_in_progress = False
            developer.profile_analyzed = True
            developer.analysis_date = timezone.now()
            developer.save()
            
            # Send analysis complete notification
            from apps.notifications.tasks import send_analysis_complete_notification
            send_analysis_complete_notification.delay(
                developer_id=developer_id,
                total_repos=0,
                overall_score=0
            )
            return
        
        # Calculate aggregate statistics
        total_repos = repos.count()
        total_stars = sum(r.stars for r in repos)
        total_forks = sum(r.forks for r in repos)
        
        # Calculate overall score (weighted average by stars)
        if total_stars > 0:
            import math
            weighted_sum = sum(r.quality_score * (1 + math.log(r.stars + 1)) for r in repos)
            weight_total = sum(1 + math.log(r.stars + 1) for r in repos)
            overall_score = int(weighted_sum / weight_total)
        else:
            overall_score = int(sum(r.quality_score for r in repos) / total_repos)
        
        # Calculate contribution years
        oldest_repo = repos.order_by('created_at').first()
        if oldest_repo:
            years = (timezone.now() - oldest_repo.created_at).days / 365
            contribution_years = max(1, int(years))
        else:
            contribution_years = 0
        
        # Calculate primary languages
        language_bytes = {}
        for repo in repos:
            for lang, bytes_count in repo.languages.items():
                language_bytes[lang] = language_bytes.get(lang, 0) + bytes_count
        
        total_bytes = sum(language_bytes.values())
        primary_languages = []
        if total_bytes > 0:
            for lang, bytes_count in sorted(language_bytes.items(), key=lambda x: x[1], reverse=True)[:5]:
                primary_languages.append({
                    'name': lang,
                    'bytes': bytes_count,
                    'percentage': round(bytes_count / total_bytes * 100, 1)
                })
        
        # Determine experience level
        experience_level = _determine_experience_level(
            contribution_years, overall_score, total_stars
        )
        
        # Determine specialization
        specialization = _determine_specialization(repos, primary_languages)
        
        # Update developer profile
        developer.total_repositories = total_repos
        developer.total_stars = total_stars
        developer.total_forks = total_forks
        developer.overall_score = overall_score
        developer.contribution_years = contribution_years
        developer.primary_languages = primary_languages
        developer.experience_level = experience_level
        developer.specialization = specialization
        developer.profile_analyzed = True
        developer.analysis_date = timezone.now()
        developer.analysis_in_progress = False
        developer.save()
        
        # Extract skills
        extract_skills_from_repositories(developer)
        
        # Calculate intelligence metrics
        developer.analysis_status = 'Calculating intelligence scores...'
        developer.save(update_fields=['analysis_status'])
        
        from apps.ai.scoring_engine import calculate_and_save_metrics
        try:
            metrics = calculate_and_save_metrics(developer)
            logger.info(f"Calculated intelligence scores for developer {developer_id}: overall={metrics.overall_intelligence_score}")
        except Exception as e:
            logger.warning(f"Failed to calculate intelligence metrics: {e}")
        
        # Mark analysis complete
        developer.analysis_status = 'Analysis complete'
        developer.analysis_in_progress = False
        developer.save(update_fields=['analysis_status', 'analysis_in_progress'])
        
        # Send analysis complete notification
        from apps.notifications.tasks import send_analysis_complete_notification
        send_analysis_complete_notification.delay(
            developer_id=developer_id,
            total_repos=total_repos,
            overall_score=overall_score
        )
        
        # Trigger match calculation
        from apps.matching.tasks import calculate_matches_for_developer
        calculate_matches_for_developer.delay(developer_id)
        
        # Generate AI summaries
        from apps.ai.tasks import generate_developer_profile_summary
        generate_developer_profile_summary.delay(developer_id)
        
        # Generate AI summaries for repos without them
        for repo in repos:
            if not repo.ai_summary:
                from apps.ai.tasks import generate_repository_summary
                generate_repository_summary.delay(repo.id)
        
        logger.info(f"Completed analysis for developer {developer_id}: score={overall_score}")
        
    except Exception as e:
        logger.error(f"Error aggregating stats for developer {developer_id}: {e}")
        developer.analysis_in_progress = False
        developer.analysis_status = f'Error: {str(e)[:50]}'
        developer.save(update_fields=['analysis_in_progress', 'analysis_status'])
        raise


def _determine_experience_level(years: int, score: int, stars: int) -> str:
    """Determine developer experience level."""
    # Override: Exceptional quality regardless of years
    if score > 85 and stars > 100:
        return 'senior'
    
    if years < 2:
        return 'junior'
    elif years < 5:
        return 'mid' if score > 60 else 'junior'
    else:
        return 'senior' if score > 70 else 'mid'


def _determine_specialization(repos, primary_languages) -> str:
    """Determine developer specialization."""
    frontend_langs = {'JavaScript', 'TypeScript', 'HTML', 'CSS', 'Vue', 'React'}
    backend_langs = {'Python', 'Java', 'Go', 'Ruby', 'PHP', 'C#', 'Rust', 'Kotlin', 'C++'}
    mobile_langs = {'Swift', 'Kotlin', 'Dart', 'Objective-C'}
    ml_keywords = {'machine learning', 'deep learning', 'neural', 'tensorflow', 'pytorch', 'data science'}
    
    lang_names = {l['name'] for l in primary_languages[:3]} if primary_languages else set()
    
    # Check for ML based on topics and descriptions
    ml_score = 0
    for repo in repos:
        text = f"{repo.description} {' '.join(repo.topics)}".lower()
        if any(kw in text for kw in ml_keywords):
            ml_score += 1
    
    if ml_score >= 3:
        return 'ml'
    
    # Check language overlap
    mobile_count = len(lang_names & mobile_langs)
    frontend_count = len(lang_names & frontend_langs)
    backend_count = len(lang_names & backend_langs)
    
    if mobile_count >= 2:
        return 'mobile'
    elif frontend_count >= 2 and backend_count >= 2:
        return 'fullstack'
    elif frontend_count > backend_count:
        return 'frontend'
    elif backend_count > frontend_count:
        return 'backend'
    else:
        return 'fullstack'


@shared_task
def retrain_quality_model():
    """
    Periodic task to retrain the ML quality prediction model.
    Scheduled to run weekly.
    """
    from .ml_model import train_quality_model
    
    logger.info("Starting ML model retraining")
    
    try:
        metrics = train_quality_model()
        logger.info(f"ML model retrained successfully: {metrics}")
        return metrics
    except Exception as e:
        logger.error(f"Error retraining ML model: {e}")
        raise
