"""Console output formatter."""

from pr_review_tool.models.file_node import FileType
from pr_review_tool.models.review_order import ReviewOrder


class ConsoleFormatter:
    """Formats review order for console output."""

    FILE_TYPE_SYMBOLS = {
        FileType.UTILITY: "🔧",
        FileType.MODEL: "📦",
        FileType.CORE: "⚙️",
        FileType.FEATURE: "✨",
        FileType.TEST: "🧪",
        FileType.CONFIG: "⚙️",
        FileType.UNKNOWN: "📄",
    }

    @staticmethod
    def format(review_order: ReviewOrder, show_details: bool = True) -> str:
        """Format review order for console output."""
        lines = []
        lines.append("=" * 80)
        lines.append("PR REVIEW ORDER")
        lines.append("=" * 80)
        lines.append("")

        if len(review_order.dependency_groups) > 1:
            lines.append(f"Found {len(review_order.dependency_groups)} independent groups of changes:")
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
                    lines.append("-" * 80)
                    lines.append(f"GROUP {current_group + 1} (Independent changes)")
                    lines.append("-" * 80)
                    lines.append("")

            # File header
            lines.append(f"{i}. {node.path}")

            if show_details:
                # File type badge
                symbol = ConsoleFormatter.FILE_TYPE_SYMBOLS.get(node.file_type, "📄")
                lines.append(f"   {symbol} {node.file_type.value.title()}")

                # Reasoning
                if node.reasoning:
                    lines.append("   Why review at this position:")
                    for reason in node.reasoning:
                        lines.append(f"   • {reason}")

                lines.append("")

        lines.append("=" * 80)
        lines.append(f"Total files to review: {len(review_order.ordered_files)}")
        lines.append("=" * 80)

        return "\n".join(lines)
