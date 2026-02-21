"""Markdown output formatter."""

from pr_review_tool.models.review_order import ReviewOrder


class MarkdownFormatter:
    """Formats review order as Markdown."""

    @staticmethod
    def format(review_order: ReviewOrder) -> str:
        """Format review order as Markdown."""
        lines = []
        lines.append("# PR Review Order")
        lines.append("")
        lines.append("This order ensures that dependencies are reviewed before the code that uses them.")
        lines.append("")

        multiple_groups = len(review_order.dependency_groups) > 1

        # Build groups: map each file to its group index
        file_to_group = {}
        for group_idx, group_files in enumerate(review_order.dependency_groups):
            for file_path in group_files:
                file_to_group[file_path] = group_idx

        # Organize ordered files into groups
        groups: list[list] = [[] for _ in review_order.dependency_groups]
        for node in review_order.ordered_files:
            group_idx = file_to_group.get(node.path, 0)
            groups[group_idx].append(node)

        file_number = 1
        for group_idx, group_nodes in enumerate(groups):
            if not group_nodes:
                continue

            if multiple_groups:
                lines.append(f"## Group {group_idx + 1}")
                lines.append("")

            for node in group_nodes:
                lines.append(f"### {file_number}. `{node.path}`")
                lines.append("")
                lines.append(f"**Type:** {node.file_type.value}")
                lines.append("")

                if node.reasoning:
                    lines.append("**Review reasoning:**")
                    for reason in node.reasoning:
                        lines.append(f"- {reason}")
                    lines.append("")

                file_number += 1

        return "\n".join(lines)
