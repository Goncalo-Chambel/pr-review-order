"""GitHub API helper for fetching PR data without cloning."""

import json
import subprocess
from pathlib import Path


class GitHubAPI:
    """Helper for GitHub API operations using gh CLI."""

    @staticmethod
    def get_pr_files(owner: str, repo: str, pr_number: int) -> list[dict]:
        """
        Get list of changed files in a PR.

        Args:
            owner: Repository owner
            repo: Repository name
            pr_number: PR number

        Returns:
            List of file dicts with keys: filename, status, additions, deletions
        """
        try:
            result = subprocess.run(
                ["gh", "api", f"/repos/{owner}/{repo}/pulls/{pr_number}/files", "--paginate"],
                capture_output=True,
                text=True,
                check=True,
            )
            return json.loads(result.stdout)
        except (subprocess.CalledProcessError, json.JSONDecodeError):
            return []

    @staticmethod
    def get_file_content(owner: str, repo: str, path: str, ref: str) -> str | None:
        """
        Get file content at a specific ref using GitHub API.

        Args:
            owner: Repository owner
            repo: Repository name
            path: File path within repo
            ref: Git ref (branch, commit, tag)

        Returns:
            File content as string, or None if not found
        """
        try:
            # Use gh api to get file content
            result = subprocess.run(
                ["gh", "api", f"/repos/{owner}/{repo}/contents/{path}?ref={ref}", "-H", "Accept: application/vnd.github.raw"],
                capture_output=True,
                text=True,
                check=True,
            )
            return result.stdout
        except subprocess.CalledProcessError:
            return None

    @staticmethod
    def get_pr_details(owner: str, repo: str, pr_number: int) -> dict | None:
        """
        Get PR details including base and head branch info.

        Args:
            owner: Repository owner
            repo: Repository name
            pr_number: PR number

        Returns:
            Dict with PR details or None if not found
        """
        try:
            result = subprocess.run(
                ["gh", "pr", "view", str(pr_number), "--repo", f"{owner}/{repo}", "--json", "baseRefName,headRefName,title,url,headRefOid"],
                capture_output=True,
                text=True,
                check=True,
            )
            return json.loads(result.stdout)
        except (subprocess.CalledProcessError, json.JSONDecodeError):
            return None
