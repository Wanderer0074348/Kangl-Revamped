from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm
from rich.table import Table
from rich.text import Text

_console = Console()


def _shell_equivalent(tool_name: str, tool_input: dict) -> str:
    if tool_name == "list_directory":
        return f"ls -la {tool_input.get('path', '.')}"
    if tool_name == "read_file":
        return f"cat {tool_input.get('path', '')}"
    if tool_name == "read_file_range":
        return f"sed -n '{tool_input.get('start_line', 1)},{tool_input.get('end_line', 50)}p' {tool_input.get('path', '')}"
    if tool_name == "find_files":
        pattern = tool_input.get("pattern", "*")
        depth = tool_input.get("max_depth", 4)
        return f"find . -name '{pattern}' -maxdepth {depth} -not -path './.git/*' -type f"
    if tool_name == "grep_files":
        pattern = tool_input.get("pattern", "")
        file_pattern = tool_input.get("file_pattern", "*")
        path = tool_input.get("path", ".")
        return f"grep -r '{pattern}' --include='{file_pattern}' {path}"
    if tool_name == "git_log":
        return f"git log --max-count={tool_input.get('count', 10)} --pretty=format:'%h %ad %s' --date=short"
    if tool_name == "git_remote":
        return "git remote -v && git branch --show-current"
    if tool_name == "check_tool_installed":
        return f"which {tool_input.get('tool_name', '')} && {tool_input.get('tool_name', '')} --version"
    if tool_name == "count_files_by_extension":
        return "find . -not -path './.git/*' -type f | sed 's/.*\\.//'" + " | sort | uniq -c | sort -rn"
    if tool_name == "write_file":
        return f"(write to {tool_input.get('path', '')})"
    if tool_name == "patch_file":
        return f"(patch {tool_input.get('path', '')})"
    if tool_name == "run_command":
        return tool_input.get("command", "")
    return str(tool_input)


def _format_args(tool_input: dict) -> str:
    parts = []
    for k, v in tool_input.items():
        parts.append(f'{k}="{v}"' if isinstance(v, str) else f"{k}={v}")
    return ", ".join(parts)


def prompt_plan_approval() -> tuple[bool, str]:
    """Returns (approved, feedback). If rejected, feedback contains the user's instructions."""
    try:
        approved = Confirm.ask("  Proceed with this plan?", default=True)
        if approved:
            return True, ""
        from rich.prompt import Prompt
        feedback = Prompt.ask("  What would you like to change?")
        return False, feedback
    except (EOFError, KeyboardInterrupt):
        return False, "User cancelled."


def prompt_write_approval(path: str) -> bool:
    _console.print()
    _console.print(Panel(
        Text(f"  Apply the changes above to [cyan]{path}[/cyan]?", style="yellow"),
        title="[bold yellow]Write to disk[/bold yellow]",
        border_style="yellow",
        expand=False,
    ))
    try:
        return Confirm.ask("  Apply?", default=True)
    except (EOFError, KeyboardInterrupt):
        return False


def prompt_tool_call_approval(tool_name: str, tool_input: dict) -> bool:
    shell_cmd = _shell_equivalent(tool_name, tool_input)
    args_str = _format_args(tool_input)

    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    table.add_column("key", style="bold dim", width=10)
    table.add_column("value")

    table.add_row("tool", Text(f"{tool_name}({args_str})", style="bold cyan"))
    table.add_row("runs", Text(shell_cmd, style="dim"))

    _console.print()
    _console.print(Panel(table, title="[bold]AI wants to run[/bold]", border_style="yellow", expand=False))

    try:
        return Confirm.ask("  Allow?", default=True)
    except (EOFError, KeyboardInterrupt):
        return False
