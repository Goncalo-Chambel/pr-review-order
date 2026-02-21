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

            lines.append("")
            if multiple_groups:
                lines.append(f"Group {group_idx + 1}")
                lines.append("")

            for node in group_nodes:
                lines.append(f"{file_number}. {node.path}")

                if show_details:
                    symbol = ConsoleFormatter.FILE_TYPE_SYMBOLS.get(node.file_type, "📄")
                    lines.append(f"   {symbol} {node.file_type.value.title()}")

                    if node.reasoning:
                        lines.append("   Why review at this position:")
                        for reason in node.reasoning:
                            lines.append(f"   • {reason}")

                    lines.append("")

                file_number += 1

        lines.append("")
        lines.append("=" * 80)
        lines.append(f"Total files to review: {len(review_order.ordered_files)}")
        lines.append("=" * 80)

        return "\n".join(lines)
