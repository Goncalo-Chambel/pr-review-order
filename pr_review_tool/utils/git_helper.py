"""Git operations helper."""

import json
import re
import subprocess
from pathlib import Path


class GitHelper:
    """Helper for Git operations."""

    @staticmethod
    def get_current_branch() -> str:
        """Get the current Git branch name."""
        result = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True, check=True)
        return result.stdout.strip()

    @staticmethod
    def get_git_root() -> Path:
        """Get the root directory of the Git repository."""
        result = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True)
        return Path(result.stdout.strip())

    @staticmethod
    def parse_pr_url(pr_input: str) -> tuple[str, str, int] | None:
        """
        Parse a GitHub PR URL or format.

        Args:
            pr_input: Can be:
                - Full URL: https://github.com/owner/repo/pull/123
                - Short format: owner/repo#123
                - Just number (uses current repo): 123

        Returns:
            Tuple of (owner, repo, pr_number) or None if can't parse
        """
        # Full URL pattern
        url_pattern = r'github\.com/([^/]+)/([^/]+)/pull/(\d+)'
        match = re.search(url_pattern, pr_input)
        if match:
            return (match.group(1), match.group(2), int(match.group(3)))

        # Short format: owner/repo#123
        short_pattern = r'([^/]+)/([^#]+)#(\d+)'
        match = re.match(short_pattern, pr_input)
        if match:
            return (match.group(1), match.group(2), int(match.group(3)))

        # Just a number - need current repo
        if pr_input.isdigit():
            try:
                # Try to get current repo info
                result = subprocess.run(
                    ["git", "remote", "get-url", "origin"],
                    capture_output=True,
                    text=True,
                    check=True
                )
                remote_url = result.stdout.strip()

                # Parse owner/repo from remote URL
                repo_pattern = r'github\.com[:/]([^/]+)/([^/\.]+)'
                match = re.search(repo_pattern, remote_url)
                if match:
                    return (match.group(1), match.group(2), int(pr_input))
            except:
                pass

        return None

    @staticmethod
    def get_pr_details(pr_input: str) -> dict | None:
        """
        Get PR details using GitHub CLI.

        Args:
            pr_input: PR URL, owner/repo#number, or just number

        Returns:
            Dict with keys: repo_url, base_branch, target_branch, title
            None if gh CLI not available or PR not found
        """
        parsed = GitHelper.parse_pr_url(pr_input)
        if not parsed:
            return None

        owner, repo, pr_number = parsed

        try:
            # Use gh CLI to get PR info
            result = subprocess.run(
                ["gh", "pr", "view", str(pr_number), "--repo", f"{owner}/{repo}", "--json", "baseRefName,headRefName,title,url"],
                capture_output=True,
                text=True,
                check=True
            )

            data = json.loads(result.stdout)

            # Construct clone URL
            repo_url = f"https://github.com/{owner}/{repo}.git"

            return {
                "repo_url": repo_url,
                "base_branch": data["baseRefName"],
                "target_branch": data["headRefName"],
                "title": data["title"],
                "pr_url": data.get("url", f"https://github.com/{owner}/{repo}/pull/{pr_number}"),
                "owner": owner,
                "repo": repo,
                "pr_number": pr_number,
            }

        except (subprocess.CalledProcessError, json.JSONDecodeError, KeyError) as e:
            # For debugging
            import sys
            print(f"Debug error: {e}", file=sys.stderr)
            return None

    @staticmethod
    def get_changed_files(base_branch: str, compare_branch: str, file_pattern: str = "*.py") -> list[str]:
        """
        Get list of changed files between two branches in the current repository.

        Args:
            base_branch: Base branch to compare against
            compare_branch: Branch with changes
            file_pattern: File pattern to filter (e.g., "*.py")

        Returns:
            List of relative file paths within the current working directory scope
        """
        # Get the git root and current working directory
        git_root = GitHelper.get_git_root()
        current_dir = Path.cwd().resolve()

        # Calculate the relative path from git root to current directory
        # This helps filter files to only those in the current subdirectory
        try:
            relative_current_dir = current_dir.relative_to(git_root)
            restrict_to_subdir = relative_current_dir != Path(".")
        except ValueError:
            # Current dir is not under git root (shouldn't happen, but handle it)
            relative_current_dir = Path(".")
            restrict_to_subdir = False

        result = subprocess.run(
            ["git", "diff", "--name-only", f"{base_branch}..{compare_branch}"],
            capture_output=True,
            text=True,
            check=True,
            cwd=str(git_root)  # Run from git root to ensure correct context
        )

        files = []
        for line in result.stdout.strip().split("\n"):
            if not line:
                continue

            # Skip files that try to reference parent directories or absolute paths
            # This filters out files from sibling repos in nested git setups
            if line.startswith("..") or line.startswith("/"):
                continue

            # If running from a subdirectory, only include files from that subdirectory
            # This prevents picking up changes from sibling directories in a monorepo
            if restrict_to_subdir:
                file_rel_path = Path(line)
                # Check if the file is under the current subdirectory
                try:
                    file_rel_path.relative_to(relative_current_dir)
                except ValueError:
                    # File is not under the current subdirectory, skip it
                    continue

            # Verify the file actually exists in the current repository
            file_path = git_root / line
            if not file_path.exists():
                continue

            # Apply file pattern filter
            if file_pattern == "*.py" and not line.endswith(".py"):
                continue
            elif file_pattern != "*.py":
                # Simple pattern matching (can be enhanced with fnmatch)
                extension = file_pattern.split(".")[-1]
                if not line.endswith(f".{extension}"):
                    continue

            files.append(line)

        return files
