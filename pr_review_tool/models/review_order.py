"""Review order model representing the final output."""

from dataclasses import dataclass

from pr_review_tool.models.file_node import FileNode


@dataclass
class ReviewOrder:
    """Final output: ordered list of files with reasoning."""

    ordered_files: list[FileNode]
    dependency_groups: list[set[str]]  # Independent groups of related files
