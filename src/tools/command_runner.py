import subprocess
from pathlib import Path

_MAX_FILE_READ_BYTES = 8192
_MAX_FIND_RESULTS = 100
_MAX_GREP_OUTPUT_LINES = 50
_MAX_GIT_LOG_ENTRIES = 20


def _run(args: list[str], cwd: Path, timeout: int = 10) -> str:
    try:
        result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return ""


def _safe_child_path(repo_path: Path, relative: str) -> Path | None:
    try:
        resolved = (repo_path / relative).resolve()
        resolved.relative_to(repo_path.resolve())
        return resolved
    except (ValueError, OSError):
        return None


def execute_list_directory(repo_path: Path, path: str) -> str:
    target = _safe_child_path(repo_path, path)
    if not target or not target.is_dir():
        return f"Error: '{path}' is not a valid directory within the repository"
    output = _run(["ls", "-la", str(target)], repo_path)
    return output or "(empty directory)"


def execute_read_file(repo_path: Path, path: str) -> str:
    target = _safe_child_path(repo_path, path)
    if not target or not target.is_file():
        return f"Error: '{path}' is not a valid file within the repository"
    try:
        content = target.read_bytes()[:_MAX_FILE_READ_BYTES].decode("utf-8", errors="replace")
        return content or "(empty file)"
    except OSError as e:
        return f"Error reading file: {e}"


def execute_find_files(repo_path: Path, pattern: str, max_depth: int = 4) -> str:
    max_depth = min(max(1, max_depth), 6)
    output = _run(
        ["find", ".", "-not", "-path", "./.git/*", "-maxdepth", str(max_depth), "-name", pattern, "-type", "f"],
        repo_path,
    )
    if not output:
        return f"No files matching '{pattern}' found"
    lines = output.splitlines()[:_MAX_FIND_RESULTS]
    return "\n".join(lines)


def execute_grep(repo_path: Path, pattern: str, file_pattern: str = "*", search_path: str = ".") -> str:
    target = _safe_child_path(repo_path, search_path)
    if not target:
        return f"Error: '{search_path}' is outside the repository"
    output = _run(
        ["grep", "-r", f"--include={file_pattern}", "-h", "--max-count=3", pattern, str(target)],
        repo_path,
    )
    if not output:
        return f"No matches for '{pattern}' in {file_pattern} files"
    unique_lines = list(dict.fromkeys(line.strip() for line in output.splitlines() if line.strip()))
    return "\n".join(unique_lines[:_MAX_GREP_OUTPUT_LINES])


def execute_git_log(repo_path: Path, count: int = 10) -> str:
    count = min(max(1, count), _MAX_GIT_LOG_ENTRIES)
    output = _run(
        ["git", "log", f"--max-count={count}", "--pretty=format:%h %ad %s", "--date=short"],
        repo_path,
    )
    return output or "No git history found (not a git repo or no commits)"


def execute_git_remote(repo_path: Path) -> str:
    remotes = _run(["git", "remote", "-v"], repo_path)
    if not remotes:
        return "No remotes configured"
    branch = _run(["git", "branch", "--show-current"], repo_path)
    lines = [remotes]
    if branch:
        lines.append(f"\nCurrent branch: {branch}")
    return "\n".join(lines)


def execute_read_file_range(repo_path: Path, path: str, start_line: int, end_line: int) -> str:
    target = _safe_child_path(repo_path, path)
    if not target or not target.is_file():
        return f"Error: '{path}' is not a valid file within the repository"
    try:
        all_lines = target.read_text(errors="replace").splitlines()
        start = max(0, start_line - 1)
        end = min(len(all_lines), end_line)
        selected = all_lines[start:end]
        if not selected:
            return f"No lines in range {start_line}–{end_line} (file has {len(all_lines)} lines)"
        return "\n".join(f"{start_line + i}: {line}" for i, line in enumerate(selected))
    except OSError as e:
        return f"Error reading file: {e}"


def execute_check_tool_installed(tool_name: str) -> str:
    output = _run(["which", tool_name], Path("/"))
    if output:
        version = _run([tool_name, "--version"], Path("/"), timeout=5)
        return f"{tool_name}: found at {output}" + (f"\n{version.splitlines()[0]}" if version else "")
    return f"{tool_name}: not found"


def execute_count_files_by_extension(repo_path: Path) -> str:
    output = _run(
        ["bash", "-c", "find . -not -path './.git/*' -type f | sed 's/.*\\.//' | sort | uniq -c | sort -rn | head -30"],
        repo_path,
    )
    return output or "Could not count files"
