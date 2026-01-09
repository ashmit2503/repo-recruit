"""
Repository analysis logic.
Calculates quality scores based on the RepoRecruit Profile Analysis Methodology.

Scoring Rubric:
- Documentation: 30 points max
- Testing & QA: 25 points max
- Activity & Maintenance: 20 points max
- Community & Impact: 15 points max
- Code Organization: 10 points max

Total: 100 points maximum
"""

import logging
import math
import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from django.utils import timezone

logger = logging.getLogger(__name__)


# ============================================================================
# REPOSITORY FILTERING CONSTANTS
# ============================================================================

# Minimum size to be considered (100 bytes)
MIN_REPO_SIZE_BYTES = 100

# Keywords that indicate learning/tutorial repos
LEARNING_KEYWORDS = [
    'learning', 'tutorial', 'course', 'bootcamp', 'practice', 
    'exercise', 'homework', 'assignment', 'lesson', 'study',
    'udemy', 'coursera', 'freecodecamp', 'codecademy', 'udacity'
]

# Auto-generated repo patterns
AUTO_GENERATED_PATTERNS = [
    r'.*\.github\.io$',  # GitHub pages
    r'^\..*',  # Hidden repos starting with dot
]

# Years to consider archived repos outdated
ARCHIVED_STALE_YEARS = 3


# ============================================================================
# RECOGNIZED LICENSES FOR BONUS SCORING
# ============================================================================

RECOGNIZED_LICENSES = [
    'mit', 'apache-2.0', 'apache', 'gpl-3.0', 'gpl-2.0', 'gpl',
    'bsd-3-clause', 'bsd-2-clause', 'bsd', 'isc', 'mpl-2.0',
    'lgpl-3.0', 'lgpl-2.1', 'unlicense', 'cc0-1.0', 'artistic-2.0'
]


# ============================================================================
# REPOSITORY ANALYZER CLASS
# ============================================================================

class RepositoryAnalyzer:
    """
    Analyzes a repository and calculates quality scores according to
    the RepoRecruit Profile Analysis Methodology specification.
    
    All scores are calculated to be objective and reproducible.
    """

    def __init__(self, github_client, repo_data: Dict[str, Any], developer_username: str = None):
        """
        Initialize analyzer with GitHub client and repository data.
        
        Args:
            github_client: GitHubClient instance
            repo_data: Repository data dictionary from GitHub API
            developer_username: GitHub username of the developer (for contribution stats)
        """
        self.client = github_client
        self.repo = repo_data
        self.full_name = repo_data['full_name']
        self.developer_username = developer_username
        
        # Cached data
        self._readme = None
        self._languages = None
        self._contents = None
        self._commits = None
        self._contributor_stats = None
        self._repo_stats = None
        
        # Analysis results cache
        self._analysis_cache = {}

    # ========================================================================
    # REPOSITORY FILTERING
    # ========================================================================

    def should_filter(self) -> Tuple[bool, str]:
        """
        Determine if this repository should be filtered out of analysis.
        
        Returns:
            Tuple of (should_filter: bool, reason: str)
        """
        # Filter: Trivial size (< 100 bytes)
        size_kb = self.repo.get('size', 0)
        if size_kb * 1024 < MIN_REPO_SIZE_BYTES:
            return True, 'trivial_size'
        
        # Filter: Archived and older than 3 years
        if self.repo.get('archived', False):
            updated_at = self.repo.get('updated_at')
            if updated_at:
                if isinstance(updated_at, str):
                    updated_at = datetime.fromisoformat(updated_at.replace('Z', '+00:00'))
                years_old = (timezone.now() - updated_at).days / 365
                if years_old > ARCHIVED_STALE_YEARS:
                    return True, 'archived_old'
        
        # Filter: Learning/tutorial repos
        description = (self.repo.get('description') or '').lower()
        name = self.repo.get('name', '').lower()
        topics = [t.lower() for t in self.repo.get('topics', [])]
        
        combined_text = f"{description} {name} {' '.join(topics)}"
        if any(kw in combined_text for kw in LEARNING_KEYWORDS):
            return True, 'learning_project'
        
        # Filter: Auto-generated repos
        for pattern in AUTO_GENERATED_PATTERNS:
            if re.match(pattern, name):
                return True, 'auto_generated'
        
        return False, ''

    # ========================================================================
    # MAIN ANALYSIS METHOD
    # ========================================================================

    def analyze(self) -> Dict[str, Any]:
        """
        Perform full repository analysis.
        
        Returns:
            Dictionary with all analysis results including:
            - All score categories
            - Content detection flags
            - Quality indicators
            - Filtering status
        """
        logger.info(f"Analyzing repository: {self.full_name}")
        
        # Check if should be filtered
        should_filter, filter_reason = self.should_filter()
        
        # Fetch additional data from GitHub API
        self._fetch_additional_data()
        
        # Check for README-only repo (no actual code)
        if self._is_readme_only():
            should_filter = True
            filter_reason = 'readme_only'
        
        # Calculate all scores
        doc_result = self._analyze_documentation()
        test_result = self._analyze_testing()
        activity_result = self._analyze_activity()
        social_result = self._analyze_social()
        structure_result = self._analyze_structure()
        
        # Total quality score (capped at 100)
        quality_score = min(100, (
            doc_result['score'] +
            test_result['score'] +
            activity_result['score'] +
            social_result['score'] +
            structure_result['score']
        ))
        # Get contribution stats (default to empty dict if not available)
        contrib_stats = self._contributor_stats or {}
        repo_stats = self._repo_stats or {}
        
        return {
            # Filtering
            'is_filtered_out': should_filter,
            'filter_reason': filter_reason,
            
            # Scores
            'documentation_score': doc_result['score'],
            'testing_score': test_result['score'],
            'activity_score': activity_result['score'],
            'social_score': social_result['score'],
            'structure_score': structure_result['score'],
            'quality_score': quality_score,
            
            # Documentation details
            'has_readme': self._readme is not None and len(self._readme or '') > 0,
            'readme_length': len(self._readme) if self._readme else 0,
            'readme_content_score': doc_result.get('readme_content_score', 0),
            'has_installation_docs': doc_result.get('has_installation_docs', False),
            'has_usage_examples': doc_result.get('has_usage_examples', False),
            'has_api_docs': doc_result.get('has_api_docs', False),
            'has_screenshots': doc_result.get('has_screenshots', False),
            'has_badges': doc_result.get('has_badges', False),
            'has_docs': self._has_docs_folder(),
            'has_wiki': self.repo.get('has_wiki', False),
            
            # Testing details
            'has_tests': test_result.get('has_tests', False),
            'test_file_count': test_result.get('test_file_count', 0),
            'has_test_config': test_result.get('has_test_config', False),
            'has_coverage_config': test_result.get('has_coverage_config', False),
            'has_ci': test_result.get('has_ci', False),
            'ci_tools': test_result.get('ci_tools', []),
            
            # Code quality tools
            'has_linter_config': test_result.get('has_linter_config', False),
            'has_formatter_config': test_result.get('has_formatter_config', False),
            'has_type_checking': test_result.get('has_type_checking', False),
            
            # Structure details
            'has_license': structure_result.get('has_license', False),
            'has_proper_structure': structure_result.get('has_proper_structure', False),
            'branch_count': repo_stats.get('branch_count', structure_result.get('branch_count', 1)),
            'commit_message_quality_score': structure_result.get('commit_message_quality', 0),
            
            # Languages
            'languages': self._languages or {},
            'primary_language': self.repo.get('language'),
            'topics': self.repo.get('topics', []),
            
            # Contribution metrics (from GitHub API)
            'total_commits': contrib_stats.get('total_commits', 0),
            'developer_commits': contrib_stats.get('developer_commits', 0),
            'ownership_percentage': contrib_stats.get('ownership_percentage', 0.0),
            'ownership_level': contrib_stats.get('ownership_level', 'unknown'),
            'contributor_count': contrib_stats.get('contributor_count', 0),
            
            # Repository stats (from GitHub API)
            'total_prs': repo_stats.get('total_prs', 0),
            'merged_prs': repo_stats.get('merged_prs', 0),
            'total_issues': repo_stats.get('total_issues', 0),
            'closed_issues': repo_stats.get('closed_issues', 0),
        }

    def _fetch_additional_data(self):
        """Fetch README, languages, contents, and contribution stats from GitHub API."""
        try:
            self._readme = self.client.get_repository_readme(self.full_name)
        except Exception as e:
            logger.debug(f"Could not fetch README for {self.full_name}: {e}")
            self._readme = None

        try:
            self._languages = self.client.get_repository_languages(self.full_name)
        except Exception as e:
            logger.debug(f"Could not fetch languages for {self.full_name}: {e}")
            self._languages = {}

        try:
            self._contents = self.client.get_repository_contents(self.full_name)
        except Exception as e:
            logger.debug(f"Could not fetch contents for {self.full_name}: {e}")
            self._contents = []

        # Fetch contribution stats if developer username is provided
        if self.developer_username:
            try:
                self._contributor_stats = self.client.get_contributor_stats(
                    self.full_name, self.developer_username
                )
            except Exception as e:
                logger.debug(f"Could not fetch contributor stats for {self.full_name}: {e}")
                self._contributor_stats = None

            try:
                self._repo_stats = self.client.get_repository_stats(self.full_name)
            except Exception as e:
                logger.debug(f"Could not fetch repo stats for {self.full_name}: {e}")
                self._repo_stats = None

    def _is_readme_only(self) -> bool:
        """Check if repo contains only README with no actual code."""
        if not self._contents:
            return True
        
        # Filter out non-code files
        code_extensions = {
            '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.c', '.cpp', '.h',
            '.cs', '.go', '.rb', '.php', '.swift', '.kt', '.rs', '.scala',
            '.vue', '.svelte', '.dart', '.r', '.m', '.mm', '.sh', '.bash'
        }
        
        for item in self._contents:
            if item['type'] == 'dir':
                # Has subdirectories, likely has code
                name = item['name'].lower()
                if name not in {'.github', '.git', 'docs', 'documentation'}:
                    return False
            elif item['type'] == 'file':
                name = item['name'].lower()
                # Check if it's a code file
                for ext in code_extensions:
                    if name.endswith(ext):
                        return False
        
        return True

    # ========================================================================
    # DOCUMENTATION SCORING (30 points max)
    # ========================================================================

    def _analyze_documentation(self) -> Dict[str, Any]:
        """
        Analyze documentation quality.
        
        Scoring Rubric:
        - README Presence & Quality: up to 20 points
          * No README: 0 points
          * Under 200 chars: 5 points
          * 200-500 chars: 10 points
          * 500-1500 chars: 15 points
          * Over 1500 chars: 20 points
        
        - README Content Quality (bonus, up to 10):
          * Installation/Setup: +2
          * Usage examples with code: +2
          * Features list: +1
          * API documentation: +2
          * Screenshots/GIFs: +1
          * Badges: +1
          * Contributing guidelines: +1
        
        - Additional docs folder: +5 (bonus)
        - Wiki pages: +3 (bonus)
        
        Total capped at 30 points.
        """
        result = {
            'score': 0,
            'readme_content_score': 0,
            'has_installation_docs': False,
            'has_usage_examples': False,
            'has_api_docs': False,
            'has_screenshots': False,
            'has_badges': False,
        }
        
        score = 0
        content_bonus = 0
        
        if self._readme:
            readme_len = len(self._readme)
            
            # README length-based scoring
            if readme_len == 0:
                score += 0
            elif readme_len < 200:
                score += 5
            elif readme_len < 500:
                score += 10
            elif readme_len < 1500:
                score += 15
            else:
                score += 20
            
            # Content quality analysis
            readme_lower = self._readme.lower()
            
            # Installation/Setup instructions (+2)
            if any(term in readme_lower for term in ['installation', 'setup', 'getting started', 'quick start', 'npm install', 'pip install']):
                content_bonus += 2
                result['has_installation_docs'] = True
            
            # Usage examples with code blocks (+2)
            code_blocks = len(re.findall(r'```', self._readme)) // 2
            if code_blocks > 0 and any(term in readme_lower for term in ['usage', 'example', 'how to use', 'sample']):
                content_bonus += 2
                result['has_usage_examples'] = True
            
            # Features/capabilities list (+1)
            if any(term in readme_lower for term in ['features', 'capabilities', 'what it does']):
                content_bonus += 1
            
            # API documentation (+2)
            if any(term in readme_lower for term in ['api', 'endpoint', 'documentation', 'methods', 'functions']):
                content_bonus += 2
                result['has_api_docs'] = True
            
            # Screenshots/GIFs (+1)
            images = len(re.findall(r'!\[.*?\]\(.*?\)', self._readme))
            if images > 0:
                content_bonus += 1
                result['has_screenshots'] = True
            
            # Badges (+1)
            badges = len(re.findall(r'\[!\[.*?\]\(.*?\)\]\(.*?\)', self._readme))
            if badges > 0:
                content_bonus += 1
                result['has_badges'] = True
            
            # Contributing guidelines (+1)
            if any(term in readme_lower for term in ['contributing', 'contribution', 'pull request']):
                content_bonus += 1
        
        # Additional documentation folder (+5 bonus)
        if self._has_docs_folder():
            score += 5
        
        # Wiki pages (+3 bonus)
        if self.repo.get('has_wiki', False):
            score += 3
        
        # Calculate final scores
        result['readme_content_score'] = min(10, content_bonus)
        score += result['readme_content_score']
        result['score'] = min(30, score)
        
        return result

    # ========================================================================
    # TESTING & QA SCORING (25 points max)
    # ========================================================================

    def _analyze_testing(self) -> Dict[str, Any]:
        """
        Analyze testing and quality assurance.
        
        Scoring Rubric:
        - Test Presence (15 points):
          * No test files: 0 points
          * 1-2 test files: 8 points
          * 3-5 test files: 12 points
          * 6+ test files or dedicated /tests folder: 15 points
        
        - Test Configuration (5 points):
          * Has test runner config: +3
          * Has coverage config: +2
        
        - CI/CD (10 points):
          * Has any CI config: +10
        
        - Code Quality Tools (5 points bonus):
          * Linter config: +2
          * Formatter config: +2
          * Type checking config: +1
        
        Total capped at 25 points.
        """
        result = {
            'score': 0,
            'has_tests': False,
            'test_file_count': 0,
            'has_test_config': False,
            'has_coverage_config': False,
            'has_ci': False,
            'ci_tools': [],
            'has_linter_config': False,
            'has_formatter_config': False,
            'has_type_checking': False,
        }
        
        if not self._contents:
            return result
        
        score = 0
        folder_names = {c['name'].lower() for c in self._contents if c['type'] == 'dir'}
        file_names = {c['name'].lower() for c in self._contents if c['type'] == 'file'}
        
        # === Test Presence (15 points) ===
        test_folders = {'test', 'tests', '__tests__', 'spec', 'specs'}
        has_test_folder = bool(test_folders & folder_names)
        
        # Count test-related files in root
        test_file_patterns = [
            r'test_.*\.py$', r'.*_test\.py$',
            r'.*\.test\.(js|ts|jsx|tsx)$', r'.*\.spec\.(js|ts|jsx|tsx)$',
            r'.*Test\.java$', r'.*_test\.go$'
        ]
        test_file_count = 0
        for file_name in file_names:
            for pattern in test_file_patterns:
                if re.match(pattern, file_name, re.IGNORECASE):
                    test_file_count += 1
                    break
        
        # Add estimate for test folder (assume at least 3 files if folder exists)
        if has_test_folder:
            test_file_count = max(test_file_count, 6)  # Assume 6+ if dedicated folder
        
        result['test_file_count'] = test_file_count
        
        if test_file_count >= 6 or has_test_folder:
            score += 15
            result['has_tests'] = True
        elif test_file_count >= 3:
            score += 12
            result['has_tests'] = True
        elif test_file_count >= 1:
            score += 8
            result['has_tests'] = True
        
        # === Test Configuration (5 points) ===
        test_configs = {
            'pytest.ini', 'setup.cfg', 'pyproject.toml',  # Python
            'jest.config.js', 'jest.config.ts', 'jest.config.json',  # JavaScript
            '.mocharc.json', '.mocharc.js', 'karma.conf.js',
            'phpunit.xml', '.rspec', 'spec_helper.rb'  # PHP/Ruby
        }
        if test_configs & file_names:
            score += 3
            result['has_test_config'] = True
        
        # Coverage configs
        coverage_configs = {
            '.coveragerc', 'codecov.yml', '.codecov.yml',
            'coverage.config.js', 'nyc.config.js', '.nycrc'
        }
        if coverage_configs & file_names:
            score += 2
            result['has_coverage_config'] = True
        
        # === CI/CD (10 points) ===
        ci_tools = self._detect_ci_tools()
        if ci_tools:
            score += 10
            result['has_ci'] = True
            result['ci_tools'] = ci_tools
        
        # === Code Quality Tools (5 points bonus) ===
        # Linter configs (+2)
        linter_configs = {
            '.eslintrc', '.eslintrc.js', '.eslintrc.json', '.eslintrc.yml',
            '.flake8', '.pylintrc', 'pylintrc', '.rubocop.yml',
            '.golangci.yml', 'golangci.yml', '.stylelintrc'
        }
        if linter_configs & file_names:
            score += 2
            result['has_linter_config'] = True
        
        # Formatter configs (+2)
        formatter_configs = {
            '.prettierrc', '.prettierrc.js', '.prettierrc.json',
            '.black', 'pyproject.toml',  # black config in pyproject
            '.editorconfig', '.rustfmt.toml', '.clang-format'
        }
        if formatter_configs & file_names:
            score += 2
            result['has_formatter_config'] = True
        
        # Type checking configs (+1)
        type_configs = {
            'tsconfig.json', 'mypy.ini', '.mypy.ini',
            'pyrightconfig.json', 'jsconfig.json'
        }
        if type_configs & file_names:
            score += 1
            result['has_type_checking'] = True
        
        result['score'] = min(25, score)
        return result

    # ========================================================================
    # ACTIVITY & MAINTENANCE SCORING (20 points max)
    # ========================================================================

    def _analyze_activity(self) -> Dict[str, Any]:
        """
        Analyze repository activity and maintenance.
        
        Scoring Rubric:
        - Recent Activity (10 points):
          * Last commit within 30 days: 10 points
          * Last commit within 90 days: 7 points
          * Last commit within 180 days: 4 points
          * Last commit within 1 year: 2 points
          * Last commit over 1 year ago: 0 points
        
        - Commit Consistency (5 points):
          * Regular commits (at least monthly for past 6 months): 5 points
          * Sporadic commits: 3 points
          * Rare commits: 1 point
        
        - Development Maturity (5 points):
          * Project age over 1 year with consistent activity: 5 points
          * Project age 6-12 months with activity: 3 points
          * Project age under 6 months: 1 point
        """
        result = {'score': 0}
        score = 0
        
        now = timezone.now()
        
        # === Recent Activity (10 points) ===
        pushed_at = self.repo.get('pushed_at')
        if pushed_at:
            if isinstance(pushed_at, str):
                pushed_at = datetime.fromisoformat(pushed_at.replace('Z', '+00:00'))
            
            days_since_push = (now - pushed_at).days
            
            if days_since_push <= 30:
                score += 10
            elif days_since_push <= 90:
                score += 7
            elif days_since_push <= 180:
                score += 4
            elif days_since_push <= 365:
                score += 2
            # else: 0 points
        
        # === Development Maturity (5 points) ===
        created_at = self.repo.get('created_at')
        if created_at:
            if isinstance(created_at, str):
                created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
            
            age_days = (now - created_at).days
            
            # Maturity bonus (requires both age AND recent activity)
            if age_days >= 365:
                # Over 1 year - check for consistent activity
                if pushed_at and (now - pushed_at).days <= 180:
                    score += 5  # Old AND still active
                else:
                    score += 2  # Old but inactive
            elif age_days >= 180:
                score += 3  # 6-12 months
            else:
                score += 1  # Under 6 months
        
        # === Commit Consistency (5 points) ===
        # Use proxy: if pushed recently and project is old, likely consistent
        if pushed_at and created_at:
            age_days = (now - created_at).days
            days_since_push = (now - pushed_at).days
            
            if age_days >= 180 and days_since_push <= 90:
                score += 5  # Old project, recent activity = consistent
            elif age_days >= 90 and days_since_push <= 180:
                score += 3  # Some consistency
            else:
                score += 1  # Sporadic
        
        result['score'] = min(20, score)
        return result

    # ========================================================================
    # COMMUNITY & IMPACT SCORING (15 points max)
    # ========================================================================

    def _analyze_social(self) -> Dict[str, Any]:
        """
        Analyze community engagement and impact.
        
        Scoring Rubric:
        - Stars (Social Proof) - Logarithmic Scale:
          * 0 stars: 0 points
          * 1-5 stars: 2 points
          * 6-20 stars: 5 points
          * 21-50 stars: 8 points
          * 51-100 stars: 11 points
          * 101-500 stars: 13 points
          * 500+ stars: 15 points
        
        - Forks (Reusability bonus):
          * 0 forks: 0 points
          * 1-5 forks: +1 point
          * 6-20 forks: +2 points
          * 20+ forks: +3 points
        
        - Watchers (similar to forks): +1-3 points
        
        Total capped at 15 points.
        """
        result = {'score': 0}
        score = 0
        
        # === Stars (Logarithmic Scale) ===
        stars = self.repo.get('stargazers_count', 0)
        if stars >= 500:
            score += 15
        elif stars >= 101:
            score += 13
        elif stars >= 51:
            score += 11
        elif stars >= 21:
            score += 8
        elif stars >= 6:
            score += 5
        elif stars >= 1:
            score += 2
        
        # === Forks Bonus ===
        forks = self.repo.get('forks_count', 0)
        if forks >= 20:
            score += 3
        elif forks >= 6:
            score += 2
        elif forks >= 1:
            score += 1
        
        # === Watchers Bonus ===
        watchers = self.repo.get('watchers_count', 0)
        # Note: watchers_count often equals stars in GitHub API
        # Only add if significantly different from stars
        if watchers > stars * 1.2:  # 20% more watchers than stars
            if watchers >= 20:
                score += 3
            elif watchers >= 6:
                score += 2
            elif watchers >= 1:
                score += 1
        
        result['score'] = min(15, score)
        return result

    # ========================================================================
    # CODE ORGANIZATION & BEST PRACTICES (10 points max)
    # ========================================================================

    def _analyze_structure(self) -> Dict[str, Any]:
        """
        Analyze code organization and best practices.
        
        Scoring Rubric:
        - License (3 points):
          * Has recognized open-source license (MIT, Apache, GPL, etc.): 3 points
          * Has license but unclear/custom: 1 point
          * No license: 0 points
        
        - Project Structure (4 points):
          * Has clear directory organization (src/, lib/, bin/, etc.): 2 points
          * Has configuration files (package.json, setup.py, Makefile): 2 points
        
        - Version Control Practices (3 points):
          * Has .gitignore file: 1 point
          * Uses branches (branch count > 1): 1 point
          * Has meaningful commit messages: 1 point
        """
        result = {
            'score': 0,
            'has_license': False,
            'has_proper_structure': False,
            'branch_count': 1,
            'commit_message_quality': 0,
        }
        
        if not self._contents:
            return result
        
        score = 0
        folder_names = {c['name'].lower() for c in self._contents if c['type'] == 'dir'}
        file_names = {c['name'].lower() for c in self._contents if c['type'] == 'file'}
        
        # === License (3 points) ===
        license_info = self.repo.get('license')
        if license_info:
            result['has_license'] = True
            # Check if it's a recognized license
            license_key = ''
            if isinstance(license_info, dict):
                license_key = license_info.get('key', '').lower()
            elif isinstance(license_info, str):
                license_key = license_info.lower()
            
            if any(lic in license_key for lic in RECOGNIZED_LICENSES):
                score += 3  # Recognized license
            else:
                score += 1  # Has license but custom/unclear
        
        # === Project Structure (4 points) ===
        # Good directory organization (+2)
        good_folders = {'src', 'lib', 'bin', 'app', 'pkg', 'cmd', 'internal'}
        if good_folders & folder_names:
            score += 2
            result['has_proper_structure'] = True
        
        # Configuration files (+2)
        config_files = {
            'package.json', 'setup.py', 'setup.cfg', 'pyproject.toml',
            'makefile', 'cargo.toml', 'go.mod', 'gemfile', 'composer.json',
            'build.gradle', 'pom.xml', 'cmakelists.txt'
        }
        if config_files & file_names:
            score += 2
        
        # === Version Control Practices (3 points) ===
        # .gitignore (+1)
        if '.gitignore' in file_names:
            score += 1
        
        # Branch count (+1) - we'd need API call for this
        # For now, assume 1 if we can't check
        result['branch_count'] = 1  # Default
        
        # Commit message quality (+1) - would need commit analysis
        # Use proxy: if project is maintained and has good structure, 
        # likely has decent commits
        if result['has_proper_structure'] and result['has_license']:
            score += 1
            result['commit_message_quality'] = 70  # Assume decent
        
        result['score'] = min(10, score)
        return result

    # ========================================================================
    # HELPER METHODS
    # ========================================================================

    def _has_docs_folder(self) -> bool:
        """Check if repository has a docs folder."""
        if not self._contents:
            return False
        return any(
            c['name'].lower() in ('docs', 'documentation', 'doc') and c['type'] == 'dir'
            for c in self._contents
        )

    def _detect_ci_tools(self) -> List[str]:
        """Detect CI/CD tools in the repository."""
        if not self._contents:
            return []
        
        tools = []
        folder_names = {c['name'].lower() for c in self._contents if c['type'] == 'dir'}
        file_names = {c['name'].lower() for c in self._contents if c['type'] == 'file'}
        
        # GitHub Actions
        if '.github' in folder_names:
            tools.append('github_actions')
        
        # Travis CI
        if '.travis.yml' in file_names:
            tools.append('travis')
        
        # CircleCI
        if '.circleci' in folder_names:
            tools.append('circleci')
        
        # Jenkins
        if 'jenkinsfile' in file_names:
            tools.append('jenkins')
        
        # GitLab CI
        if '.gitlab-ci.yml' in file_names:
            tools.append('gitlab_ci')
        
        # Azure Pipelines
        if 'azure-pipelines.yml' in file_names:
            tools.append('azure')

        return tools


# ============================================================================
# ML FEATURE EXTRACTION
# ============================================================================

def extract_ml_features(repo) -> List[float]:
    """
    Extract features for ML quality prediction.
    
    Args:
        repo: Repository model instance
        
    Returns:
        List of 15 normalized features
    """
    from django.utils import timezone
    
    # Calculate days since last push
    if repo.pushed_at:
        days_since_push = (timezone.now() - repo.pushed_at).days
    else:
        days_since_push = 365  # Default to old
    
    # Calculate project age in days
    project_age = (timezone.now() - repo.created_at).days
    
    # Calculate language dominance
    if repo.languages:
        total_bytes = sum(repo.languages.values())
        max_bytes = max(repo.languages.values()) if repo.languages else 0
        lang_dominance = max_bytes / total_bytes if total_bytes > 0 else 0
    else:
        lang_dominance = 1.0
    
    features = [
        # 1. Size metric (normalized)
        min(1.0, repo.size_kb / 10000),
        
        # 2. Estimated LOC (normalized)
        min(1.0, repo.size_kb / 5000),
        
        # 3. README score (normalized)
        min(1.0, repo.readme_length / 3000) if repo.has_readme else 0.0,
        
        # 4. Has docs
        1.0 if repo.has_docs else 0.0,
        
        # 5. Has tests
        1.0 if repo.has_tests else 0.0,
        
        # 6. Has CI
        1.0 if repo.has_ci else 0.0,
        
        # 7. Commit recency
        max(0, 1.0 - days_since_push / 365),
        
        # 8. Project age (normalized to 3 years)
        min(1.0, project_age / 1095),
        
        # 9. Activity score proxy
        repo.activity_score / 20,
        
        # 10. Stars (log normalized)
        min(1.0, math.log(repo.stars + 1) / math.log(100)) if repo.stars >= 0 else 0.0,
        
        # 11. Forks (normalized)
        min(1.0, repo.forks / 50),
        
        # 12. Watchers (normalized)
        min(1.0, repo.watchers / 50),
        
        # 13. Number of languages
        min(1.0, len(repo.languages) / 5),
        
        # 14. Language dominance
        lang_dominance,
        
        # 15. Has license
        1.0 if repo.has_license else 0.0,
    ]
    
    return features
