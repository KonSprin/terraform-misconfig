"""
GitHub Repository Searcher
===========================

Searches GitHub for Terraform repositories and clones them for analysis.
"""

import os
import logging
import shutil
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime

from github import Github, Repository, GithubException
from git import Repo, GitCommandError
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.console import Console

logger = logging.getLogger(__name__)
console = Console()


class GitHubSearcher:
    """Searches and clones Terraform repositories from GitHub."""

    def __init__(
        self,
        github_token: str,
        clone_dir: str = "data/repos",
        max_repo_size_mb: int = 100,
    ):
        """
        Initialize GitHub searcher.

        Args:
            github_token: GitHub Personal Access Token
            clone_dir: Directory to clone repositories to
            max_repo_size_mb: Maximum repository size in MB
        """
        self.github = Github(github_token)
        self.clone_dir = Path(clone_dir)
        self.clone_dir.mkdir(parents=True, exist_ok=True)
        self.max_repo_size_mb = max_repo_size_mb
        
        # Test authentication
        try:
            user = self.github.get_user()
            logger.info(f"Authenticated as: {user.login}")
            try:
                rate_limit = self.github.get_rate_limit()
                logger.info(f"Rate limit: {rate_limit.core.remaining}/{rate_limit.core.limit}")
            except AttributeError:
                # Fallback if rate limit structure is different
                logger.info("Rate limit info not available")
        except GithubException as e:
            logger.error(f"GitHub authentication failed: {e}")
            raise

    def search_repositories(
        self,
        query: str = "terraform language:HCL",
        min_stars: int = 50,
        max_repos: int = 100,
        topics: Optional[List[str]] = None,
    ) -> List[Dict]:
        """
        Search for Terraform repositories on GitHub.

        Args:
            query: GitHub search query
            min_stars: Minimum number of stars
            max_repos: Maximum number of repositories to return
            topics: Optional list of topics to filter by

        Returns:
            List of repository metadata dictionaries
        """
        console.print(f"\n[bold blue]Searching GitHub...[/bold blue]")
        console.print(f"Query: {query}")
        console.print(f"Min stars: {min_stars}")
        console.print(f"Max repos: {max_repos}")

        # Build search query
        search_query = f"{query} stars:>={min_stars}"
        
        if topics:
            for topic in topics:
                search_query += f" topic:{topic}"

        logger.info(f"Search query: {search_query}")

        try:
            # Search repositories
            repositories = self.github.search_repositories(
                query=search_query,
                sort="stars",
                order="desc",
            )

            results = []
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            ) as progress:
                task = progress.add_task(
                    "[cyan]Fetching repositories...", total=max_repos
                )

                for idx, repo in enumerate(repositories):
                    if idx >= max_repos:
                        break

                    # Skip repos that are too large
                    if repo.size > self.max_repo_size_mb * 1024:  # size is in KB
                        logger.debug(
                            f"Skipping {repo.full_name} (size: {repo.size/1024:.1f}MB)"
                        )
                        continue

                    # Count .tf files
                    tf_file_count = self._count_tf_files(repo)

                    repo_data = {
                        "name": repo.name,
                        "full_name": repo.full_name,
                        "url": repo.html_url,
                        "clone_url": repo.clone_url,
                        "description": repo.description,
                        "stars": repo.stargazers_count,
                        "forks": repo.forks_count,
                        "language": repo.language,
                        "size_kb": repo.size,
                        "size_mb": round(repo.size / 1024, 2),
                        "tf_files_estimated": tf_file_count,
                        "created_at": repo.created_at.isoformat(),
                        "updated_at": repo.updated_at.isoformat(),
                        "topics": repo.get_topics(),
                    }

                    results.append(repo_data)
                    progress.update(task, advance=1)

                    logger.debug(f"Added: {repo.full_name} ({repo.stargazers_count} ⭐)")

            console.print(f"\n[bold green]✓[/bold green] Found {len(results)} repositories")
            
            # Display top 5
            console.print("\n[bold]Top repositories:[/bold]")
            for i, repo in enumerate(results[:5], 1):
                console.print(
                    f"{i}. {repo['full_name']} ({repo['stars']} ⭐, "
                    f"{repo['tf_files_estimated']} .tf files est.)"
                )

            return results

        except GithubException as e:
            logger.error(f"GitHub search failed: {e}")
            raise

    def _count_tf_files(self, repo: Repository) -> int:
        """
        Estimate number of .tf files in repository.
        
        Uses GitHub code search API (limited but fast).
        """
        try:
            # Search for .tf files in the repo
            query = f"repo:{repo.full_name} extension:tf"
            results = self.github.search_code(query)
            return results.totalCount
        except GithubException as e:
            logger.debug(f"Could not count .tf files for {repo.full_name}: {e}")
            return 0

    def clone_repository(
        self,
        repo_data: Dict,
        shallow: bool = True,
        timeout: int = 300,
    ) -> Optional[Path]:
        """
        Clone a repository to local disk.

        Args:
            repo_data: Repository metadata dictionary
            shallow: Use shallow clone (depth=1)
            timeout: Timeout in seconds

        Returns:
            Path to cloned repository or None if failed
        """
        repo_name = repo_data["full_name"].replace("/", "_")
        clone_path = self.clone_dir / repo_name

        # Skip if already cloned
        if clone_path.exists():
            logger.info(f"Repository already cloned: {repo_name}")
            return clone_path

        try:
            console.print(f"\n[cyan]Cloning {repo_data['full_name']}...[/cyan]")
            
            # Clone repository
            if shallow:
                Repo.clone_from(
                    repo_data["clone_url"],
                    clone_path,
                    depth=1,
                    # timeout=timeout,
                )
            else:
                Repo.clone_from(
                    repo_data["clone_url"],
                    clone_path,
                    # timeout=timeout,
                )

            console.print(f"[green]✓[/green] Cloned to {clone_path}")
            logger.info(f"Successfully cloned: {repo_name}")
            return clone_path

        except GitCommandError as e:
            logger.error(f"Failed to clone {repo_name}: {e}")
            console.print(f"[red]✗[/red] Failed to clone {repo_data['full_name']}")
            
            # Cleanup partial clone
            if clone_path.exists():
                shutil.rmtree(clone_path)
            
            return None

    def clone_repositories(
        self,
        repos: List[Dict],
        shallow: bool = True,
        timeout: int = 300,
    ) -> List[Dict]:
        """
        Clone multiple repositories.

        Args:
            repos: List of repository metadata
            shallow: Use shallow clone
            timeout: Timeout per repository

        Returns:
            List of repo data with added 'local_path' field
        """
        console.print(f"\n[bold blue]Cloning {len(repos)} repositories...[/bold blue]")

        cloned_repos = []

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        ) as progress:
            task = progress.add_task("[cyan]Cloning...", total=len(repos))

            for repo in repos:
                clone_path = self.clone_repository(repo, shallow, timeout)
                
                if clone_path:
                    repo["local_path"] = str(clone_path)
                    repo["clone_status"] = "success"
                    repo["cloned_at"] = datetime.now().isoformat()
                    cloned_repos.append(repo)
                else:
                    repo["local_path"] = None
                    repo["clone_status"] = "failed"
                    repo["cloned_at"] = None

                progress.update(task, advance=1)

        success_count = len(cloned_repos)
        failed_count = len(repos) - success_count

        console.print(
            f"\n[bold green]✓[/bold green] Cloned {success_count} repositories"
        )
        if failed_count > 0:
            console.print(f"[bold yellow]⚠[/bold yellow] Failed to clone {failed_count} repositories")

        return cloned_repos

    def cleanup_repository(self, repo_path: Path):
        """Remove a cloned repository."""
        try:
            if repo_path.exists():
                shutil.rmtree(repo_path)
                logger.info(f"Cleaned up: {repo_path}")
        except Exception as e:
            logger.error(f"Failed to cleanup {repo_path}: {e}")

    def cleanup_all(self):
        """Remove all cloned repositories."""
        console.print("\n[yellow]Cleaning up cloned repositories...[/yellow]")
        
        if self.clone_dir.exists():
            for item in self.clone_dir.iterdir():
                if item.is_dir() and item.name != ".gitkeep":
                    self.cleanup_repository(item)
        
        console.print("[green]✓[/green] Cleanup complete")

    def get_rate_limit_info(self) -> Dict:
        """Get current GitHub API rate limit information."""
        try:
            rate_limit = self.github.get_rate_limit()
            return {
                "core": {
                    "remaining": rate_limit.core.remaining,
                    "limit": rate_limit.core.limit,
                    "reset": rate_limit.core.reset.isoformat(),
                },
                "search": {
                    "remaining": rate_limit.search.remaining,
                    "limit": rate_limit.search.limit,
                    "reset": rate_limit.search.reset.isoformat(),
                },
            }
        except (AttributeError, Exception) as e:
            logger.warning(f"Could not get rate limit info: {e}")
            return {
                "core": {
                    "remaining": "unknown",
                    "limit": "unknown",
                    "reset": "unknown",
                },
                "search": {
                    "remaining": "unknown",
                    "limit": "unknown",
                    "reset": "unknown",
                },
            }
