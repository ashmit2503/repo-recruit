"""
Services for skill extraction and management.
Implements the RepoRecruit specification for skill detection and proficiency calculation.
"""

import logging
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Set

from django.utils import timezone

from apps.repositories.models import Repository
from apps.users.models import Developer

from .models import Skill, SkillDefinition

logger = logging.getLogger(__name__)

# ============================================================================
# KNOWN FRAMEWORKS/LIBRARIES MAPPING
# Maps dependency names to (display_name, skill_type)
# ============================================================================

DEPENDENCY_PATTERNS = {
    # === Python Frameworks ===
    'django': ('Django', 'framework'),
    'flask': ('Flask', 'framework'),
    'fastapi': ('FastAPI', 'framework'),
    'tornado': ('Tornado', 'framework'),
    'pyramid': ('Pyramid', 'framework'),
    'aiohttp': ('aiohttp', 'framework'),
    'starlette': ('Starlette', 'framework'),
    
    # === Python ML/Data Science ===
    'tensorflow': ('TensorFlow', 'framework'),
    'pytorch': ('PyTorch', 'framework'),
    'torch': ('PyTorch', 'framework'),
    'scikit-learn': ('scikit-learn', 'framework'),
    'sklearn': ('scikit-learn', 'framework'),
    'pandas': ('Pandas', 'framework'),
    'numpy': ('NumPy', 'framework'),
    'keras': ('Keras', 'framework'),
    'xgboost': ('XGBoost', 'framework'),
    'lightgbm': ('LightGBM', 'framework'),
    'huggingface': ('Hugging Face', 'framework'),
    'transformers': ('Hugging Face', 'framework'),
    'scipy': ('SciPy', 'framework'),
    'matplotlib': ('Matplotlib', 'tool'),
    'seaborn': ('Seaborn', 'tool'),
    'plotly': ('Plotly', 'tool'),
    
    # === Python Tools ===
    'celery': ('Celery', 'tool'),
    'sqlalchemy': ('SQLAlchemy', 'framework'),
    'alembic': ('Alembic', 'tool'),
    'pytest': ('pytest', 'tool'),
    'pydantic': ('Pydantic', 'framework'),
    
    # === JavaScript/TypeScript Frameworks ===
    'react': ('React', 'framework'),
    'react-dom': ('React', 'framework'),
    'vue': ('Vue.js', 'framework'),
    'angular': ('Angular', 'framework'),
    '@angular/core': ('Angular', 'framework'),
    'next': ('Next.js', 'framework'),
    'nextjs': ('Next.js', 'framework'),
    'express': ('Express.js', 'framework'),
    'nestjs': ('NestJS', 'framework'),
    '@nestjs/core': ('NestJS', 'framework'),
    'svelte': ('Svelte', 'framework'),
    'gatsby': ('Gatsby', 'framework'),
    'nuxt': ('Nuxt.js', 'framework'),
    'remix': ('Remix', 'framework'),
    'astro': ('Astro', 'framework'),
    'solid-js': ('SolidJS', 'framework'),
    'electron': ('Electron', 'framework'),
    
    # === JavaScript Tools ===
    'jest': ('Jest', 'tool'),
    'mocha': ('Mocha', 'tool'),
    'cypress': ('Cypress', 'tool'),
    'playwright': ('Playwright', 'tool'),
    'webpack': ('Webpack', 'tool'),
    'vite': ('Vite', 'tool'),
    'esbuild': ('esbuild', 'tool'),
    'rollup': ('Rollup', 'tool'),
    'storybook': ('Storybook', 'tool'),
    
    # === CSS/UI Frameworks ===
    'tailwindcss': ('Tailwind CSS', 'framework'),
    'styled-components': ('styled-components', 'framework'),
    'emotion': ('Emotion', 'framework'),
    'bootstrap': ('Bootstrap', 'framework'),
    'material-ui': ('Material-UI', 'framework'),
    '@mui/material': ('Material-UI', 'framework'),
    'chakra-ui': ('Chakra UI', 'framework'),
    'ant-design': ('Ant Design', 'framework'),
    'antd': ('Ant Design', 'framework'),
    
    # === Mobile Frameworks ===
    'react-native': ('React Native', 'framework'),
    'flutter': ('Flutter', 'framework'),
    'ionic': ('Ionic', 'framework'),
    'expo': ('Expo', 'framework'),
    
    # === Databases ===
    'psycopg2': ('PostgreSQL', 'database'),
    'psycopg': ('PostgreSQL', 'database'),
    'asyncpg': ('PostgreSQL', 'database'),
    'pymongo': ('MongoDB', 'database'),
    'motor': ('MongoDB', 'database'),
    'redis': ('Redis', 'database'),
    'mysql': ('MySQL', 'database'),
    'mysql-connector': ('MySQL', 'database'),
    'sqlite3': ('SQLite', 'database'),
    'mongoose': ('MongoDB', 'database'),
    'pg': ('PostgreSQL', 'database'),
    'sequelize': ('Sequelize', 'framework'),
    'prisma': ('Prisma', 'framework'),
    'typeorm': ('TypeORM', 'framework'),
    'drizzle': ('Drizzle', 'framework'),
    'elasticsearch': ('Elasticsearch', 'database'),
    'cassandra': ('Cassandra', 'database'),
    'dynamodb': ('DynamoDB', 'database'),
    
    # === Cloud Platforms ===
    'boto3': ('AWS', 'cloud'),
    'aws-sdk': ('AWS', 'cloud'),
    '@aws-sdk': ('AWS', 'cloud'),
    '@google-cloud': ('Google Cloud', 'cloud'),
    'google-cloud': ('Google Cloud', 'cloud'),
    'azure': ('Azure', 'cloud'),
    '@azure': ('Azure', 'cloud'),
    'firebase': ('Firebase', 'cloud'),
    'supabase': ('Supabase', 'cloud'),
    
    # === DevOps/Infrastructure Tools ===
    'docker': ('Docker', 'tool'),
    'kubernetes': ('Kubernetes', 'tool'),
    'k8s': ('Kubernetes', 'tool'),
    'terraform': ('Terraform', 'tool'),
    'ansible': ('Ansible', 'tool'),
    'pulumi': ('Pulumi', 'tool'),
    
    # === API/Messaging Tools ===
    'graphql': ('GraphQL', 'tool'),
    'apollo': ('Apollo GraphQL', 'tool'),
    '@apollo/client': ('Apollo GraphQL', 'tool'),
    'grpc': ('gRPC', 'tool'),
    'rabbitmq': ('RabbitMQ', 'tool'),
    'kafka': ('Kafka', 'tool'),
    'socket.io': ('Socket.IO', 'tool'),
}

# Language standardization
LANGUAGE_STANDARDIZATION = {
    'javascript': 'JavaScript',
    'typescript': 'TypeScript',
    'python': 'Python',
    'java': 'Java',
    'go': 'Go',
    'golang': 'Go',
    'rust': 'Rust',
    'ruby': 'Ruby',
    'php': 'PHP',
    'c#': 'C#',
    'csharp': 'C#',
    'c++': 'C++',
    'cpp': 'C++',
    'c': 'C',
    'swift': 'Swift',
    'kotlin': 'Kotlin',
    'dart': 'Dart',
    'scala': 'Scala',
    'r': 'R',
    'shell': 'Shell',
    'bash': 'Shell',
    'html': 'HTML',
    'css': 'CSS',
    'sql': 'SQL',
    'objective-c': 'Objective-C',
    'vue': 'Vue',
    'hcl': 'HCL',
    'dockerfile': 'Docker',
}


def extract_skills_from_repositories(developer: Developer) -> List[Skill]:
    """
    Extract skills from all analyzed repositories for a developer.
    Only considers non-filtered repositories for skill extraction.
    
    Args:
        developer: Developer instance
        
    Returns:
        List of created/updated Skill instances
    """
    logger.info(f"Extracting skills for developer {developer.id}")
    
    # Only include non-filtered, analyzed repositories
    repos = Repository.objects.filter(
        developer=developer,
        analyzed_at__isnull=False,
        is_filtered_out=False  # Exclude filtered repositories
    )
    
    if not repos.exists():
        return []
    
    # Aggregate skill data
    skill_data: Dict[str, Dict[str, Any]] = {}
    
    for repo in repos:
        # Extract language skills
        for lang, bytes_count in repo.languages.items():
            normalized = lang.lower()
            standardized = LANGUAGE_STANDARDIZATION.get(normalized, lang)
            normalized_key = standardized.lower()
            
            if normalized_key not in skill_data:
                skill_data[normalized_key] = {
                    'name': standardized,
                    'type': 'language',
                    'project_count': 0,
                    'total_bytes': 0,
                    'first_used': repo.created_at,
                    'last_used': repo.pushed_at or repo.updated_at,
                    'quality_scores': [],
                }
            
            data = skill_data[normalized_key]
            data['project_count'] += 1
            data['total_bytes'] += bytes_count
            data['first_used'] = min(data['first_used'], repo.created_at)
            if repo.pushed_at:
                data['last_used'] = max(data['last_used'], repo.pushed_at)
            data['quality_scores'].append(repo.quality_score)
        
        # Extract framework/library skills from topics
        for topic in repo.topics:
            topic_lower = topic.lower().replace('-', '').replace('_', '')
            
            # Check against known patterns
            for pattern, (name, skill_type) in DEPENDENCY_PATTERNS.items():
                if pattern.replace('-', '').replace('_', '') in topic_lower or topic_lower in pattern:
                    normalized_key = name.lower()
                    
                    if normalized_key not in skill_data:
                        skill_data[normalized_key] = {
                            'name': name,
                            'type': skill_type,
                            'project_count': 0,
                            'total_bytes': 0,
                            'first_used': repo.created_at,
                            'last_used': repo.pushed_at or repo.updated_at,
                            'quality_scores': [],
                        }
                    
                    data = skill_data[normalized_key]
                    data['project_count'] += 1
                    if repo.pushed_at:
                        data['last_used'] = max(data['last_used'], repo.pushed_at)
                    data['quality_scores'].append(repo.quality_score)
                    break
    
    # Calculate proficiency and create/update skills
    created_skills = []
    
    for normalized_name, data in skill_data.items():
        proficiency = _calculate_proficiency(data)
        
        skill, created = Skill.objects.update_or_create(
            developer=developer,
            normalized_name=normalized_name,
            defaults={
                'name': data['name'],
                'skill_type': data['type'],
                'proficiency': proficiency,
                'project_count': data['project_count'],
                'total_bytes': data['total_bytes'],
                'first_used': data['first_used'],
                'last_used': data['last_used'],
                'is_verified': True,
            }
        )
        created_skills.append(skill)
    
    logger.info(f"Extracted {len(created_skills)} skills for developer {developer.id}")
    return created_skills


def _calculate_proficiency(data: Dict[str, Any]) -> int:
    """
    Calculate skill proficiency (0-100) according to RepoRecruit specification.
    
    4-Factor Scoring:
    - Base Score (0-40 points): Number of repositories using this skill
      * 1 repo: 10 points
      * 2 repos: 20 points
      * 3 repos: 30 points
      * 4+ repos: 40 points
    
    - Code Volume Score (0-30 points): Total bytes written
      * Under 10,000 bytes: 5 points
      * 10,000-50,000 bytes: 15 points
      * 50,000-100,000 bytes: 25 points
      * Over 100,000 bytes: 30 points
    
    - Recency Score (0-20 points): Most recent usage
      * Within last 3 months: 20 points
      * Within last 6 months: 15 points
      * Within last year: 10 points
      * Over a year ago: 5 points
    
    - Quality Bonus (0-10 points): Average quality of repos using skill
      * Average quality 80-100: 10 points
      * Average quality 60-79: 7 points
      * Average quality 40-59: 4 points
      * Below 40: 0 points
    """
    # === Base Score (0-40) based on project count ===
    project_count = data['project_count']
    if project_count >= 4:
        base_score = 40
    elif project_count == 3:
        base_score = 30
    elif project_count == 2:
        base_score = 20
    else:
        base_score = 10
    
    # === Code Volume Score (0-30) for languages ===
    total_bytes = data['total_bytes']
    if total_bytes >= 100000:
        volume_score = 30
    elif total_bytes >= 50000:
        volume_score = 25
    elif total_bytes >= 10000:
        volume_score = 15
    elif total_bytes > 0:
        volume_score = 5
    else:
        # For non-language skills (frameworks, tools), give base volume score
        volume_score = 15
    
    # === Recency Score (0-20) ===
    last_used = data['last_used']
    if last_used:
        days_ago = (timezone.now() - last_used).days
        if days_ago <= 90:  # Within 3 months
            recency_score = 20
        elif days_ago <= 180:  # Within 6 months
            recency_score = 15
        elif days_ago <= 365:  # Within 1 year
            recency_score = 10
        else:
            recency_score = 5
    else:
        recency_score = 5
    
    # === Quality Bonus (0-10) ===
    quality_scores = data['quality_scores']
    if quality_scores:
        avg_quality = sum(quality_scores) / len(quality_scores)
        if avg_quality >= 80:
            quality_bonus = 10
        elif avg_quality >= 60:
            quality_bonus = 7
        elif avg_quality >= 40:
            quality_bonus = 4
        else:
            quality_bonus = 0
    else:
        quality_bonus = 0
    
    # Total capped at 100
    return min(100, base_score + volume_score + recency_score + quality_bonus)


def get_popular_skills(limit: int = 50) -> List[Dict[str, Any]]:
    """
    Get the most popular skills across all developers.
    """
    from django.db.models import Count, Avg
    
    skills = Skill.objects.values('normalized_name', 'name', 'skill_type').annotate(
        developer_count=Count('developer', distinct=True),
        avg_proficiency=Avg('proficiency')
    ).order_by('-developer_count')[:limit]
    
    return list(skills)


def search_skills(query: str, limit: int = 20) -> List[Dict[str, str]]:
    """
    Search skills for autocomplete.
    """
    # First check skill definitions
    definitions = SkillDefinition.objects.filter(
        normalized_name__icontains=query.lower()
    ).order_by('-usage_count')[:limit]
    
    if definitions.exists():
        return [{'name': d.name, 'type': d.skill_type} for d in definitions]
    
    # Fallback to actual skills
    skills = Skill.objects.filter(
        normalized_name__icontains=query.lower()
    ).values('name', 'skill_type').distinct()[:limit]
    
    return list(skills)
