"""Tests for data models."""

import pytest

from pr_review_tool.models.dependency import Dependency, DependencyType
from pr_review_tool.models.file_node import FileNode, FileType
from pr_review_tool.models.review_order import ReviewOrder


class TestDependency:
    """Test Dependency model."""

    def test_dependency_creation(self):
        """Test creating a dependency."""
        dep = Dependency(
            source="file_a.py",
            target="file_b.py",
            type=DependencyType.IMPORT,
            details="imports foo, bar",
        )

        assert dep.source == "file_a.py"
        assert dep.target == "file_b.py"
        assert dep.type == DependencyType.IMPORT
        assert dep.details == "imports foo, bar"

    def test_dependency_types(self):
        """Test different dependency types."""
        import_dep = Dependency("a.py", "b.py", DependencyType.IMPORT)
        symbol_dep = Dependency("a.py", "b.py", DependencyType.SYMBOL_USAGE)
        test_dep = Dependency("test_a.py", "a.py", DependencyType.TEST_TARGET)

        assert import_dep.type == DependencyType.IMPORT
        assert symbol_dep.type == DependencyType.SYMBOL_USAGE
        assert test_dep.type == DependencyType.TEST_TARGET

    def test_dependency_hashable(self):
        """Test that dependencies can be used in sets."""
        dep1 = Dependency("a.py", "b.py", DependencyType.IMPORT)
        dep2 = Dependency("a.py", "b.py", DependencyType.IMPORT)
        dep3 = Dependency("a.py", "c.py", DependencyType.IMPORT)

        # Same dependencies should have same hash
        assert hash(dep1) == hash(dep2)
        assert hash(dep1) != hash(dep3)

        # Can be used in sets
        deps = {dep1, dep2, dep3}
        assert len(deps) == 2  # dep1 and dep2 are duplicates


class TestFileNode:
    """Test FileNode model."""

    def test_file_node_creation(self):
        """Test creating a file node."""
        node = FileNode(
            path="utils.py",
            file_type=FileType.UTILITY,
            review_priority=1.0,
        )

        assert node.path == "utils.py"
        assert node.file_type == FileType.UTILITY
        assert node.review_priority == 1.0
        assert len(node.dependencies) == 0
        assert len(node.dependents) == 0
        assert len(node.reasoning) == 0

    def test_file_node_with_dependencies(self):
        """Test file node with dependencies."""
        dep = Dependency("a.py", "b.py", DependencyType.IMPORT)

        node = FileNode(
            path="a.py",
            file_type=FileType.FEATURE,
            dependencies={dep},
        )

        assert len(node.dependencies) == 1
        assert dep in node.dependencies

    def test_file_node_with_reasoning(self):
        """Test file node with reasoning."""
        node = FileNode(
            path="utils.py",
            file_type=FileType.UTILITY,
            reasoning=[
                "Root file with no dependencies",
                "Used by 3 other files",
            ],
        )

        assert len(node.reasoning) == 2
        assert "Root file" in node.reasoning[0]

    def test_file_types(self):
        """Test all file type classifications."""
        types = [
            FileType.UTILITY,
            FileType.MODEL,
            FileType.CORE,
            FileType.FEATURE,
            FileType.TEST,
            FileType.CONFIG,
            FileType.UNKNOWN,
        ]

        for file_type in types:
            node = FileNode(path="test.py", file_type=file_type)
            assert node.file_type == file_type

    def test_file_node_hashable(self):
        """Test that file nodes can be used in sets."""
        node1 = FileNode(path="a.py", file_type=FileType.FEATURE)
        node2 = FileNode(path="a.py", file_type=FileType.UTILITY)  # Same path
        node3 = FileNode(path="b.py", file_type=FileType.FEATURE)

        # Nodes with same path should have same hash
        assert hash(node1) == hash(node2)
        assert hash(node1) != hash(node3)


class TestReviewOrder:
    """Test ReviewOrder model."""

    def test_review_order_creation(self):
        """Test creating a review order."""
        node1 = FileNode(path="a.py", file_type=FileType.UTILITY)
        node2 = FileNode(path="b.py", file_type=FileType.FEATURE)

        order = ReviewOrder(
            ordered_files=[node1, node2],
            dependency_groups=[{"a.py", "b.py"}],
        )

        assert len(order.ordered_files) == 2
        assert len(order.dependency_groups) == 1
        assert order.ordered_files[0] == node1
        assert order.ordered_files[1] == node2

    def test_review_order_multiple_groups(self):
        """Test review order with multiple independent groups."""
        node1 = FileNode(path="a.py", file_type=FileType.FEATURE)
        node2 = FileNode(path="b.py", file_type=FileType.FEATURE)
        node3 = FileNode(path="c.py", file_type=FileType.FEATURE)

        order = ReviewOrder(
            ordered_files=[node1, node2, node3],
            dependency_groups=[{"a.py", "b.py"}, {"c.py"}],
        )

        assert len(order.ordered_files) == 3
        assert len(order.dependency_groups) == 2
        assert "a.py" in order.dependency_groups[0]
        assert "c.py" in order.dependency_groups[1]

    def test_review_order_empty(self):
        """Test empty review order."""
        order = ReviewOrder(ordered_files=[], dependency_groups=[])

        assert len(order.ordered_files) == 0
        assert len(order.dependency_groups) == 0
