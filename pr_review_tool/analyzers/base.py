"""Base protocol for language-specific dependency analyzers."""

from typing import Protocol

from pr_review_tool.models.dependency import Dependency
from pr_review_tool.models.file_node import FileType


class LanguageAnalyzer(Protocol):
    """Protocol for language-specific dependency analyzers."""

    def extract_dependencies(self, file_path: str, all_files: set[str]) -> set[Dependency]:
        """
        Extract dependencies from a file.

        Args:
            file_path: Path to the file to analyze
            all_files: Set of all changed files in the PR

        Returns:
            Set of dependencies found in the file
        """
        ...

    def classify_file_type(self, file_path: str) -> FileType:
        """
        Classify the type/role of a file.

        Args:
            file_path: Path to the file to classify

        Returns:
            FileType enum value
        """
        ...
