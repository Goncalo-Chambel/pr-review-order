"""Python analyzer that uses GitHub API instead of git operations."""

import ast
from pathlib import Path

from pr_review_tool.models.dependency import Dependency, DependencyType
from pr_review_tool.models.file_node import FileType
from pr_review_tool.utils.github_api import GitHubAPI


class GitHubPythonAnalyzer:
    """
    Analyzes Python files using GitHub API - no cloning needed.

    Fetches file content directly from GitHub API.
    """

    def __init__(self, owner: str, repo: str, ref: str):
        """
        Initialize the analyzer.

        Args:
            owner: GitHub repository owner
            repo: Repository name
            ref: Git reference (branch, commit) to analyze
        """
        self.owner = owner
        self.repo = repo
        self.ref = ref
        self.api = GitHubAPI()

    def extract_dependencies(self, file_path: str, all_files: set[str]) -> set[Dependency]:
        """
        Extract dependencies from a Python file using GitHub API.

        Args:
            file_path: Relative path to the file within the repo
            all_files: Set of all changed file paths to check against

        Returns:
            Set of dependencies found
        """
        # Get file content from GitHub API
        content = self.api.get_file_content(self.owner, self.repo, file_path, self.ref)
        if content is None:
            return set()

        dependencies = set()

        try:
            tree = ast.parse(content, filename=file_path)
        except SyntaxError:
            return dependencies

        # Extract imports
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    module_path = self._resolve_import_to_file(alias.name, file_path, all_files)
                    if module_path:
                        dependencies.add(
                            Dependency(
                                source=file_path,
                                target=module_path,
                                type=DependencyType.IMPORT,
                                details=f"imports {alias.name}",
                            )
                        )

            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    module_path = self._resolve_import_to_file(node.module, file_path, all_files, node.level)
                    if module_path:
                        imported_names = ", ".join(alias.name for alias in node.names)
                        dependencies.add(
                            Dependency(
                                source=file_path,
                                target=module_path,
                                type=DependencyType.IMPORT,
                                details=f"imports {imported_names}",
                            )
                        )

        # Identify test targets
        if "test" in Path(file_path).name.lower():
            for other_file in all_files:
                if other_file != file_path and "test" not in Path(other_file).name.lower():
                    # Check if test file mentions the other file's name
                    file_stem = Path(other_file).stem
                    if file_stem in content:
                        dependencies.add(
                            Dependency(
                                source=file_path,
                                target=other_file,
                                type=DependencyType.TEST_TARGET,
                                details=f"tests {other_file}",
                            )
                        )

        return dependencies

    def classify_file_type(self, file_path: str) -> FileType:
        """
        Classify the type of file based on its path and content.

        Args:
            file_path: Relative path to the file

        Returns:
            FileType classification
        """
        path = Path(file_path)
        name_lower = path.name.lower()
        parts = path.parts

        # Test files
        if "test" in name_lower or any("test" in part.lower() for part in parts):
            return FileType.TEST

        # Config files
        if name_lower in ("config.py", "settings.py", "constants.py", "setup.py", "conftest.py", "__init__.py"):
            return FileType.CONFIG

        # Utility files
        if "util" in name_lower or "helper" in name_lower or "common" in name_lower:
            return FileType.UTILITY

        # Model files
        if "model" in name_lower or "schema" in name_lower or "entity" in name_lower:
            return FileType.MODEL

        # Core files (services, handlers, controllers, or explicitly named core.py)
        if any(keyword in name_lower for keyword in ["service", "handler", "controller", "manager", "processor", "core."]):
            return FileType.CORE

        # Feature files (views, routers, endpoints, or explicitly named feature.py)
        if any(keyword in name_lower for keyword in ["view", "router", "endpoint", "api", "route", "feature."]):
            return FileType.FEATURE

        # Check directory structure
        for part in parts:
            part_lower = part.lower()
            if part_lower in ("utils", "helpers", "common"):
                return FileType.UTILITY
            elif part_lower in ("models", "schemas", "entities"):
                return FileType.MODEL
            elif part_lower in ("services", "core", "handlers"):
                return FileType.CORE
            elif part_lower in ("views", "routers", "api", "endpoints"):
                return FileType.FEATURE

        return FileType.UNKNOWN

    def _resolve_import_to_file(
        self, module_name: str, current_file: str, all_files: set[str], level: int = 0
    ) -> str | None:
        """
        Resolve an import statement to a file path.

        Args:
            module_name: The imported module name
            current_file: Path to the current file
            all_files: Set of all changed files
            level: Import level (0 for absolute, >0 for relative)

        Returns:
            File path if found in all_files, None otherwise
        """
        if level > 0:
            # Relative import
            current_dir = Path(current_file).parent
            for _ in range(level - 1):
                current_dir = current_dir.parent

            if module_name:
                module_path = current_dir / module_name.replace(".", "/")
            else:
                module_path = current_dir
        else:
            # Absolute import
            module_path = Path(module_name.replace(".", "/"))

        # Try with .py extension
        potential_file = str(module_path) + ".py"
        if potential_file in all_files:
            return potential_file

        # Try as package (__init__.py)
        potential_init = str(module_path / "__init__.py")
        if potential_init in all_files:
            return potential_init

        # Try as sibling file (same directory as current file)
        # This handles imports like "from module_a import ..." when both files are in same directory
        current_dir = Path(current_file).parent
        sibling_path = current_dir / (module_name.replace(".", "/") + ".py")
        if str(sibling_path) in all_files:
            return str(sibling_path)

        # Try sibling package
        sibling_init = current_dir / module_name.replace(".", "/") / "__init__.py"
        if str(sibling_init) in all_files:
            return str(sibling_init)

        # Try from parent directories (walk up the tree)
        # This handles imports like "from models.response_models" from backend/routers/etl_apis.py
        # which should resolve to backend/models/response_models.py
        current_dir = Path(current_file).parent
        for i in range(len(current_dir.parts)):
            if i == 0:
                ancestor = current_dir.parent
            else:
                ancestor = Path(*current_dir.parts[:len(current_dir.parts)-i])

            # Try .py file
            candidate_file = ancestor / (module_name.replace(".", "/") + ".py")
            if str(candidate_file) in all_files:
                return str(candidate_file)

            # Try __init__.py
            candidate_init = ancestor / module_name.replace(".", "/") / "__init__.py"
            if str(candidate_init) in all_files:
                return str(candidate_init)

        return None
