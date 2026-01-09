"""
Celery tasks for AI processing.
"""

import logging
from celery import shared_task

from .services import get_ai_service

logger = logging.getLogger(__name__)


@shared_task
def generate_repository_summary(repo_id: int):
    """
    Generate AI summary for a repository.
    """
    from apps.repositories.models import Repository
    from apps.github.client import GitHubClient
    
    try:
        repo = Repository.objects.get(id=repo_id)
    except Repository.DoesNotExist:
        logger.error(f"Repository {repo_id} not found")
        return
    
    # Skip if already has summary
    if repo.ai_summary:
        return
    
    try:
        # Get README if possible
        readme_content = None
        if repo.developer.github_access_token:
            try:
                client = GitHubClient(repo.developer.github_access_token)
                readme_content = client.get_repository_readme(repo.full_name)
            except Exception:
                pass
        
        ai_service = get_ai_service()
        summary = ai_service.generate_repository_summary(
            repo_name=repo.name,
            description=repo.description,
            languages=repo.languages,
            readme_content=readme_content,
            topics=repo.topics
        )
        
        repo.ai_summary = summary
        repo.save(update_fields=['ai_summary'])
        
        logger.info(f"Generated AI summary for repository {repo.full_name}")
        
    except Exception as e:
        logger.error(f"Error generating summary for repo {repo_id}: {e}")


@shared_task
def generate_match_explanation(match_id: int):
    """
    Generate AI explanation for a match.
    """
    from apps.matching.models import Match
    from apps.skills.models import Skill
    
    try:
        match = Match.objects.select_related('developer', 'job').get(id=match_id)
    except Match.DoesNotExist:
        logger.error(f"Match {match_id} not found")
        return
    
    # Skip if already has explanation
    if match.explanation:
        return
    
    try:
        # Get developer skills
        developer_skills = list(
            Skill.objects.filter(developer=match.developer)
            .values_list('name', flat=True)[:15]
        )
        
        ai_service = get_ai_service()
        explanation = ai_service.generate_match_explanation(
            developer_skills=developer_skills,
            job_title=match.job.title,
            required_skills=match.job.required_skills,
            matching_skills=match.matching_skills,
            missing_skills=match.missing_skills,
            match_score=match.match_score,
            experience_level=match.developer.experience_level,
            job_experience=match.job.experience_level
        )
        
        match.explanation = explanation
        match.save(update_fields=['explanation'])
        
        logger.info(f"Generated AI explanation for match {match_id}")
        
    except Exception as e:
        logger.error(f"Error generating explanation for match {match_id}: {e}")


@shared_task
def generate_developer_profile_summary(developer_id: int):
    """
    Generate AI summary for a developer profile.
    """
    from apps.users.models import Developer
    from apps.skills.models import Skill
    
    try:
        developer = Developer.objects.get(id=developer_id)
    except Developer.DoesNotExist:
        logger.error(f"Developer {developer_id} not found")
        return
    
    try:
        top_skills = list(
            Skill.objects.filter(developer=developer)
            .order_by('-proficiency')
            .values_list('name', flat=True)[:10]
        )
        
        ai_service = get_ai_service()
        summary = ai_service.generate_developer_profile_summary(
            github_username=developer.github_username or 'developer',
            total_repos=developer.total_repositories,
            total_stars=developer.total_stars,
            primary_languages=developer.primary_languages,
            top_skills=top_skills,
            experience_level=developer.experience_level,
            specialization=developer.specialization,
            overall_score=developer.overall_score
        )
        
        developer.ai_bio = summary
        developer.save(update_fields=['ai_bio'])
        
        logger.info(f"Generated AI profile summary for developer {developer_id}")
        
    except Exception as e:
        logger.error(f"Error generating profile summary for developer {developer_id}: {e}")


@shared_task
def batch_generate_summaries():
    """
    Generate AI summaries for all repositories without one.
    Run periodically to catch up on missing summaries.
    """
    from apps.repositories.models import Repository
    
    repos_without_summary = Repository.objects.filter(
        ai_summary='',
        analyzed_at__isnull=False
    )[:50]  # Process 50 at a time
    
    for repo in repos_without_summary:
        generate_repository_summary.delay(repo.id)
    
    logger.info(f"Queued {repos_without_summary.count()} repositories for AI summary generation")
