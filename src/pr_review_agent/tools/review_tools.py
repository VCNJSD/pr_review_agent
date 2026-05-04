"""Code review utility tools - callable by agents."""

from langchain.tools import tool
from typing import List, Tuple


@tool
def parse_diff(diff_content: str) -> str:
    """
    Parse a git diff into structured file-by-file sections.

    Args:
        diff_content: Raw git diff text

    Returns:
        Structured diff with clear file boundaries
    """
    if not diff_content.strip():
        return "No diff content provided."

    lines = diff_content.splitlines()
    output = []
    current_file = None

    for line in lines:
        if line.startswith("+++ b/"):
            current_file = line[6:]
            output.append(f"\n{'='*60}")
            output.append(f"FILE: {current_file}")
            output.append(f"{'='*60}")
        elif line.startswith("@@") and current_file:
            output.append(f"\n--- Hunk: {line}")
        elif current_file:
            output.append(line)

    return "\n".join(output) if current_file else diff_content


@tool
def extract_code_snippet(diff_content: str, file_path: str, target_line: int, context_lines: int = 5) -> str:
    """
    Extract code context around a specific line from a diff.

    Args:
        diff_content: Raw git diff text
        file_path: Target file path
        target_line: Target line number
        context_lines: Number of context lines

    Returns:
        Extracted code snippet
    """
    lines = diff_content.splitlines()
    in_target = False
    snippet = []
    current_line = 0
    current_file = ""

    for line in lines:
        if line.startswith("+++ b/"):
            current_file = line[6:]
            in_target = False
            current_line = 0
        elif line.startswith("@@"):
            parts = line.split()
            if len(parts) >= 2:
                added_part = parts[2] if parts[1].count(",") == 0 else parts[1]
                try:
                    start = int(added_part.split(",")[0].lstrip("+"))
                    current_line = start - 1
                except ValueError:
                    current_line = 0

        if current_file == file_path:
            if line.startswith("+") or line.startswith(" ") or line.startswith("-"):
                if line.startswith("+") or line.startswith(" "):
                    current_line += 1
                if abs(current_line - target_line) <= context_lines:
                    in_target = True
                    snippet.append(f"{'!' if current_line == target_line else ' '} {line}")

    if not snippet:
        return f"No code found around {file_path}:{target_line}"

    return "\n".join(snippet)
