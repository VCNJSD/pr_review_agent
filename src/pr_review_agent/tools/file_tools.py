"""Local file operation tools - callable by agents."""

from langchain.tools import tool


@tool
def read_local_file(file_path: str) -> str:
    """
    Read the content of a local file.

    Args:
        file_path: Absolute path to the file

    Returns:
        File content as string
    """
    try:
        with open(file_path, encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"Failed to read file: {e}"


@tool
def write_local_file(file_path: str, content: str) -> str:
    """
    Write content to a local file.

    Args:
        file_path: Absolute path to the file
        content: Content to write

    Returns:
        Operation result
    """
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Written to {file_path}"
    except Exception as e:
        return f"Failed to write file: {e}"
