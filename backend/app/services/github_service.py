"""
GitHub Repository Service
Handles cloning and cleanup of repositories with ephemeral storage.
"""
import asyncio
import shutil
import tempfile
import os
from pathlib import Path
from typing import Tuple
import logging

from git import Repo, GitCommandError

from app.core.exceptions import GitHubError, StorageError
from app.config.settings import get_settings

logger = logging.getLogger(__name__)


class GitHubService:
    """Service for GitHub repository operations."""

    def __init__(self):
        self.settings = get_settings()
        self.temp_dir = Path(self.settings.TEMP_REPOS_DIR)
        self.temp_dir.mkdir(exist_ok=True)

    async def clone_repository(self, repo_url: str) -> Tuple[Path, str]:
        """
        Clone a GitHub repository to temporary storage.

        Args:
            repo_url: GitHub repository URL

        Returns:
            Tuple of (local_path, repo_name)

        Raises:
            GitHubError: If cloning fails
        """
        # Extract repository name
        repo_name = self._extract_repo_name(repo_url)

        # Create unique temporary directory
        temp_path = self.temp_dir / f"{repo_name}_{os.getpid()}_{id(self)}"

        try:
            logger.info(f"Cloning repository: {repo_url} -> {temp_path}")

            # Run git clone in thread pool to avoid blocking
            await asyncio.get_event_loop().run_in_executor(
                None,
                self._clone_sync,
                repo_url,
                str(temp_path)
            )

            logger.info(f"Successfully cloned: {repo_name}")
            return temp_path, repo_name

        except GitCommandError as e:
            logger.error(f"Git clone failed: {e}")
            # Cleanup on failure
            await self.cleanup_repository(temp_path)
            raise GitHubError(f"Failed to clone repository: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error during clone: {e}")
            await self.cleanup_repository(temp_path)
            raise GitHubError(f"Unexpected error cloning repository: {str(e)}")

    def _clone_sync(self, url: str, path: str) -> None:
        """Synchronous git clone operation."""
        Repo.clone_from(
            url,
            path,
            depth=1,  # Shallow clone for faster cloning
            single_branch=True
        )

    async def cleanup_repository(self, repo_path: Path) -> None:
        """
        Remove cloned repository from temporary storage.

        Args:
            repo_path: Path to repository directory
        """
        if not repo_path.exists():
            return

        try:
            logger.info(f"Cleaning up repository: {repo_path}")

            # Run cleanup in thread pool (shutil.rmtree can be slow)
            await asyncio.get_event_loop().run_in_executor(
                None,
                self._cleanup_sync,
                repo_path
            )

            logger.info(f"Successfully cleaned up: {repo_path}")

        except Exception as e:
            logger.error(f"Failed to cleanup repository {repo_path}: {e}")
            # Don't raise - cleanup failures shouldn't crash the app

    def _cleanup_sync(self, path: Path) -> None:
        """Synchronous cleanup with Windows permission handling."""

        def handle_remove_readonly(func, path, exc):
            """Handle read-only files on Windows."""
            os.chmod(path, 0o777)
            func(path)

        shutil.rmtree(path, onerror=handle_remove_readonly)

    def _extract_repo_name(self, url: str) -> str:
        """
        Extract repository name from GitHub URL.

        Args:
            url: GitHub repository URL

        Returns:
            Repository name (e.g., 'username_reponame')
        """
        # Remove trailing .git if present
        url = url.rstrip('/')
        if url.endswith('.git'):
            url = url[:-4]

        # Extract owner/repo from URL
        parts = url.rstrip('/').split('/')
        if len(parts) >= 2:
            owner = parts[-2]
            repo = parts[-1]
            return f"{owner}_{repo}"

        return "unknown_repo"

    async def get_file_list(self, repo_path: Path) -> list[Path]:
        """
        Get list of source code files in repository.

        Args:
            repo_path: Path to cloned repository

        Returns:
            List of file paths (Python, JS, TS only)
        """
        supported_extensions = {'.py', '.js', '.ts', '.jsx', '.tsx'}
        files = []

        try:
            # Run file traversal in thread pool
            files = await asyncio.get_event_loop().run_in_executor(
                None,
                self._traverse_directory,
                repo_path,
                supported_extensions
            )

            logger.info(f"Found {len(files)} source files")
            return files

        except Exception as e:
            logger.error(f"Error listing files: {e}")
            raise StorageError(f"Failed to list repository files: {str(e)}")

    def _traverse_directory(self, root: Path, extensions: set) -> list[Path]:
        """Synchronous directory traversal."""
        files = []

        for path in root.rglob('*'):
            # Skip hidden directories and files
            if any(part.startswith('.') for part in path.parts):
                continue

            # Skip node_modules, venv, etc.
            if any(skip in path.parts for skip in ['node_modules', 'venv', '__pycache__', 'dist', 'build']):
                continue

            # Check if file has supported extension
            if path.is_file() and path.suffix in extensions:
                files.append(path)

        return files


# Singleton instance
_github_service: GitHubService = None


def get_github_service() -> GitHubService:
    """Get or create GitHub service singleton."""
    global _github_service
    if _github_service is None:
        _github_service = GitHubService()
    return _github_service