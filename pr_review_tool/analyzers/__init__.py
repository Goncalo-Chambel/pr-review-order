"""Language analyzers for extracting dependencies."""

from pr_review_tool.analyzers.base import LanguageAnalyzer
from pr_review_tool.analyzers.github_python_analyzer import GitHubPythonAnalyzer

__all__ = ["LanguageAnalyzer", "GitHubPythonAnalyzer"]
