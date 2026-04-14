from pathlib import Path

from src.tools.command_runner import (
    execute_check_tool_installed,
    execute_count_files_by_extension,
    execute_find_files,
    execute_git_log,
    execute_git_remote,
    execute_grep,
    execute_list_directory,
    execute_read_file,
    execute_read_file_range,
)
from src.tools.file_writer import (
    execute_patch_file,
    execute_write_file,
    prepare_patch_file,
    prepare_write_file,
)

STATE_TOOLS = {"save_note"}
WRITE_TOOLS = {"write_file", "patch_file"}

DEFINITIONS: list[dict] = [
    {
        "name": "save_note",
        "description": (
            "Persist a finding about this repository for future sessions. "
            "Call this whenever you discover something worth remembering — tech stack, env vars, "
            "architecture decisions, key files, deployment requirements, etc. "
            "Future sessions will load these notes and won't need to re-investigate."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "key": {
                    "type": "string",
                    "description": "Short label for this finding, e.g. 'tech_stack', 'env_vars', 'architecture', 'key_files', 'deployment'",
                },
                "value": {
                    "type": "string",
                    "description": "The finding to save. Be specific and complete.",
                },
            },
            "required": ["key", "value"],
        },
    },
    {
        "name": "list_directory",
        "description": "List files and directories at a path within the repository. Use '.' for the root.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path from repo root, e.g. '.' or 'src'"},
            },
            "required": ["path"],
        },
    },
    {
        "name": "read_file",
        "description": "Read the contents of a file (up to 8KB). Use for package manifests, config files, lockfiles, source files.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path to file from repo root"},
            },
            "required": ["path"],
        },
    },
    {
        "name": "find_files",
        "description": "Find files matching a filename pattern within the repository.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "description": "Filename pattern, e.g. '*.py', 'package.json', '*.toml'"},
                "max_depth": {"type": "integer", "description": "Maximum directory depth to search (1–6, default 4)"},
            },
            "required": ["pattern"],
        },
    },
    {
        "name": "grep_files",
        "description": "Search for a regex pattern inside files within the repository.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "description": "Regex or literal string to search for"},
                "file_pattern": {"type": "string", "description": "Glob to restrict which files are searched, e.g. '*.py' (default '*')"},
                "path": {"type": "string", "description": "Subdirectory to search in, relative to repo root (default '.')"},
            },
            "required": ["pattern"],
        },
    },
    {
        "name": "git_log",
        "description": "Show recent git commit history. Useful for understanding project activity, last changes, and contributors.",
        "input_schema": {
            "type": "object",
            "properties": {
                "count": {"type": "integer", "description": "Number of commits to show (1–20, default 10)"},
            },
        },
    },
    {
        "name": "git_remote",
        "description": "Show git remote URLs and the current branch. Useful for identifying the origin repo and deployment targets.",
        "input_schema": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "read_file_range",
        "description": "Read a specific line range from a file. Use when you need a section of a large file without loading the whole thing.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path to file from repo root"},
                "start_line": {"type": "integer", "description": "First line to read (1-indexed)"},
                "end_line": {"type": "integer", "description": "Last line to read (inclusive)"},
            },
            "required": ["path", "start_line", "end_line"],
        },
    },
    {
        "name": "check_tool_installed",
        "description": "Check whether a CLI tool is available in the environment (e.g. node, python, docker, go, cargo). Returns the path and version if found.",
        "input_schema": {
            "type": "object",
            "properties": {
                "tool_name": {"type": "string", "description": "Name of the tool to check, e.g. 'node', 'python3', 'docker'"},
            },
            "required": ["tool_name"],
        },
    },
    {
        "name": "count_files_by_extension",
        "description": "Count files in the repository grouped by extension. Useful for understanding the codebase composition at a glance.",
        "input_schema": {
            "type": "object",
            "properties": {},
        },
    },
]

WRITE_TOOL_DEFINITIONS: list[dict] = [
    {
        "name": "write_file",
        "description": (
            "Write complete content to a file. Use for creating new files (Dockerfiles, CI configs, etc.). "
            "For modifying existing files, prefer patch_file to avoid unintentional overwrites. "
            "The user will review a full diff before the write is applied."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Relative path from repo root, e.g. 'Dockerfile' or '.github/workflows/deploy.yml'",
                },
                "content": {
                    "type": "string",
                    "description": "Complete file content to write",
                },
            },
            "required": ["path", "content"],
        },
    },
    {
        "name": "patch_file",
        "description": (
            "Replace an exact string in an existing file. "
            "old_string must match the current file content exactly and must be unique within the file — "
            "include enough surrounding lines to make it unambiguous. "
            "Always read the file first. The user will review a diff before the change is applied."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Relative path to the file from repo root",
                },
                "old_string": {
                    "type": "string",
                    "description": "Exact text to find and replace. Must appear exactly once in the file.",
                },
                "new_string": {
                    "type": "string",
                    "description": "Replacement text",
                },
            },
            "required": ["path", "old_string", "new_string"],
        },
    },
]


def dispatch(repo_path: Path, tool_name: str, tool_input: dict) -> str:
    if tool_name == "list_directory":
        return execute_list_directory(repo_path, tool_input.get("path", "."))
    if tool_name == "read_file":
        return execute_read_file(repo_path, tool_input.get("path", ""))
    if tool_name == "find_files":
        return execute_find_files(repo_path, tool_input.get("pattern", "*"), tool_input.get("max_depth", 4))
    if tool_name == "grep_files":
        return execute_grep(
            repo_path,
            tool_input.get("pattern", ""),
            tool_input.get("file_pattern", "*"),
            tool_input.get("path", "."),
        )
    if tool_name == "git_log":
        return execute_git_log(repo_path, tool_input.get("count", 10))
    if tool_name == "git_remote":
        return execute_git_remote(repo_path)
    if tool_name == "read_file_range":
        return execute_read_file_range(
            repo_path,
            tool_input.get("path", ""),
            tool_input.get("start_line", 1),
            tool_input.get("end_line", 50),
        )
    if tool_name == "check_tool_installed":
        return execute_check_tool_installed(tool_input.get("tool_name", ""))
    if tool_name == "count_files_by_extension":
        return execute_count_files_by_extension(repo_path)
    return f"Unknown tool: {tool_name}"


def dispatch_write(repo_path: Path, tool_name: str, tool_input: dict) -> str:
    """
    Handles write_file and patch_file: computes diff, shows it, gets approval, then writes.
    Returns a result string for the tool_result message.
    """
    from src.terminal.command_approval import prompt_write_approval
    from src.terminal.display import display_write_diff

    if tool_name == "write_file":
        path = tool_input.get("path", "")
        content = tool_input.get("content", "")
        diff, is_new, error = prepare_write_file(repo_path, path, content)
        if error:
            return f"Error: {error}"
        display_write_diff(path, diff, is_new)
        if not prompt_write_approval(path):
            return "User declined the write."
        return execute_write_file(repo_path, path, content)

    if tool_name == "patch_file":
        path = tool_input.get("path", "")
        old_string = tool_input.get("old_string", "")
        new_string = tool_input.get("new_string", "")
        diff, error = prepare_patch_file(repo_path, path, old_string, new_string)
        if error:
            return f"Error: {error}"
        display_write_diff(path, diff, is_new=False)
        if not prompt_write_approval(path):
            return "User declined the patch."
        return execute_patch_file(repo_path, path, old_string, new_string)

    return f"Unknown write tool: {tool_name}"
