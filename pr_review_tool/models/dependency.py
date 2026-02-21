"""Dependency model representing relationships between files."""

from dataclasses import dataclass
from enum import Enum


class DependencyType(Enum):
    """Types of dependencies between files."""

    IMPORT = "import"  # File A imports from file B
    SYMBOL_USAGE = "symbol_usage"  # File A uses symbols defined in file B
    TEST_TARGET = "test_target"  # Test file A tests code file B


@dataclass
class Dependency:
    """Represents a dependency between two files."""

    source: str  # File that depends on target
    target: str  # File that is depended upon
    type: DependencyType
    details: str = ""  # Additional details (e.g., which symbols are imported)

    def __hash__(self):
        return hash((self.source, self.target, self.type))
