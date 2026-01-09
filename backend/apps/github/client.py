"""
GitHub API client wrapper using PyGithub.
Provides methods for fetching user data and repositories.
"""

import logging
from typing import Any, Dict, List, Optional

from django.conf import settings
from github import Github, GithubException, RateLimitExceededException

from .utils import decrypt_token

logger = logging.getLogger(__name__)


class GitHubClient:
    """
    Wrapper around PyGithub for API interactions.
    Handles authentication, rate limiting, and error handling.
    """

    def __init__(self, access_token: str):
        """
        Initialize the GitHub client with an access token.
        
        Args:
            access_token: GitHub OAuth access token (encrypted)
        """
        # Decrypt the token if it's encrypted
        decrypted_token = decrypt_token(access_token)
        if not decrypted_token:
            decrypted_token = access_token  # Assume it's already decrypted
        
        self.github = Github(decrypted_token)
        self._user = None

    @property
    def user(self):
        """Get the authenticated user (cached)."""
        if self._user is None:
            self._user = self.github.get_user()
        return self._user

    def get_user_info(self) -> Dict[str, Any]:
        """
        Get authenticated user's profile information.
        
        Returns:
            Dictionary with user data
        """
        try:
            user = self.user
            return {
                'id': user.id,
                'login': user.login,
                'name': user.name or user.login,
                'email': user.email,
                'avatar_url': user.avatar_url,
                'html_url': user.html_url,
                'bio': user.bio,
                'location': user.location,
                'company': user.company,
                'blog': user.blog,
                'public_repos': user.public_repos,
                'followers': user.followers,
                'following': user.following,
                'created_at': user.created_at,
            }
        except RateLimitExceededException:
            logger.warning("GitHub API rate limit exceeded")
            raise
        except GithubException as e:
            logger.error(f"GitHub API error: {e}")
            raise

    def get_repositories(self, max_repos: int = 100) -> List[Dict[str, Any]]:
        """
        Get user's public repositories.
        
        Args:
            max_repos: Maximum number of repositories to fetch
            
        Returns:
            List of repository dictionaries
        """
        try:
            repos = []
            for repo in self.user.get_repos(type='public', sort='updated')[:max_repos]:
                repos.append(self._repo_to_dict(repo))
            return repos
        except RateLimitExceededException:
            logger.warning("GitHub API rate limit exceeded while fetching repos")
            raise
        except GithubException as e:
            logger.error(f"GitHub API error fetching repos: {e}")
            raise

    def get_repository(self, full_name: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific repository by full name (owner/repo).
        
        Args:
            full_name: Repository full name (e.g., 'owner/repo')
            
        Returns:
            Repository dictionary or None if not found
        """
        try:
            repo = self.github.get_repo(full_name)
            return self._repo_to_dict(repo, include_details=True)
        except GithubException as e:
            if e.status == 404:
                return None
            logger.error(f"GitHub API error fetching repo {full_name}: {e}")
            raise

    def _repo_to_dict(self, repo, include_details: bool = False) -> Dict[str, Any]:
        """Convert PyGithub repository object to dictionary."""
        data = {
            'id': repo.id,
            'name': repo.name,
            'full_name': repo.full_name,
            'description': repo.description or '',
            'html_url': repo.html_url,
            'homepage': repo.homepage,
            'fork': repo.fork,
            'private': repo.private,
            'created_at': repo.created_at,
            'updated_at': repo.updated_at,
            'pushed_at': repo.pushed_at,
            'size': repo.size,
            'stargazers_count': repo.stargazers_count,
            'watchers_count': repo.watchers_count,
            'forks_count': repo.forks_count,
            'open_issues_count': repo.open_issues_count,
            'language': repo.language,
            'languages': {},
            'topics': [],
            'default_branch': repo.default_branch,
            'has_wiki': repo.has_wiki,
            'has_issues': repo.has_issues,
            'archived': repo.archived,
            'license': repo.license.name if repo.license else None,
        }

        # Fetch additional data if requested
        if include_details:
            try:
                data['languages'] = repo.get_languages()
            except GithubException:
                data['languages'] = {}

            try:
                data['topics'] = repo.get_topics()
            except GithubException:
                data['topics'] = []

        return data

    def get_repository_languages(self, full_name: str) -> Dict[str, int]:
        """
        Get languages used in a repository with byte counts.
        
        Args:
            full_name: Repository full name
            
        Returns:
            Dictionary of language -> byte count
        """
        try:
            repo = self.github.get_repo(full_name)
            return repo.get_languages()
        except GithubException as e:
            logger.error(f"Error fetching languages for {full_name}: {e}")
            return {}

    def get_repository_readme(self, full_name: str) -> Optional[str]:
        """
        Get the README content of a repository.
        
        Args:
            full_name: Repository full name
            
        Returns:
            README content as string, or None if not found
        """
        try:
            repo = self.github.get_repo(full_name)
            readme = repo.get_readme()
            return readme.decoded_content.decode('utf-8')
        except GithubException as e:
            if e.status == 404:
                return None
            logger.error(f"Error fetching README for {full_name}: {e}")
            return None

    def get_repository_contents(self, full_name: str, path: str = '') -> List[Dict[str, Any]]:
        """
        Get the contents of a repository directory.
        
        Args:
            full_name: Repository full name
            path: Path within the repository
            
        Returns:
            List of file/directory info dictionaries
        """
        try:
            repo = self.github.get_repo(full_name)
            contents = repo.get_contents(path)
            if not isinstance(contents, list):
                contents = [contents]
            
            return [
                {
                    'name': item.name,
                    'path': item.path,
                    'type': item.type,
                    'size': item.size,
                    'sha': item.sha,
                }
                for item in contents
            ]
        except GithubException as e:
            if e.status == 404:
                return []
            logger.error(f"Error fetching contents for {full_name}/{path}: {e}")
            return []

    def get_file_content(self, full_name: str, path: str) -> Optional[str]:
        """
        Get the content of a specific file.
        
        Args:
            full_name: Repository full name
            path: File path within the repository
            
        Returns:
            File content as string, or None if not found
        """
        try:
            repo = self.github.get_repo(full_name)
            content = repo.get_contents(path)
            if content.type == 'file':
                return content.decoded_content.decode('utf-8')
            return None
        except GithubException as e:
            if e.status == 404:
                return None
            logger.error(f"Error fetching file {full_name}/{path}: {e}")
            return None

    def get_commit_count(self, full_name: str, max_count: int = 100) -> int:
        """
        Get the number of commits in a repository.
        
        Args:
            full_name: Repository full name
            max_count: Maximum commits to count
            
        Returns:
            Number of commits (up to max_count)
        """
        try:
            repo = self.github.get_repo(full_name)
            commits = repo.get_commits()
            count = 0
            for _ in commits:
                count += 1
                if count >= max_count:
                    break
            return count
        except GithubException as e:
            logger.error(f"Error counting commits for {full_name}: {e}")
            return 0

    def get_recent_commits(self, full_name: str, since_days: int = 180) -> List[Dict[str, Any]]:
        """
        Get recent commits from a repository.
        
        Args:
            full_name: Repository full name
            since_days: Number of days to look back
            
        Returns:
            List of commit info dictionaries
        """
        from datetime import datetime, timedelta
        
        try:
            repo = self.github.get_repo(full_name)
            since = datetime.now() - timedelta(days=since_days)
            commits = []
            
            for commit in repo.get_commits(since=since):
                commits.append({
                    'sha': commit.sha,
                    'message': commit.commit.message,
                    'author': commit.commit.author.name if commit.commit.author else None,
                    'date': commit.commit.author.date if commit.commit.author else None,
                })
                if len(commits) >= 100:
                    break
            
            return commits
        except GithubException as e:
            logger.error(f"Error fetching commits for {full_name}: {e}")
            return []

    def check_rate_limit(self) -> Dict[str, int]:
        """
        Check the current rate limit status.
        
        Returns:
            Dictionary with remaining, limit, and reset time
        """
        rate_limit = self.github.get_rate_limit()
        core = rate_limit.core
        return {
            'remaining': core.remaining,
            'limit': core.limit,
            'reset': int(core.reset.timestamp()),
        }

    def get_contributors(self, full_name: str, max_count: int = 100) -> List[Dict[str, Any]]:
        """
        Get contributors for a repository with their commit counts.
        
        Args:
            full_name: Repository full name
            max_count: Maximum contributors to fetch
            
        Returns:
            List of contributor info dictionaries
        """
        try:
            repo = self.github.get_repo(full_name)
            contributors = []
            for contributor in repo.get_contributors()[:max_count]:
                contributors.append({
                    'login': contributor.login,
                    'id': contributor.id,
                    'contributions': contributor.contributions,
                    'avatar_url': contributor.avatar_url,
                })
            return contributors
        except GithubException as e:
            logger.error(f"Error fetching contributors for {full_name}: {e}")
            return []

    def get_contributor_stats(self, full_name: str, user_login: str) -> Dict[str, Any]:
        """
        Get contribution statistics for a specific user in a repository.
        
        Args:
            full_name: Repository full name
            user_login: GitHub username to check
            
        Returns:
            Dictionary with total_commits, developer_commits, ownership_percentage, contributor_count
        """
        try:
            contributors = self.get_contributors(full_name)
            
            total_commits = sum(c['contributions'] for c in contributors)
            contributor_count = len(contributors)
            developer_commits = 0
            ownership_percentage = 0.0
            
            for c in contributors:
                if c['login'].lower() == user_login.lower():
                    developer_commits = c['contributions']
                    break
            
            if total_commits > 0:
                ownership_percentage = (developer_commits / total_commits) * 100
            
            # Determine ownership level
            if ownership_percentage >= 80:
                ownership_level = 'owner'
            elif ownership_percentage >= 40:
                ownership_level = 'maintainer'
            elif ownership_percentage >= 10:
                ownership_level = 'contributor'
            elif developer_commits > 0:
                ownership_level = 'minor_contributor'
            else:
                ownership_level = 'unknown'
            
            return {
                'total_commits': total_commits,
                'developer_commits': developer_commits,
                'ownership_percentage': round(ownership_percentage, 2),
                'ownership_level': ownership_level,
                'contributor_count': contributor_count,
            }
        except Exception as e:
            logger.error(f"Error getting contributor stats for {full_name}: {e}")
            return {
                'total_commits': 0,
                'developer_commits': 0,
                'ownership_percentage': 0.0,
                'ownership_level': 'unknown',
                'contributor_count': 0,
            }

    def get_repository_stats(self, full_name: str) -> Dict[str, Any]:
        """
        Get additional repository statistics (branches, PRs, issues).
        
        Args:
            full_name: Repository full name
            
        Returns:
            Dictionary with branch_count, total_prs, merged_prs, total_issues, closed_issues
        """
        try:
            repo = self.github.get_repo(full_name)
            
            # Count branches
            branch_count = 0
            try:
                for _ in repo.get_branches():
                    branch_count += 1
                    if branch_count >= 50:  # Cap at 50 to avoid rate limits
                        break
            except GithubException:
                branch_count = 1
            
            # Count pull requests (limit to 100)
            total_prs = 0
            merged_prs = 0
            try:
                for pr in repo.get_pulls(state='all')[:100]:
                    total_prs += 1
                    if pr.merged:
                        merged_prs += 1
            except GithubException:
                pass
            
            # Count issues (exclude PRs - GitHub counts PRs as issues)
            total_issues = 0
            closed_issues = 0
            try:
                for issue in repo.get_issues(state='all')[:100]:
                    if issue.pull_request is None:  # Not a PR
                        total_issues += 1
                        if issue.state == 'closed':
                            closed_issues += 1
            except GithubException:
                pass
            
            return {
                'branch_count': branch_count,
                'total_prs': total_prs,
                'merged_prs': merged_prs,
                'total_issues': total_issues,
                'closed_issues': closed_issues,
            }
        except Exception as e:
            logger.error(f"Error getting repository stats for {full_name}: {e}")
            return {
                'branch_count': 1,
                'total_prs': 0,
                'merged_prs': 0,
                'total_issues': 0,
                'closed_issues': 0,
            }
