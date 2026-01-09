"""
Celery tasks for matching.
"""

import logging
from typing import List, Optional

from celery import shared_task
from django.db import transaction
from django.db.models import Q

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def calculate_matches_for_job(self, job_id: int) -> dict:
    """
    Calculate matches for a newly posted job.
    Finds all eligible developers and calculates match scores.
    
    Returns dict with counts of matches created/updated.
    """
    from apps.jobs.models import Job
    from apps.users.models import Developer
    from .algorithm import calculate_and_save_match, MatchingAlgorithm
    
    logger.info(f"Starting match calculation for job {job_id}")
    
    try:
        job = Job.objects.select_related('company').get(id=job_id)
    except Job.DoesNotExist:
        logger.warning(f"Job {job_id} not found")
        return {'error': 'Job not found', 'created': 0, 'updated': 0}
    
    if not job.is_active:
        logger.info(f"Job {job_id} is not active, skipping matching")
        return {'error': 'Job not active', 'created': 0, 'updated': 0}
    
    if job.is_filled:
        logger.info(f"Job {job_id} is filled, skipping matching")
        return {'error': 'Job is filled', 'created': 0, 'updated': 0}
    
    # Find eligible developers
    developers = Developer.objects.filter(
        profile_analyzed=True,
        looking_for_job=True,
    ).exclude(
        profile_visibility='private'
    ).select_related('user')
    
    total_developers = developers.count()
    logger.info(f"Found {total_developers} eligible developers for job {job_id}")
    
    matches_created = 0
    matches_updated = 0
    matches_removed = 0
    errors = 0
    
    for i, developer in enumerate(developers):
        try:
            # Check if match already exists
            from .models import Match
            existing = Match.objects.filter(developer=developer, job=job).first()
            
            match = calculate_and_save_match(developer, job)
            
            if match:
                if existing:
                    matches_updated += 1
                else:
                    matches_created += 1
                    # Notify developer of new high-quality match
                    if match.match_score >= 80:
                        _notify_new_match(match)
            elif existing:
                # Match was removed (score dropped below threshold)
                matches_removed += 1
                
        except Exception as e:
            errors += 1
            logger.error(f"Error matching developer {developer.id} to job {job_id}: {e}")
        
        # Log progress every 100 developers
        if (i + 1) % 100 == 0:
            logger.info(f"Processed {i + 1}/{total_developers} developers for job {job_id}")
    
    result = {
        'job_id': job_id,
        'total_developers': total_developers,
        'created': matches_created,
        'updated': matches_updated,
        'removed': matches_removed,
        'errors': errors,
    }
    
    logger.info(f"Completed matching for job {job_id}: {result}")
    return result


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def calculate_matches_for_developer(self, developer_id: int) -> dict:
    """
    Calculate matches for a developer (after profile analysis).
    Finds all active jobs and calculates match scores.
    
    Returns dict with counts of matches created/updated.
    """
    from apps.jobs.models import Job
    from apps.users.models import Developer
    from .algorithm import calculate_and_save_match
    
    logger.info(f"Starting match calculation for developer {developer_id}")
    
    try:
        developer = Developer.objects.select_related('user').get(id=developer_id)
    except Developer.DoesNotExist:
        logger.warning(f"Developer {developer_id} not found")
        return {'error': 'Developer not found', 'created': 0, 'updated': 0}
    
    if not developer.profile_analyzed:
        logger.warning(f"Developer {developer_id} profile not analyzed")
        return {'error': 'Profile not analyzed', 'created': 0, 'updated': 0}
    
    if not developer.looking_for_job:
        logger.info(f"Developer {developer_id} not looking for job")
        return {'error': 'Not looking for job', 'created': 0, 'updated': 0}
    
    # Find active jobs
    jobs = Job.objects.filter(
        is_active=True, 
        is_filled=False
    ).select_related('company')
    
    total_jobs = jobs.count()
    logger.info(f"Found {total_jobs} active jobs for developer {developer_id}")
    
    matches_created = 0
    matches_updated = 0
    errors = 0
    high_quality_matches = []
    
    for i, job in enumerate(jobs):
        try:
            from .models import Match
            existing = Match.objects.filter(developer=developer, job=job).first()
            
            match = calculate_and_save_match(developer, job)
            
            if match:
                if existing:
                    matches_updated += 1
                else:
                    matches_created += 1
                    if match.match_score >= 80:
                        high_quality_matches.append(match.id)
                        
        except Exception as e:
            errors += 1
            logger.error(f"Error matching developer {developer_id} to job {job.id}: {e}")
        
        if (i + 1) % 100 == 0:
            logger.info(f"Processed {i + 1}/{total_jobs} jobs for developer {developer_id}")
    
    # Send consolidated notification for high-quality matches
    if high_quality_matches:
        _notify_developer_new_matches(developer_id, high_quality_matches)
    
    result = {
        'developer_id': developer_id,
        'total_jobs': total_jobs,
        'created': matches_created,
        'updated': matches_updated,
        'high_quality': len(high_quality_matches),
        'errors': errors,
    }
    
    logger.info(f"Completed matching for developer {developer_id}: {result}")
    return result


@shared_task
def recalculate_job_matches(job_id: int) -> dict:
    """
    Recalculate all matches for a job (e.g., after skills updated).
    Does not delete existing matches, just updates scores.
    """
    logger.info(f"Recalculating matches for job {job_id}")
    return calculate_matches_for_job(job_id)


@shared_task
def recalculate_developer_matches(developer_id: int) -> dict:
    """
    Recalculate all matches for a developer (e.g., after profile updated).
    """
    logger.info(f"Recalculating matches for developer {developer_id}")
    return calculate_matches_for_developer(developer_id)


@shared_task
def cleanup_stale_matches():
    """
    Remove matches for inactive/filled jobs.
    Should be run periodically (e.g., daily).
    """
    from .models import Match
    
    # Delete matches for inactive or filled jobs
    deleted_count, _ = Match.objects.filter(
        Q(job__is_active=False) | Q(job__is_filled=True)
    ).exclude(
        # Keep matches that progressed beyond initial contact
        status__in=['interviewing', 'offered', 'hired']
    ).delete()
    
    logger.info(f"Cleaned up {deleted_count} stale matches")
    return {'deleted': deleted_count}


@shared_task
def recalculate_all_matches():
    """
    Recalculate all matches in the system.
    Use sparingly - this is an expensive operation.
    """
    from apps.jobs.models import Job
    
    active_jobs = Job.objects.filter(is_active=True, is_filled=False)
    job_ids = list(active_jobs.values_list('id', flat=True))
    
    logger.info(f"Recalculating matches for {len(job_ids)} active jobs")
    
    # Queue jobs for processing
    for job_id in job_ids:
        calculate_matches_for_job.delay(job_id)
    
    return {'queued_jobs': len(job_ids)}


def _notify_new_match(match):
    """Send notification about a new high-quality match."""
    try:
        from apps.notifications.tasks import send_match_notification
        
        # Get developer user ID and job details
        developer_user_id = match.developer.user.id
        job = match.job
        company_name = job.company.name if job.company else 'Unknown Company'
        
        send_match_notification.delay(
            developer_user_id=developer_user_id,
            match_id=match.id,
            job_id=job.id,
            match_score=match.match_score,
            job_title=job.title,
            company_name=company_name,
        )
    except Exception as e:
        logger.warning(f"Failed to queue notification for match {match.id}: {e}")


def _notify_developer_new_matches(developer_id: int, match_ids: List[int]):
    """Send consolidated notification about new matches."""
    try:
        from apps.notifications.tasks import send_notification
        from apps.users.models import Developer
        from .models import Match
        
        developer = Developer.objects.select_related('user').get(id=developer_id)
        matches = Match.objects.filter(id__in=match_ids).select_related('job', 'job__company')
        
        if not matches:
            return
        
        match_count = len(match_ids)
        top_match = matches.order_by('-match_score').first()
        
        if match_count == 1:
            # Single match - send individual notification
            _notify_new_match(top_match)
        else:
            # Multiple matches - send summary
            job_titles = [m.job.title for m in matches[:3]]
            jobs_preview = ', '.join(job_titles)
            if match_count > 3:
                jobs_preview += f' and {match_count - 3} more'
            
            send_notification.delay(
                user_id=developer.user.id,
                notification_type='match_found',
                title=f"You have {match_count} new job matches!",
                body=f"New opportunities: {jobs_preview}. Your top match is {top_match.match_score}%.",
                link='/developer/matches',
                priority='high' if top_match.match_score >= 90 else 'normal',
                match_id=top_match.id,
                metadata={
                    'match_count': match_count,
                    'match_ids': match_ids,
                    'top_score': top_match.match_score,
                }
            )
    except Exception as e:
        logger.warning(f"Failed to queue notification for developer {developer_id}: {e}")
