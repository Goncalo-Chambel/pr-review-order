"""Dependency graph construction and analysis."""

from collections import defaultdict, deque

from pr_review_tool.analyzers.base import LanguageAnalyzer
from pr_review_tool.models.file_node import FileNode, FileType
from pr_review_tool.models.review_order import ReviewOrder


class DependencyGraph:
    """Manages the dependency graph and computes review order."""

    def __init__(self, files: set[str], analyzer: LanguageAnalyzer):
        self.files = files
        self.analyzer = analyzer
        self.nodes: dict[str, FileNode] = {}
        self._build_graph()

    def _build_graph(self):
        """Build the dependency graph from all files."""
        # Create nodes for all files
        for file_path in self.files:
            file_type = self.analyzer.classify_file_type(file_path)
            self.nodes[file_path] = FileNode(path=file_path, file_type=file_type)

        # Extract dependencies for each file
        for file_path in self.files:
            dependencies = self.analyzer.extract_dependencies(file_path, self.files)

            for dep in dependencies:
                if dep.target in self.nodes:
                    self.nodes[file_path].dependencies.add(dep)
                    self.nodes[dep.target].dependents.add(file_path)

    def compute_review_order(self) -> ReviewOrder:
        """
        Compute optimal review order using topological sort with priority ranking.

        Algorithm:
        1. Group files into independent components (disconnected subgraphs)
        2. Within each component, perform topological sort
        3. Assign priorities based on:
           - Dependency depth (files with no deps first)
           - File type (utilities before features, tests last)
           - Number of dependents (high-impact files first)
        4. Generate reasoning for each file's position
        """
        # Find connected components (groups of related files)
        components = self._find_connected_components()

        all_ordered_nodes = []

        for component in components:
            # Perform topological sort within this component
            ordered = self._topological_sort_component(component)

            # Assign priorities and generate reasoning
            self._assign_priorities_and_reasoning(ordered, component)

            all_ordered_nodes.extend(ordered)

        return ReviewOrder(ordered_files=all_ordered_nodes, dependency_groups=components)

    def _find_connected_components(self) -> list[set[str]]:
        """Find groups of files that are related by dependencies."""
        visited = set()
        components = []

        def dfs(file_path: str, component: set[str]):
            if file_path in visited:
                return
            visited.add(file_path)
            component.add(file_path)

            node = self.nodes[file_path]

            # Visit all dependencies (files this depends on)
            for dep in node.dependencies:
                if dep.target in self.nodes:
                    dfs(dep.target, component)

            # Visit all dependents (files that depend on this)
            for dependent in node.dependents:
                if dependent in self.nodes:
                    dfs(dependent, component)

        for file_path in self.files:
            if file_path not in visited:
                component = set()
                dfs(file_path, component)
                components.append(component)

        return components

    def _topological_sort_component(self, component: set[str]) -> list[FileNode]:
        """
        Topologically sort files within a component.

        Files are ordered so that dependencies come before dependents.
        """
        # Calculate in-degree for each file in component
        in_degree = {file_path: 0 for file_path in component}

        for file_path in component:
            node = self.nodes[file_path]
            for dep in node.dependencies:
                if dep.target in component:
                    in_degree[file_path] += 1

        # Kahn's algorithm with priority queue
        queue = deque()

        # Start with files that have no dependencies
        for file_path in component:
            if in_degree[file_path] == 0:
                queue.append(file_path)

        # Sort initial queue by priority
        queue = deque(sorted(queue, key=lambda f: self._get_sort_key(f)))

        ordered = []

        while queue:
            file_path = queue.popleft()
            ordered.append(self.nodes[file_path])

            # Reduce in-degree for all dependents
            for dependent in self.nodes[file_path].dependents:
                if dependent in component:
                    in_degree[dependent] -= 1
                    if in_degree[dependent] == 0:
                        queue.append(dependent)

            # Re-sort queue to maintain priority
            queue = deque(sorted(queue, key=lambda f: self._get_sort_key(f)))

        # Handle cycles (shouldn't happen in well-formed code, but be defensive)
        for file_path in component:
            if self.nodes[file_path] not in ordered:
                ordered.append(self.nodes[file_path])

        return ordered

    def _get_sort_key(self, file_path: str) -> tuple:
        """
        Get sort key for prioritizing files.

        Lower values = higher priority = review earlier.
        """
        node = self.nodes[file_path]

        # File type priority (lower = review earlier)
        type_priority = {
            FileType.CONFIG: 1,
            FileType.UTILITY: 2,
            FileType.MODEL: 3,
            FileType.CORE: 4,
            FileType.FEATURE: 5,
            FileType.TEST: 6,
            FileType.UNKNOWN: 4,
        }

        return (
            type_priority.get(node.file_type, 4),  # Type priority
            -len(node.dependents),  # More dependents = higher priority (negative for ascending sort)
            file_path,  # Alphabetical for stability
        )

    def _assign_priorities_and_reasoning(self, ordered_nodes: list[FileNode], component: set[str]):
        """Assign review priorities and generate reasoning for each file."""
        # Compute dependency depth (distance from root nodes)
        depth_map = self._compute_depths(component)

        for i, node in enumerate(ordered_nodes):
            node.review_priority = i
            node.reasoning = []

            # Reason 1: Dependency depth
            depth = depth_map.get(node.path, 0)
            if depth == 0:
                node.reasoning.append("Root file with no dependencies within this change set")
            else:
                node.reasoning.append(f"Depends on {depth} level(s) of other files")

            # Reason 2: File type
            if node.file_type != FileType.UNKNOWN:
                node.reasoning.append(f"File type: {node.file_type.value}")

            # Reason 3: Impact (number of dependents)
            num_dependents = len([d for d in node.dependents if d in component])
            if num_dependents > 0:
                node.reasoning.append(f"Used by {num_dependents} other file(s) in this change")

            # Reason 4: Specific dependencies
            deps_in_component = [dep for dep in node.dependencies if dep.target in component]
            if deps_in_component:
                # Group by target to avoid duplicates
                dep_by_target = {}
                for dep in deps_in_component:
                    if dep.target not in dep_by_target:
                        dep_by_target[dep.target] = []
                    dep_by_target[dep.target].append(dep)

                dep_details = []
                from pathlib import Path

                for target, deps in list(dep_by_target.items())[:3]:  # Show first 3 unique targets
                    target_name = Path(target).name
                    # Combine details from all dependency types for this target
                    all_details = ", ".join(dep.details for dep in deps if dep.details)
                    dep_details.append(f"{target_name} ({all_details})")

                if len(dep_by_target) <= 3:
                    node.reasoning.append(f"Depends on: {', '.join(dep_details)}")
                else:
                    node.reasoning.append(f"Depends on: {', '.join(dep_details)} and {len(dep_by_target) - 3} more")

            # Reason 5: Test files
            if node.file_type == FileType.TEST:
                # Find what this test is testing
                from pr_review_tool.models.dependency import DependencyType

                test_targets = [dep.target for dep in node.dependencies if dep.type == DependencyType.TEST_TARGET]
                if test_targets:
                    from pathlib import Path

                    target_names = [Path(t).name for t in test_targets]
                    node.reasoning.append(f"Tests: {', '.join(target_names)}")
                node.reasoning.append("Review after understanding the code it tests")

    def _compute_depths(self, component: set[str]) -> dict[str, int]:
        """Compute dependency depth for each file (distance from root nodes)."""
        depths = {}

        # Find root nodes (no dependencies within component)
        roots = []
        for file_path in component:
            node = self.nodes[file_path]
            deps_in_component = [dep for dep in node.dependencies if dep.target in component]
            if not deps_in_component:
                roots.append(file_path)
                depths[file_path] = 0

        # BFS from roots
        queue = deque(roots)
        while queue:
            file_path = queue.popleft()
            current_depth = depths[file_path]

            for dependent in self.nodes[file_path].dependents:
                if dependent in component:
                    # Update depth to maximum of all paths
                    new_depth = current_depth + 1
                    if dependent not in depths or depths[dependent] < new_depth:
                        depths[dependent] = new_depth
                        queue.append(dependent)

        return depths
