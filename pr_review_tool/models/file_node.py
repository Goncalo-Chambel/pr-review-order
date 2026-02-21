"""File node model representing a file in the dependency graph."""

from dataclasses import dataclass, field
from enum import Enum

from pr_review_tool.models.dependency import Dependency


class FileType(Enum):
    """Types of files in a codebase."""

    UTILITY = "utility"  # Shared utilities, helpers, constants
    MODEL = "model"  # Data models, schemas, types
    CORE = "core"  # Core business logic
    FEATURE = "feature"  # Feature implementation
    TEST = "test"  # Test files
    CONFIG = "config"  # Configuration files
    UNKNOWN = "unknown"  # Unknown/unclassified


@dataclass
class FileNode:
    """Represents a file in the dependency graph."""

    path: str
    file_type: FileType = FileType.UNKNOWN
    dependencies: set[Dependency] = field(default_factory=set)
    dependents: set[str] = field(default_factory=set)  # Files that depend on this one
    review_priority: float = 0.0
    reasoning: list[str] = field(default_factory=list)

    def __hash__(self):
        return hash(self.path)
