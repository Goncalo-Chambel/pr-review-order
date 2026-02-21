"""Tests for output formatters."""

import pytest

from pr_review_tool.formatters.console_formatter import ConsoleFormatter
from pr_review_tool.formatters.markdown_formatter import MarkdownFormatter
from pr_review_tool.models.file_node import FileNode, FileType
from pr_review_tool.models.review_order import ReviewOrder


@pytest.fixture
def sample_review_order():
    """Create a sample ReviewOrder for testing."""
    node1 = FileNode(
        path="utils.py",
        file_type=FileType.UTILITY,
        review_priority=0,
        reasoning=[
            "Root file with no dependencies",
            "File type: utility",
            "Used by 2 other file(s)",
        ],
    )

    node2 = FileNode(
        path="core.py",
        file_type=FileType.CORE,
        review_priority=1,
        reasoning=[
            "Depends on 1 level(s) of other files",
            "File type: core",
            "Depends on: utils.py (imports helper)",
        ],
    )

    node3 = FileNode(
        path="test_core.py",
        file_type=FileType.TEST,
        review_priority=2,
        reasoning=[
            "Depends on 2 level(s) of other files",
            "File type: test",
            "Tests: core.py",
            "Review after understanding the code it tests",
        ],
    )

    return ReviewOrder(
        ordered_files=[node1, node2, node3],
        dependency_groups=[{"utils.py", "core.py", "test_core.py"}],
    )


class TestConsoleFormatter:
    """Test console output formatter."""

    def test_format_with_details(self, sample_review_order):
        """Test formatting with detailed reasoning."""
        output = ConsoleFormatter.format(sample_review_order, show_details=True)

        # Check header
        assert "PR REVIEW ORDER" in output
        assert "=" * 80 in output

        # Check file paths
        assert "utils.py" in output
        assert "core.py" in output
        assert "test_core.py" in output

        # Check file type symbols
        assert "🔧" in output  # Utility
        assert "⚙️" in output  # Core
        assert "🧪" in output  # Test

        # Check reasoning is included
        assert "Why review at this position:" in output
        assert "Root file with no dependencies" in output
        assert "Depends on: utils.py" in output

        # Check summary
        assert "Total files to review: 3" in output

    def test_format_without_details(self, sample_review_order):
        """Test compact formatting without reasoning."""
        output = ConsoleFormatter.format(sample_review_order, show_details=False)

        # Check header
        assert "PR REVIEW ORDER" in output

        # Check file paths
        assert "utils.py" in output
        assert "core.py" in output
        assert "test_core.py" in output

        # Reasoning should NOT be included
        assert "Why review at this position:" not in output
        assert "Root file with no dependencies" not in output

        # Summary should still be there
        assert "Total files to review: 3" in output

    def test_format_multiple_groups(self):
        """Test formatting with multiple independent groups."""
        node1 = FileNode(path="group1_a.py", file_type=FileType.FEATURE)
        node2 = FileNode(path="group1_b.py", file_type=FileType.FEATURE)
        node3 = FileNode(path="group2_a.py", file_type=FileType.FEATURE)

        review_order = ReviewOrder(
            ordered_files=[node1, node2, node3],
            dependency_groups=[{"group1_a.py", "group1_b.py"}, {"group2_a.py"}],
        )

        output = ConsoleFormatter.format(review_order)

        # Should mention multiple groups
        assert "2 independent groups" in output
        assert "GROUP 2" in output
        assert "Independent changes" in output


class TestMarkdownFormatter:
    """Test markdown output formatter."""

    def test_format_basic(self, sample_review_order):
        """Test basic markdown formatting."""
        output = MarkdownFormatter.format(sample_review_order)

        # Check header
        assert "# PR Review Order" in output
        assert "dependencies are reviewed before" in output

        # Check file entries
        assert "### 1. `utils.py`" in output
        assert "### 2. `core.py`" in output
        assert "### 3. `test_core.py`" in output

        # Check file types
        assert "**Type:** utility" in output
        assert "**Type:** core" in output
        assert "**Type:** test" in output

        # Check reasoning
        assert "**Review reasoning:**" in output
        assert "- Root file with no dependencies" in output
        assert "- File type: utility" in output

    def test_format_multiple_groups(self):
        """Test markdown formatting with multiple groups."""
        node1 = FileNode(path="group1_a.py", file_type=FileType.FEATURE)
        node2 = FileNode(path="group2_a.py", file_type=FileType.FEATURE)

        review_order = ReviewOrder(
            ordered_files=[node1, node2],
            dependency_groups=[{"group1_a.py"}, {"group2_a.py"}],
        )

        output = MarkdownFormatter.format(review_order)

        # Should mention multiple groups
        assert "2 independent groups" in output
        assert "## Group 2" in output

    def test_format_empty(self):
        """Test formatting with no files."""
        review_order = ReviewOrder(ordered_files=[], dependency_groups=[])

        output = MarkdownFormatter.format(review_order)

        # Should have header but no file entries
        assert "# PR Review Order" in output
        assert "### 1." not in output


class TestFormattersIntegration:
    """Integration tests comparing formatters."""

    def test_both_formatters_include_all_files(self, sample_review_order):
        """Test that both formatters include all files."""
        console_output = ConsoleFormatter.format(sample_review_order)
        markdown_output = MarkdownFormatter.format(sample_review_order)

        # Both should include all files
        for node in sample_review_order.ordered_files:
            assert node.path in console_output
            assert node.path in markdown_output

    def test_both_formatters_preserve_order(self, sample_review_order):
        """Test that both formatters preserve file order."""
        console_output = ConsoleFormatter.format(sample_review_order)
        markdown_output = MarkdownFormatter.format(sample_review_order)

        # Extract positions (simplified check)
        files = [node.path for node in sample_review_order.ordered_files]

        # Both outputs should have files in correct order
        for i in range(len(files) - 1):
            # Check that earlier files appear before later files
            console_pos1 = console_output.index(files[i])
            console_pos2 = console_output.index(files[i + 1])
            assert console_pos1 < console_pos2

            markdown_pos1 = markdown_output.index(files[i])
            markdown_pos2 = markdown_output.index(files[i + 1])
            assert markdown_pos1 < markdown_pos2
