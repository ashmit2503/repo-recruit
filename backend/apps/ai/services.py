"""
OpenAI GPT-4 integration for RepoRecruit.
Provides AI-powered summaries and explanations.
"""

import logging
from typing import Dict, List, Optional

from django.conf import settings
from openai import OpenAI

logger = logging.getLogger(__name__)


class AIService:
    """Service for generating AI content using OpenAI GPT-4."""

    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = "gpt-4-turbo-preview"

    def generate_repository_summary(
        self,
        repo_name: str,
        description: str,
        languages: Dict[str, int],
        readme_content: Optional[str] = None,
        topics: List[str] = None
    ) -> str:
        """
        Generate a professional summary of a repository.
        
        Args:
            repo_name: Repository name
            description: Repository description
            languages: Dict of language -> bytes
            readme_content: First 2000 chars of README
            topics: List of repository topics
            
        Returns:
            AI-generated summary (2-3 sentences)
        """
        if not settings.OPENAI_API_KEY:
            return self._fallback_summary(repo_name, description, languages)

        # Prepare language info
        total_bytes = sum(languages.values()) if languages else 1
        lang_list = [
            f"{lang} ({round(bytes/total_bytes*100)}%)"
            for lang, bytes in sorted(languages.items(), key=lambda x: x[1], reverse=True)[:3]
        ]

        prompt = f"""Analyze this GitHub repository and write a concise 2-3 sentence professional summary highlighting its purpose and key technologies.

Repository: {repo_name}
Description: {description or 'No description provided'}
Main Languages: {', '.join(lang_list) if lang_list else 'Unknown'}
Topics: {', '.join(topics or [])}

README excerpt:
{(readme_content or 'No README')[:1500]}

Write a professional summary that a recruiter would find useful. Focus on what the project does and what skills it demonstrates. Keep it under 100 words."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a technical recruiter analyzing developer portfolios."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=150,
                temperature=0.7
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return self._fallback_summary(repo_name, description, languages)

    def _fallback_summary(
        self, 
        repo_name: str, 
        description: str, 
        languages: Dict[str, int]
    ) -> str:
        """Generate a basic summary without AI."""
        lang_names = list(languages.keys())[:3] if languages else []
        lang_str = ", ".join(lang_names) if lang_names else "various technologies"
        
        if description:
            return f"{description}. Built using {lang_str}."
        return f"A project demonstrating proficiency in {lang_str}."

    def generate_match_explanation(
        self,
        developer_skills: List[str],
        job_title: str,
        required_skills: List[str],
        matching_skills: List[str],
        missing_skills: List[str],
        match_score: int,
        experience_level: str,
        job_experience: str
    ) -> str:
        """
        Generate an explanation of why a developer matches a job.
        
        Returns:
            AI-generated explanation (3-4 sentences)
        """
        if not settings.OPENAI_API_KEY:
            return self._fallback_match_explanation(
                matching_skills, missing_skills, match_score
            )

        prompt = f"""Explain why this developer is a {match_score}% match for this job. Write 2-3 sentences highlighting strengths and any gaps.

Job: {job_title}
Required Experience: {job_experience}
Required Skills: {', '.join(required_skills)}

Developer:
Experience Level: {experience_level}
Skills: {', '.join(developer_skills[:10])}
Matching Skills: {', '.join(matching_skills)}
Missing Skills: {', '.join(missing_skills) if missing_skills else 'None'}

Write a brief, professional explanation of the match. Be encouraging but honest about any skill gaps."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a career advisor helping match developers with jobs."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=150,
                temperature=0.7
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"OpenAI API error for match explanation: {e}")
            return self._fallback_match_explanation(
                matching_skills, missing_skills, match_score
            )

    def _fallback_match_explanation(
        self,
        matching_skills: List[str],
        missing_skills: List[str],
        match_score: int
    ) -> str:
        """Generate a basic match explanation without AI."""
        if match_score >= 80:
            quality = "excellent"
        elif match_score >= 60:
            quality = "good"
        else:
            quality = "potential"

        explanation = f"This is a {quality} match. "
        
        if matching_skills:
            explanation += f"Key matching skills include {', '.join(matching_skills[:3])}. "
        
        if missing_skills:
            explanation += f"Consider developing skills in {', '.join(missing_skills[:2])} to strengthen this match."
        
        return explanation

    def generate_developer_profile_summary(
        self,
        github_username: str,
        total_repos: int,
        total_stars: int,
        primary_languages: List[Dict],
        top_skills: List[str],
        experience_level: str,
        specialization: str,
        overall_score: int
    ) -> str:
        """
        Generate a professional summary of a developer's profile.
        
        Returns:
            AI-generated profile summary
        """
        if not settings.OPENAI_API_KEY:
            return self._fallback_profile_summary(
                primary_languages, experience_level, specialization
            )

        lang_names = [l['name'] for l in primary_languages[:5]] if primary_languages else []
        
        prompt = f"""Write a professional 3-4 sentence profile summary for this developer.

GitHub: @{github_username}
Repositories: {total_repos}
Total Stars: {total_stars}
Experience Level: {experience_level}
Specialization: {specialization}
Overall Score: {overall_score}/100
Main Languages: {', '.join(lang_names)}
Top Skills: {', '.join(top_skills[:8])}

Write an engaging summary that highlights their strengths for potential employers. Focus on their expertise and experience level."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are writing professional developer profiles for a job platform."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=200,
                temperature=0.7
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"OpenAI API error for profile summary: {e}")
            return self._fallback_profile_summary(
                primary_languages, experience_level, specialization
            )

    def _fallback_profile_summary(
        self,
        primary_languages: List[Dict],
        experience_level: str,
        specialization: str
    ) -> str:
        """Generate basic profile summary without AI."""
        lang_names = [l['name'] for l in primary_languages[:3]] if primary_languages else ['various technologies']
        
        spec_map = {
            'frontend': 'frontend development',
            'backend': 'backend development',
            'fullstack': 'full-stack development',
            'mobile': 'mobile development',
            'ml': 'machine learning and data science',
        }
        
        spec_text = spec_map.get(specialization, 'software development')
        
        return f"A {experience_level}-level developer specializing in {spec_text}. Proficient in {', '.join(lang_names)}."


# Singleton instance
_ai_service = None


def get_ai_service() -> AIService:
    """Get or create the AI service singleton."""
    global _ai_service
    if _ai_service is None:
        _ai_service = AIService()
    return _ai_service
