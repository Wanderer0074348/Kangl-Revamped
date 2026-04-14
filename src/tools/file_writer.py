import difflib
from pathlib import Path

from src.tools.command_runner import _safe_child_path

_MAX_OVERWRITE_BYTES = 256 * 1024


def compute_diff(path: str, old_content: str, new_content: str) -> str:
    old_lines = old_content.splitlines(keepends=True)
    new_lines = new_content.splitlines(keepends=True)
    diff = difflib.unified_diff(
        old_lines,
        new_lines,
        fromfile=f"a/{path}",
        tofile=f"b/{path}",
        lineterm="",
    )
    return "".join(diff)


def prepare_write_file(
    repo_path: Path, path: str, content: str
) -> tuple[str, bool, str | None]:
    """
    Returns (diff, is_new_file, error).
    Caller must show the diff and get approval before calling execute_write_file.
    """
    target = _safe_child_path(repo_path, path)
    if not target:
        return "", False, f"'{path}' is outside the repository"

    if target.exists() and not target.is_file():
        return "", False, f"'{path}' exists but is not a file"

    is_new = not target.exists()
    old_content = ""

    if not is_new:
        try:
            size = target.stat().st_size
            if size > _MAX_OVERWRITE_BYTES:
                return "", False, f"'{path}' is {size // 1024}KB — too large to overwrite safely. Use patch_file for targeted edits."
            old_content = target.read_text(errors="replace")
        except OSError as e:
            return "", False, f"Error reading existing file: {e}"

    diff = compute_diff(path, old_content, content)
    if not diff:
        return "", is_new, "No changes — content is identical to the existing file"

    return diff, is_new, None


def execute_write_file(repo_path: Path, path: str, content: str) -> str:
    target = _safe_child_path(repo_path, path)
    if not target:
        return f"Error: '{path}' is outside the repository"
    try:
        existed = target.exists()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
        return f"File {'updated' if existed else 'created'}: {path}"
    except OSError as e:
        return f"Error writing file: {e}"


def prepare_patch_file(
    repo_path: Path, path: str, old_string: str, new_string: str
) -> tuple[str, str | None]:
    """
    Returns (diff, error).
    Caller must show the diff and get approval before calling execute_patch_file.
    """
    target = _safe_child_path(repo_path, path)
    if not target:
        return "", f"'{path}' is outside the repository"
    if not target.is_file():
        return "", f"'{path}' does not exist or is not a file"

    try:
        current = target.read_text(errors="replace")
    except OSError as e:
        return "", f"Error reading file: {e}"

    count = current.count(old_string)
    if count == 0:
        return "", f"old_string not found in '{path}' — read the file first to get the exact content"
    if count > 1:
        return "", f"old_string appears {count} times in '{path}' — provide more context to make it unique"

    new_content = current.replace(old_string, new_string, 1)
    diff = compute_diff(path, current, new_content)
    return diff, None


def execute_patch_file(repo_path: Path, path: str, old_string: str, new_string: str) -> str:
    target = _safe_child_path(repo_path, path)
    if not target or not target.is_file():
        return f"Error: '{path}' does not exist or is not a file"
    try:
        current = target.read_text(errors="replace")
        if old_string not in current:
            return f"Error: old_string not found in '{path}'"
        if current.count(old_string) > 1:
            return f"Error: old_string is not unique in '{path}'"
        target.write_text(current.replace(old_string, new_string, 1))
        return f"File patched: {path}"
    except OSError as e:
        return f"Error patching file: {e}"
