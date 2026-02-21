"""
Integration tests for the full PR review order workflow.

Tests the complete flow from changed files to ordered output using real fixtures.
The fixtures represent a realistic scenario with two related PR directories.
"""

import pytest
from pathlib import Path

from pr_review_tool.analyzers.python_analyzer import PythonAnalyzer
from pr_review_tool.graph.dependency_graph import DependencyGraph
from pr_review_tool.formatters.console_formatter import ConsoleFormatter
from pr_review_tool.formatters.markdown_formatter import MarkdownFormatter
from pr_review_tool.models.file_node import FileType


@pytest.fixture
def fixtures_dir():
    """Return the fixtures directory for integration tests."""
    return Path(__file__).parent / "fixtures" / "full_workflow"


class TestFullWorkflow:
    """Test the complete PR review order workflow."""

    def test_dummy_pr1_ordering(self, fixtures_dir):
        """
        Test ordering for dummy_pr1 (orchestrator pattern).

        Expected: module_a → {module_b, module_c, module_d} → main_orchestrator
        """
        files = {
            "dummy_pr1/module_a.py",
            "dummy_pr1/module_b.py",
            "dummy_pr1/module_c.py",
            "dummy_pr1/module_d.py",
            "dummy_pr1/main_orchestrator.py",
        }

        analyzer = PythonAnalyzer(fixtures_dir)
        graph = DependencyGraph(files, analyzer)
        review_order = graph.compute_review_order()

        # Extract filenames for easier comparison
        ordered_files = [Path(node.path).name for node in review_order.ordered_files]

        # module_a should be first (root)
        assert ordered_files[0] == "module_a.py"

        # main_orchestrator should be last (depends on all others)
        assert ordered_files[-1] == "main_orchestrator.py"

        # module_b, c, d should be in the middle
        middle_files = set(ordered_files[1:-1])
        assert middle_files == {"module_b.py", "module_c.py", "module_d.py"}

        # Should be one group (all connected)
        assert len(review_order.dependency_groups) == 1

    def test_dummy_pr2_ordering(self, fixtures_dir):
        """
        Test ordering for dummy_pr2 (layered architecture with tests).

        Expected: utils → core → feature → main → test_feature
        """
        files = {
            "dummy_pr2/utils.py",
            "dummy_pr2/core.py",
            "dummy_pr2/feature.py",
            "dummy_pr2/main.py",
            "dummy_pr2/test_feature.py",
        }

        analyzer = PythonAnalyzer(fixtures_dir)
        graph = DependencyGraph(files, analyzer)
        review_order = graph.compute_review_order()

        ordered_files = [Path(node.path).name for node in review_order.ordered_files]

        # utils should be first (root utility)
        assert ordered_files[0] == "utils.py"

        # test_feature should be last (test file)
        assert ordered_files[-1] == "test_feature.py"

        # Core should come after utils
        utils_idx = ordered_files.index("utils.py")
        core_idx = ordered_files.index("core.py")
        assert core_idx > utils_idx

        # Feature should come after core
        feature_idx = ordered_files.index("feature.py")
        assert feature_idx > core_idx

        # Should be one group
        assert len(review_order.dependency_groups) == 1

    def test_combined_prs(self, fixtures_dir):
        """
        Test ordering when both PRs are combined.

        Since they're independent, they should form separate groups.
        """
        files = {
            # dummy_pr1 files
            "dummy_pr1/module_a.py",
            "dummy_pr1/module_b.py",
            "dummy_pr1/module_c.py",
            "dummy_pr1/module_d.py",
            "dummy_pr1/main_orchestrator.py",
            # dummy_pr2 files
            "dummy_pr2/utils.py",
            "dummy_pr2/core.py",
            "dummy_pr2/feature.py",
            "dummy_pr2/main.py",
            "dummy_pr2/test_feature.py",
        }

        analyzer = PythonAnalyzer(fixtures_dir)
        graph = DependencyGraph(files, analyzer)
        review_order = graph.compute_review_order()

        # All files should be included
        assert len(review_order.ordered_files) == len(files)

        # Should have 2 independent groups (unless dummy_pr2/main imports from dummy_pr1)
        # Check if there are cross-PR dependencies
        cross_deps = False
        for node in graph.nodes.values():
            for dep in node.dependencies:
                source_dir = Path(dep.source).parts[0]
                target_dir = Path(dep.target).parts[0]
                if source_dir != target_dir:
                    cross_deps = True
                    break

        if not cross_deps:
            assert len(review_order.dependency_groups) == 2
        else:
            # If there are cross-dependencies, they should be in one group
            assert len(review_order.dependency_groups) == 1

    def test_file_type_classification(self, fixtures_dir):
        """Test that files are correctly classified by type."""
        files = {
            "dummy_pr2/utils.py",
            "dummy_pr2/core.py",
            "dummy_pr2/feature.py",
            "dummy_pr2/test_feature.py",
        }

        analyzer = PythonAnalyzer(fixtures_dir)
        graph = DependencyGraph(files, analyzer)

        # Check classifications
        for file_path, node in graph.nodes.items():
            filename = Path(file_path).name

            if filename == "utils.py":
                assert node.file_type == FileType.UTILITY
            elif filename == "core.py":
                assert node.file_type == FileType.CORE
            elif filename == "feature.py":
                assert node.file_type == FileType.FEATURE
            elif filename == "test_feature.py":
                assert node.file_type == FileType.TEST

    def test_reasoning_provided(self, fixtures_dir):
        """Test that reasoning is provided for each file."""
        files = {
            "dummy_pr1/module_a.py",
            "dummy_pr1/module_b.py",
            "dummy_pr1/main_orchestrator.py",
        }

        analyzer = PythonAnalyzer(fixtures_dir)
        graph = DependencyGraph(files, analyzer)
        review_order = graph.compute_review_order()

        # Every file should have reasoning
        for node in review_order.ordered_files:
            assert len(node.reasoning) > 0, f"No reasoning for {node.path}"

            # Check that reasoning mentions file type (if not UNKNOWN)
            reasoning_text = " ".join(node.reasoning)
            if node.file_type.value != "unknown":
                assert "type" in reasoning_text.lower()

    def test_dependencies_detected(self, fixtures_dir):
        """Test that dependencies are correctly detected."""
        files = {
            "dummy_pr1/module_a.py",
            "dummy_pr1/module_b.py",
        }

        analyzer = PythonAnalyzer(fixtures_dir)
        graph = DependencyGraph(files, analyzer)

        # module_a should have no dependencies
        module_a = "dummy_pr1/module_a.py"
        assert len(graph.nodes[module_a].dependencies) == 0

        # module_b should depend on module_a
        module_b = "dummy_pr1/module_b.py"
        assert len(graph.nodes[module_b].dependencies) > 0

        targets = {dep.target for dep in graph.nodes[module_b].dependencies}
        assert module_a in targets

    def test_topological_order(self, fixtures_dir):
        """Test that dependencies always come before dependents."""
        files = {
            "dummy_pr2/utils.py",
            "dummy_pr2/core.py",
            "dummy_pr2/feature.py",
        }

        analyzer = PythonAnalyzer(fixtures_dir)
        graph = DependencyGraph(files, analyzer)
        review_order = graph.compute_review_order()

        # Build position map
        positions = {node.path: i for i, node in enumerate(review_order.ordered_files)}

        # Verify dependencies come before dependents
        for node in review_order.ordered_files:
            node_pos = positions[node.path]

            for dep in node.dependencies:
                if dep.target in positions:
                    dep_pos = positions[dep.target]
                    assert dep_pos < node_pos, (
                        f"{dep.target} (pos {dep_pos}) should come before "
                        f"{node.path} (pos {node_pos})"
                    )

    def test_console_formatter_output(self, fixtures_dir):
        """Test that console formatter produces valid output."""
        files = {"dummy_pr1/module_a.py", "dummy_pr1/module_b.py"}

        analyzer = PythonAnalyzer(fixtures_dir)
        graph = DependencyGraph(files, analyzer)
        review_order = graph.compute_review_order()

        output = ConsoleFormatter.format(review_order, show_details=True)

        # Check output contains expected elements
        assert "PR REVIEW ORDER" in output
        assert "module_a.py" in output
        assert "module_b.py" in output
        assert "Total files to review: 2" in output

    def test_markdown_formatter_output(self, fixtures_dir):
        """Test that markdown formatter produces valid output."""
        files = {"dummy_pr1/module_a.py", "dummy_pr1/module_b.py"}

        analyzer = PythonAnalyzer(fixtures_dir)
        graph = DependencyGraph(files, analyzer)
        review_order = graph.compute_review_order()

        output = MarkdownFormatter.format(review_order)

        # Check output contains expected elements
        assert "# PR Review Order" in output
        assert "`dummy_pr1/module_a.py`" in output
        assert "`dummy_pr1/module_b.py`" in output
        assert "**Type:**" in output

    def test_test_file_ordered_last(self, fixtures_dir):
        """Test that test files are ordered after the code they test."""
        files = {
            "dummy_pr2/feature.py",
            "dummy_pr2/core.py",
            "dummy_pr2/utils.py",
            "dummy_pr2/test_feature.py",
        }

        analyzer = PythonAnalyzer(fixtures_dir)
        graph = DependencyGraph(files, analyzer)
        review_order = graph.compute_review_order()

        ordered_files = [Path(node.path).name for node in review_order.ordered_files]

        # test_feature.py should be last
        assert ordered_files[-1] == "test_feature.py"

        # feature.py should come before test_feature.py
        feature_idx = ordered_files.index("feature.py")
        test_idx = ordered_files.index("test_feature.py")
        assert feature_idx < test_idx

    def test_empty_file_set(self, fixtures_dir):
        """Test behavior with no files."""
        analyzer = PythonAnalyzer(fixtures_dir)
        graph = DependencyGraph(set(), analyzer)
        review_order = graph.compute_review_order()

        assert len(review_order.ordered_files) == 0
        assert len(review_order.dependency_groups) == 0

    def test_single_file(self, fixtures_dir):
        """Test behavior with a single file."""
        files = {"dummy_pr1/module_a.py"}

        analyzer = PythonAnalyzer(fixtures_dir)
        graph = DependencyGraph(files, analyzer)
        review_order = graph.compute_review_order()

        assert len(review_order.ordered_files) == 1
        assert len(review_order.dependency_groups) == 1

        # Single file should be a root
        node = review_order.ordered_files[0]
        assert len(node.dependencies) == 0

    def test_no_circular_dependencies(self, fixtures_dir):
        """Test that the algorithm handles the workflow without hanging."""
        files = {
            "dummy_pr1/module_a.py",
            "dummy_pr1/module_b.py",
            "dummy_pr1/module_c.py",
            "dummy_pr1/module_d.py",
            "dummy_pr1/main_orchestrator.py",
            "dummy_pr2/utils.py",
            "dummy_pr2/core.py",
            "dummy_pr2/feature.py",
            "dummy_pr2/main.py",
            "dummy_pr2/test_feature.py",
        }

        analyzer = PythonAnalyzer(fixtures_dir)
        graph = DependencyGraph(files, analyzer)

        # Should complete without hanging
        review_order = graph.compute_review_order()

        # Should produce an order for all files
        assert len(review_order.ordered_files) == len(files)

        # All files should appear exactly once
        file_paths = [node.path for node in review_order.ordered_files]
        assert len(file_paths) == len(set(file_paths))
