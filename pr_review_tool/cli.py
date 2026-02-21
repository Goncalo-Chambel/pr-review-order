"""Command-line interface for the PR review order tool."""

import argparse
import subprocess
import sys

from pr_review_tool.analyzers.github_python_analyzer import GitHubPythonAnalyzer
from pr_review_tool.formatters.console_formatter import ConsoleFormatter
from pr_review_tool.formatters.markdown_formatter import MarkdownFormatter
from pr_review_tool.graph.dependency_graph import DependencyGraph
from pr_review_tool.utils.git_helper import GitHelper
from pr_review_tool.utils.github_api import GitHubAPI


def create_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(
        description="Analyze GitHub PR and generate optimal review order based on dependencies.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze a GitHub PR by URL
  %(prog)s https://github.com/user/repo/pull/123

  # Analyze a GitHub PR by number (uses current repo)
  %(prog)s 123

  # Analyze a GitHub PR with owner/repo format
  %(prog)s user/repo#123

  # Analyze specific subdirectory in a monorepo PR
  %(prog)s 123 --subdir packages/frontend

  # Output as markdown
  %(prog)s 123 --format markdown

  # Show detailed reasoning
  %(prog)s 123 --details
        """,
    )

    # PR argument (positional, required)
    parser.add_argument(
        "pr",
        help="GitHub PR to analyze. Can be: URL (https://github.com/owner/repo/pull/123), owner/repo#123, or just number (123)",
    )

    parser.add_argument(
        "--subdir",
        help="Restrict analysis to specific subdirectory",
    )

    parser.add_argument(
        "--format",
        choices=["console", "markdown"],
        default="console",
        help="Output format (default: console)",
    )

    parser.add_argument(
        "--details",
        action="store_true",
        help="Show detailed reasoning in output",
    )

    parser.add_argument(
        "--language",
        choices=["python", "javascript", "csharp"],
        default="python",
        help="Programming language (default: python)",
    )

    return parser


def main():
    """Main entry point."""
    parser = create_parser()
    args = parser.parse_args()

    try:
        print(f"Fetching PR details: {args.pr}")
        pr_details = GitHelper.get_pr_details(args.pr)

        if not pr_details:
            print(f"Error: Could not fetch PR details for '{args.pr}'", file=sys.stderr)
            print("", file=sys.stderr)
            print("Make sure:", file=sys.stderr)
            print("  1. GitHub CLI (gh) is installed and authenticated", file=sys.stderr)
            print("  2. PR format is correct: URL, owner/repo#123, or just 123", file=sys.stderr)
            print("  3. You have access to the repository", file=sys.stderr)
            return 1

        print(f"✓ PR #{pr_details['pr_number']}: {pr_details['title']}")
        print(f"  {pr_details['pr_url']}")
        print()

        # Extract PR details
        owner = pr_details["owner"]
        repo = pr_details["repo"]
        pr_number = pr_details["pr_number"]

        print(f"Repository: {owner}/{repo}")
        print(f"Base branch: {pr_details['base_branch']}")
        print(f"Target branch: {pr_details['target_branch']}")
        if args.subdir:
            print(f"Subdirectory: {args.subdir}")
        print()

        # Get changed files from PR
        print("Fetching changed files from PR...")
        api = GitHubAPI()
        pr_files = api.get_pr_files(owner, repo, pr_number)

        if not pr_files:
            print("No files found in PR")
            return 0

        # Filter by file pattern
        file_pattern = "*.py" if args.language == "python" else f"*.{args.language}"
        extension = file_pattern.replace("*", "")

        changed_files = []
        for file_info in pr_files:
            filename = file_info["filename"]

            # Apply extension filter
            if not filename.endswith(extension):
                continue

            # Apply subdirectory filter if specified
            if args.subdir:
                if not filename.startswith(args.subdir + "/") and not filename.startswith(args.subdir):
                    continue

            changed_files.append(filename)

        if not changed_files:
            print(f"No {args.language} files found in PR")
            if args.subdir:
                print(f"(in subdirectory: {args.subdir})")
            return 0

        print(f"✓ Found {len(changed_files)} changed file(s)")
        print()

        print(f"Changed files:")
        for f in changed_files:
            print(f"  - {f}")
        print()

        # Create GitHub API analyzer
        if args.language == "python":
            ref = pr_details["target_branch"]
            analyzer = GitHubPythonAnalyzer(owner, repo, ref)
        else:
            print(f"Language '{args.language}' not yet supported. Coming soon!")
            return 1

        print("Analyzing dependencies...")
        # Build dependency graph
        graph = DependencyGraph(set(changed_files), analyzer)

        # Compute review order
        review_order = graph.compute_review_order()

        print("✓ Analysis complete")
        print()

        # Format and display output
        if args.format == "markdown":
            output = MarkdownFormatter.format(review_order)
        else:
            output = ConsoleFormatter.format(review_order, show_details=args.details)

        print(output)
        return 0

    except subprocess.CalledProcessError as e:
        print(f"Git command failed: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
