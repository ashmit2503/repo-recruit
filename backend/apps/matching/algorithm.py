"""
Matching algorithm implementation.
Calculates compatibility scores between developers and jobs.
"""

import logging
import re
from typing import Any, Dict, List, Optional, Set, Tuple
from difflib import SequenceMatcher

from apps.jobs.models import Job
from apps.repositories.models import Repository
from apps.skills.models import Skill, SkillDefinition
from apps.users.models import Developer

from .models import Match

logger = logging.getLogger(__name__)


# Skill aliases for better matching
SKILL_ALIASES = {
    'javascript': ['js', 'ecmascript', 'es6', 'es2015'],
    'typescript': ['ts'],
    'python': ['py', 'python3', 'python2'],
    'react': ['reactjs', 'react.js'],
    'vue': ['vuejs', 'vue.js'],
    'angular': ['angularjs', 'angular.js'],
    'node': ['nodejs', 'node.js'],
    'postgres': ['postgresql', 'psql'],
    'mongodb': ['mongo'],
    'kubernetes': ['k8s'],
    'docker': ['containers'],
    'aws': ['amazon web services'],
    'gcp': ['google cloud', 'google cloud platform'],
    'azure': ['microsoft azure'],
    'c++': ['cpp', 'cplusplus'],
    'c#': ['csharp', 'c-sharp'],
    'golang': ['go'],
    'ruby': ['rb'],
    '.net': ['dotnet'],
    'machine learning': ['ml'],
    'artificial intelligence': ['ai'],
    'rest': ['restful', 'rest api'],
    'graphql': ['gql'],
}


def normalize_skill(skill: str) -> str:
    """Normalize a skill name for comparison."""
    # Lowercase and strip whitespace
    normalized = skill.lower().strip()
    # Remove special characters except + and #
    normalized = re.sub(r'[^a-z0-9+#\s]', '', normalized)
    # Collapse multiple spaces
    normalized = re.sub(r'\s+', ' ', normalized).strip()
    return normalized


def get_skill_variants(skill: str) -> Set[str]:
    """Get all variants/aliases of a skill."""
    normalized = normalize_skill(skill)
    variants = {normalized}
    
    # Add aliases
    for main_skill, aliases in SKILL_ALIASES.items():
        if normalized == main_skill or normalized in aliases:
            variants.add(main_skill)
            variants.update(aliases)
            break
    
    return variants


def skills_match(skill1: str, skill2: str) -> bool:
    """Check if two skills match (considering aliases)."""
    variants1 = get_skill_variants(skill1)
    variants2 = get_skill_variants(skill2)
    return bool(variants1 & variants2)


class MatchingAlgorithm:
    """
    Algorithm to calculate match scores between developers and jobs.
    
    Scoring Formula:
    Total = (Skill Match × 50%) + (Experience × 15%) + (Location/Remote × 15%) + (Project Relevance × 10%) + (Salary Fit × 10%)
    
    Each component is scored 0-1 and weighted accordingly.
    """

    # Weight configuration - should sum to 1.0
    SKILL_WEIGHT = 0.50
    EXPERIENCE_WEIGHT = 0.15
    LOCATION_WEIGHT = 0.15
    PROJECT_WEIGHT = 0.10
    SALARY_WEIGHT = 0.10
    
    MIN_MATCH_THRESHOLD = 50  # Minimum score (%) to create a match
    HIGH_MATCH_THRESHOLD = 80  # High quality match threshold

    def calculate_match(self, developer: Developer, job: Job) -> Dict[str, Any]:
        """
        Calculate comprehensive match score between a developer and job.
        
        Returns dict with:
        - match_score: 0-100 integer (overall)
        - skill_overlap_score: 0-1 float
        - experience_score: 0-1 float  
        - location_score: 0-1 float
        - project_relevance_score: 0-1 float
        - salary_score: 0-1 float
        - matching_skills: list of matching skill names
        - missing_skills: list of missing required skill names
        - relevant_project_ids: list of relevant repository IDs
        - match_reasons: list of reasons why this is a good/bad match
        """
        # Get developer skills (normalized)
        dev_skills = self._get_developer_skills(developer)
        
        # Get job requirements (normalized)
        required_skills = set(normalize_skill(s) for s in job.required_skills if s)
        nice_to_have = set(normalize_skill(s) for s in job.nice_to_have_skills if s)
        
        # Calculate all score components
        skill_result = self._calculate_skill_overlap(dev_skills, required_skills, nice_to_have)
        experience_result = self._calculate_experience_match(developer, job)
        location_result = self._calculate_location_match(developer, job)
        project_result = self._calculate_project_relevance(developer, required_skills | nice_to_have)
        salary_result = self._calculate_salary_fit(developer, job)
        
        # Calculate weighted total
        total_score = (
            skill_result['score'] * self.SKILL_WEIGHT +
            experience_result['score'] * self.EXPERIENCE_WEIGHT +
            location_result['score'] * self.LOCATION_WEIGHT +
            project_result['score'] * self.PROJECT_WEIGHT +
            salary_result['score'] * self.SALARY_WEIGHT
        )
        
        # Collect match reasons
        match_reasons = []
        if skill_result['score'] >= 0.8:
            match_reasons.append("Strong skill match")
        if experience_result['score'] == 1.0:
            match_reasons.append("Perfect experience level match")
        if location_result['score'] == 1.0:
            match_reasons.append("Location/remote preference aligned")
        if project_result['score'] >= 0.7:
            match_reasons.append("Relevant project experience")
        if salary_result['score'] == 1.0:
            match_reasons.append("Salary expectations align")
        
        return {
            'match_score': int(round(total_score * 100)),
            'skill_overlap_score': round(skill_result['score'], 3),
            'experience_score': round(experience_result['score'], 3),
            'location_score': round(location_result['score'], 3),
            'project_relevance_score': round(project_result['score'], 3),
            'salary_score': round(salary_result['score'], 3),
            'matching_skills': skill_result['matching'],
            'missing_skills': skill_result['missing'],
            'partially_matched_skills': skill_result.get('partial', []),
            'relevant_project_ids': project_result['project_ids'],
            'match_reasons': match_reasons,
            'score_breakdown': {
                'skills': f"{skill_result['score'] * 100:.0f}% ({len(skill_result['matching'])}/{len(required_skills)} required)",
                'experience': experience_result['reason'],
                'location': location_result['reason'],
                'projects': f"{len(project_result['project_ids'])} relevant projects",
                'salary': salary_result['reason'],
            }
        }

    def _get_developer_skills(self, developer: Developer) -> Set[str]:
        """Get all developer skills as normalized names."""
        skills = set()
        
        # From skills table (highest confidence)
        for skill in Skill.objects.filter(developer=developer):
            skills.add(normalize_skill(skill.name))
            if skill.normalized_name:
                skills.add(skill.normalized_name)
        
        # From primary languages
        if developer.primary_languages:
            for lang in developer.primary_languages:
                if isinstance(lang, dict) and 'name' in lang:
                    skills.add(normalize_skill(lang['name']))
                elif isinstance(lang, str):
                    skills.add(normalize_skill(lang))
        
        # From repositories (languages and topics)
        repos = Repository.objects.filter(developer=developer, is_hidden=False)
        for repo in repos:
            # Add languages
            if repo.languages:
                for lang in repo.languages.keys():
                    skills.add(normalize_skill(lang))
            # Add topics that look like skills
            if repo.topics:
                for topic in repo.topics:
                    normalized_topic = normalize_skill(topic)
                    # Only add topics that are likely skills (not generic terms)
                    if len(normalized_topic) > 1 and not normalized_topic.isdigit():
                        skills.add(normalized_topic)
        
        return skills

    def _calculate_skill_overlap(
        self, 
        dev_skills: Set[str], 
        required: Set[str], 
        nice_to_have: Set[str]
    ) -> Dict[str, Any]:
        """
        Calculate skill overlap score with fuzzy matching.
        
        Returns:
        - score: 0-1 float
        - matching: list of matching required skills
        - missing: list of missing required skills
        - partial: list of partially matching skills
        """
        if not required:
            return {'score': 1.0, 'matching': [], 'missing': [], 'partial': []}
        
        matching = []
        missing = []
        partial = []
        
        for req_skill in required:
            matched = False
            
            # Exact match or alias match
            for dev_skill in dev_skills:
                if skills_match(req_skill, dev_skill):
                    matching.append(req_skill)
                    matched = True
                    break
            
            if not matched:
                # Fuzzy match for similar skills
                best_ratio = 0
                best_match = None
                for dev_skill in dev_skills:
                    ratio = SequenceMatcher(None, req_skill, dev_skill).ratio()
                    if ratio > best_ratio and ratio > 0.8:
                        best_ratio = ratio
                        best_match = dev_skill
                
                if best_match:
                    partial.append(f"{req_skill} (similar: {best_match})")
                else:
                    missing.append(req_skill)
        
        # Required match ratio (partial matches count as 0.5)
        required_ratio = (len(matching) + len(partial) * 0.5) / len(required) if required else 1.0
        
        # Nice-to-have bonus (max 15%)
        nice_matching = 0
        for nice_skill in nice_to_have:
            for dev_skill in dev_skills:
                if skills_match(nice_skill, dev_skill):
                    nice_matching += 1
                    break
        
        nice_bonus = min(0.15, nice_matching * 0.03) if nice_to_have else 0
        
        # Total skill score (capped at 1.0)
        score = min(1.0, required_ratio + nice_bonus)
        
        return {
            'score': score,
            'matching': matching,
            'missing': missing,
            'partial': partial,
        }

    def _calculate_experience_match(self, developer: Developer, job: Job) -> Dict[str, Any]:
        """
        Calculate experience level match with nuanced scoring.
        
        Returns dict with score (0-1) and reason.
        """
        level_values = {
            'junior': 1,
            'mid': 2,
            'senior': 3,
            'lead': 4,
        }
        
        dev_level = level_values.get(developer.experience_level, 2)
        job_level = level_values.get(job.experience_level, 2)
        
        diff = dev_level - job_level
        
        if diff == 0:
            return {'score': 1.0, 'reason': 'Perfect experience match'}
        elif diff == 1:
            # Slightly overqualified - good, might take the job
            return {'score': 0.85, 'reason': 'Slightly overqualified'}
        elif diff == -1:
            # Slightly underqualified - could grow into role
            return {'score': 0.75, 'reason': 'Slightly underqualified but could grow'}
        elif diff == 2:
            # Very overqualified - unlikely to be interested
            return {'score': 0.5, 'reason': 'May be overqualified'}
        elif diff == -2:
            # Underqualified - stretch role
            return {'score': 0.4, 'reason': 'Underqualified for role'}
        elif diff > 2:
            # Way overqualified
            return {'score': 0.3, 'reason': 'Significantly overqualified'}
        else:
            # Way underqualified
            return {'score': 0.2, 'reason': 'Significantly underqualified'}

    def _calculate_location_match(self, developer: Developer, job: Job) -> Dict[str, Any]:
        """
        Calculate location/remote preference match.
        
        Returns dict with score (0-1) and reason.
        """
        job_remote = job.remote_option  # 'remote', 'hybrid', 'onsite'
        dev_remote = developer.remote_preference  # 'required', 'preferred', 'no_preference', 'onsite'
        
        # Fully remote job
        if job_remote == 'remote':
            if dev_remote == 'required':
                return {'score': 1.0, 'reason': 'Remote job matches remote requirement'}
            elif dev_remote == 'preferred':
                return {'score': 1.0, 'reason': 'Remote job matches preference'}
            elif dev_remote == 'no_preference':
                return {'score': 1.0, 'reason': 'Remote job available'}
            else:  # onsite preferred
                return {'score': 0.7, 'reason': 'Remote job but developer prefers onsite'}
        
        # Hybrid job
        elif job_remote == 'hybrid':
            if dev_remote == 'required':
                return {'score': 0.5, 'reason': 'Hybrid job but remote required'}
            elif dev_remote == 'preferred':
                return {'score': 0.8, 'reason': 'Hybrid job, partial remote'}
            elif dev_remote == 'no_preference':
                return {'score': 0.9, 'reason': 'Hybrid available'}
            else:  # onsite
                return {'score': 0.85, 'reason': 'Hybrid job with onsite component'}
        
        # Onsite job
        else:  # onsite
            if dev_remote == 'required':
                return {'score': 0.2, 'reason': 'Onsite job but remote required'}
            elif dev_remote == 'preferred':
                return {'score': 0.4, 'reason': 'Onsite job but remote preferred'}
            else:
                # Check location match
                location_match = self._check_location_match(
                    developer.location, 
                    developer.preferred_locations,
                    job.location
                )
                if location_match:
                    return {'score': 1.0, 'reason': 'Location matches preference'}
                else:
                    return {'score': 0.6, 'reason': 'Onsite job, location may not match'}

    def _check_location_match(
        self, 
        dev_location: str, 
        preferred_locations: List[str],
        job_location: str
    ) -> bool:
        """Check if job location matches developer's location preferences."""
        if not job_location:
            return True
        
        job_loc_lower = job_location.lower()
        
        # Check current location
        if dev_location and dev_location.lower() in job_loc_lower:
            return True
        
        # Check preferred locations
        for pref_loc in (preferred_locations or []):
            if pref_loc.lower() in job_loc_lower or job_loc_lower in pref_loc.lower():
                return True
        
        return False

    def _calculate_project_relevance(
        self, 
        developer: Developer, 
        target_skills: Set[str]
    ) -> Dict[str, Any]:
        """
        Find repositories that demonstrate required skills.
        
        Returns:
        - score: 0-1 float
        - project_ids: list of relevant repository IDs
        """
        if not target_skills:
            return {'score': 0.5, 'project_ids': []}
        
        relevant_repos = []
        
        repos = Repository.objects.filter(
            developer=developer,
            is_hidden=False
        ).order_by('-quality_score', '-stars')[:30]  # Limit for performance
        
        for repo in repos:
            repo_skills = set()
            
            # Add languages
            if repo.languages:
                for lang in repo.languages.keys():
                    repo_skills.add(normalize_skill(lang))
            
            # Add topics
            if repo.topics:
                for topic in repo.topics:
                    repo_skills.add(normalize_skill(topic))
            
            # Check description for skill mentions
            if repo.description:
                desc_lower = repo.description.lower()
                for skill in target_skills:
                    if skill in desc_lower:
                        repo_skills.add(skill)
            
            # Check overlap with target skills
            overlap = set()
            for repo_skill in repo_skills:
                for target_skill in target_skills:
                    if skills_match(repo_skill, target_skill):
                        overlap.add(target_skill)
            
            if overlap:
                quality = repo.quality_score or 50
                relevant_repos.append({
                    'id': repo.id,
                    'name': repo.name,
                    'overlap': list(overlap),
                    'quality': quality,
                    'stars': repo.stars or 0,
                    'relevance_score': len(overlap) * quality / 100,
                })
        
        if not relevant_repos:
            return {'score': 0.3, 'project_ids': []}
        
        # Sort by relevance (overlap count × quality)
        relevant_repos.sort(key=lambda r: r['relevance_score'], reverse=True)
        
        # Count-based score (more relevant projects = better, cap at 5)
        count_score = min(1.0, len(relevant_repos) / 5)
        
        # Average quality of top 5 relevant repos
        top_repos = relevant_repos[:5]
        avg_quality = sum(r['quality'] for r in top_repos) / len(top_repos) / 100
        
        # Skill coverage score (how many target skills are demonstrated)
        demonstrated_skills = set()
        for repo in relevant_repos:
            demonstrated_skills.update(repo['overlap'])
        coverage_score = len(demonstrated_skills) / len(target_skills) if target_skills else 0
        
        # Combined score: 40% count, 30% quality, 30% coverage
        score = (count_score * 0.4) + (avg_quality * 0.3) + (coverage_score * 0.3)
        
        return {
            'score': min(1.0, score),
            'project_ids': [r['id'] for r in top_repos],
        }

    def _calculate_salary_fit(self, developer: Developer, job: Job) -> Dict[str, Any]:
        """
        Calculate salary expectation alignment.
        
        Returns dict with score (0-1) and reason.
        """
        dev_min = developer.expected_salary_min
        dev_max = developer.expected_salary_max
        job_min = job.salary_min
        job_max = job.salary_max
        
        # If no salary info on either side, assume neutral
        if not (job_min or job_max):
            return {'score': 0.7, 'reason': 'Salary not specified'}
        
        if not (dev_min or dev_max):
            return {'score': 0.7, 'reason': 'Salary expectations not set'}
        
        # Currency mismatch - assume roughly equivalent for now
        # TODO: Add currency conversion
        
        # Calculate overlap
        dev_min = dev_min or 0
        dev_max = dev_max or dev_min * 1.5 or 999999
        job_min = job_min or 0
        job_max = job_max or job_min * 1.5 or 999999
        
        # Check for overlap
        if dev_min > job_max:
            # Developer expects more than job offers
            gap_percent = (dev_min - job_max) / job_max * 100 if job_max else 100
            if gap_percent <= 10:
                return {'score': 0.6, 'reason': 'Slightly below expectations'}
            elif gap_percent <= 25:
                return {'score': 0.4, 'reason': 'Below salary expectations'}
            else:
                return {'score': 0.2, 'reason': 'Significantly below expectations'}
        
        elif job_min > dev_max:
            # Job pays more than developer expects - great!
            return {'score': 1.0, 'reason': 'Above salary expectations'}
        
        else:
            # Ranges overlap
            overlap_min = max(dev_min, job_min)
            overlap_max = min(dev_max, job_max)
            dev_range = dev_max - dev_min
            job_range = job_max - job_min
            overlap = overlap_max - overlap_min
            
            # Score based on overlap percentage
            if dev_range > 0:
                overlap_percent = overlap / dev_range
                if overlap_percent >= 0.8:
                    return {'score': 1.0, 'reason': 'Salary expectations align'}
                elif overlap_percent >= 0.5:
                    return {'score': 0.85, 'reason': 'Salary ranges overlap'}
                else:
                    return {'score': 0.7, 'reason': 'Partial salary overlap'}
            
            return {'score': 0.8, 'reason': 'Salary ranges compatible'}


def calculate_and_save_match(developer: Developer, job: Job) -> Optional[Match]:
    """
    Calculate match and save to database if score >= threshold.
    
    Returns Match instance if created/updated, None if below threshold.
    """
    algorithm = MatchingAlgorithm()
    result = algorithm.calculate_match(developer, job)
    
    if result['match_score'] < algorithm.MIN_MATCH_THRESHOLD:
        # Remove existing match if score dropped below threshold
        Match.objects.filter(developer=developer, job=job).delete()
        return None
    
    match, created = Match.objects.update_or_create(
        developer=developer,
        job=job,
        defaults={
            'match_score': result['match_score'],
            'skill_overlap_score': result['skill_overlap_score'],
            'experience_score': result['experience_score'],
            'location_score': result.get('location_score', 0),
            'project_relevance_score': result['project_relevance_score'],
            'salary_score': result.get('salary_score', 0),
            'matching_skills': result['matching_skills'],
            'missing_skills': result['missing_skills'],
            'relevant_project_ids': result['relevant_project_ids'],
        }
    )
    
    # Generate AI explanation for new high-quality matches
    if created and result['match_score'] >= algorithm.HIGH_MATCH_THRESHOLD:
        try:
            from apps.ai.tasks import generate_match_explanation
            generate_match_explanation.delay(match.id)
        except Exception as e:
            logger.warning(f"Could not queue AI explanation for match {match.id}: {e}")
    
    return match
