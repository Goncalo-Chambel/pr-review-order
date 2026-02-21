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

        if len(review_order.dependency_groups) > 1:
            lines.append(f"**{len(review_order.dependency_groups)} independent groups of changes detected.**")
            lines.append("")

        current_group = 0
        files_in_current_group = review_order.dependency_groups[current_group] if review_order.dependency_groups else set()

        for i, node in enumerate(review_order.ordered_files, 1):
            # Check if we've moved to a new group
            if review_order.dependency_groups and node.path not in files_in_current_group:
                current_group += 1
                if current_group < len(review_order.dependency_groups):
                    files_in_current_group = review_order.dependency_groups[current_group]
                    lines.append("")
                    lines.append(f"## Group {current_group + 1} (Independent changes)")
                    lines.append("")

            lines.append(f"### {i}. `{node.path}`")
            lines.append("")
            lines.append(f"**Type:** {node.file_type.value}")
            lines.append("")

            if node.reasoning:
                lines.append("**Review reasoning:**")
                for reason in node.reasoning:
                    lines.append(f"- {reason}")
                lines.append("")

        return "\n".join(lines)
