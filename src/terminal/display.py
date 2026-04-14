from pathlib import Path

from rich import box
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text
from rich.tree import Tree

from src.models.detection_result import DetectionResult
from src.models.project_state import ProjectState
from src.models.requirements_manifest import ArchitectureRecommendation, QUESTION_TEXT, QuestionAnswer

console = Console()

_CONFIDENCE_BANDS = [
    (0.80, "green", "High"),
    (0.50, "yellow", "Medium"),
    (0.0, "red", "Low"),
]

_CATEGORY_LABELS: dict[str, str] = {
    "web-framework": "Web Framework",
    "api-framework": "API Framework",
    "static-site": "Static Site Generator",
    "mobile": "Mobile Application",
    "desktop-app": "Desktop Application",
    "library-or-cli": "Library / CLI",
    "data-science": "Data Science / ML",
    "infrastructure": "Infrastructure",
    "documentation": "Documentation Site",
    "cms": "Content Management System",
    "unknown": "Unknown",
}

_METHOD_LABELS: dict[str, str] = {
    "signature": "file signature analysis",
    "ai": "AI analysis (Claude Haiku)",
    "ai-adaptive": "AI analysis with tool use (Claude Haiku)",
    "none": "no match found",
}

_COMMANDS: list[tuple[str, str]] = [
    ("/detect",   "Detect framework and language via signature scan + AI fallback"),
    ("/scan",     "Scan and display the repository directory tree"),
    ("/analyze",  "Run full DevOps requirements analysis (6 questions → architecture recommendation)"),
    ("/generate", "Generate deployment artifacts (Dockerfile, compose, CI) and verify they build"),
    ("/verify",   "Verify existing deployment artifacts without modifying anything"),
    ("/info",     "Show everything known about the current project"),
    ("/help",     "Show this help"),
    ("/exit",     "Exit"),
]


def _format_confidence(confidence: float) -> tuple[str, str]:
    for threshold, color, label in _CONFIDENCE_BANDS:
        if confidence >= threshold:
            return color, f"{label} ({confidence:.0%})"
    return "red", "None (0%)"


def display_detection_result(result: DetectionResult, verbose: bool = False) -> None:
    color, confidence_str = _format_confidence(result.confidence)
    category_label = _CATEGORY_LABELS.get(result.category, result.category)
    method_label = _METHOD_LABELS.get(result.detection_method, result.detection_method)

    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    table.add_column("key", style="bold dim", width=18)
    table.add_column("value")

    table.add_row("Framework", Text(result.framework, style=f"bold {color}"))
    table.add_row("Language", result.language)
    table.add_row("Category", category_label)
    table.add_row("Confidence", Text(confidence_str, style=color))
    table.add_row("Package manager", result.package_manager or "—")
    table.add_row("Detected via", method_label)

    if result.evidence:
        evidence_lines = "\n".join(f"  ✓ {e}" for e in result.evidence)
        table.add_row("Evidence", evidence_lines)

    if result.alternative_frameworks:
        table.add_row("Also considered", ", ".join(result.alternative_frameworks))

    console.print(Panel(table, title="[bold]Repository Detection[/bold]", border_style="dim"))


def display_repl_header(project_name: str, repo_path: Path, is_new: bool) -> None:
    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    table.add_column("key", style="bold dim", width=10)
    table.add_column("value")

    table.add_row("project", Text(project_name, style="bold cyan"))
    table.add_row("path", str(repo_path))
    table.add_row("status", "new project" if is_new else "loaded from cache")

    console.print()
    console.print(Panel(table, title="[bold]kangl[/bold]", border_style="cyan"))
    console.print("[dim]Type [bold]/help[/bold] to see available commands.[/dim]")


def display_help() -> None:
    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    table.add_column("cmd", style="bold cyan", width=12)
    table.add_column("description", style="dim")

    for cmd, desc in _COMMANDS:
        table.add_row(cmd, desc)

    console.print(Panel(table, title="[bold]Commands[/bold]", border_style="dim"))


def display_project_info(state: ProjectState) -> None:
    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    table.add_column("key", style="bold dim", width=16)
    table.add_column("value")

    table.add_row("Name", state.name)
    table.add_row("Repo path", state.repo_path)
    table.add_row("Created", state.created_at[:19].replace("T", " "))
    table.add_row("Updated", state.updated_at[:19].replace("T", " "))

    if state.detection:
        d = state.detection
        color, confidence_str = _format_confidence(d.get("confidence", 0.0))
        table.add_row("Framework", Text(d.get("framework", "—"), style=f"bold {color}"))
        table.add_row("Language", d.get("language", "—"))
        table.add_row("Confidence", Text(confidence_str, style=color))
        table.add_row("Detected via", _METHOD_LABELS.get(d.get("detection_method", ""), "—"))
    else:
        table.add_row("Framework", Text("not detected yet", style="dim"))

    if state.dir_structure:
        table.add_row("Files scanned", str(len(state.dir_structure)))
    else:
        table.add_row("Files scanned", Text("not scanned yet", style="dim"))

    console.print(Panel(table, title="[bold]Project Info[/bold]", border_style="dim"))


_CONFIDENCE_COLORS = {"high": "green", "medium": "yellow", "low": "red"}


def display_analysis_start() -> None:
    console.print()
    console.print(Rule("[bold cyan]DevOps Requirements Analysis[/bold cyan]", style="cyan"))
    console.print("[dim]Working through 6 questions. Approve commands as needed.[/dim]")
    console.print()


def display_question_answer(answer: QuestionAnswer, num: int, total: int) -> None:
    question_text = QUESTION_TEXT.get(answer.question_id, answer.question_id)
    confidence_color = _CONFIDENCE_COLORS.get(answer.confidence, "white")

    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    table.add_column("key", style="bold dim", width=14)
    table.add_column("value")

    table.add_row("Answer", answer.summary)
    table.add_row("Confidence", Text(answer.confidence, style=f"bold {confidence_color}"))

    if answer.details:
        details_lines = "\n".join(f"{k}: {v}" for k, v in answer.details.items())
        table.add_row("Details", details_lines)

    if answer.gaps:
        table.add_row("Gaps", "\n".join(f"  • {g}" for g in answer.gaps))

    title = f"[bold]Q{num}/{total} — {answer.question_id}[/bold]  [dim]{question_text[:60]}...[/dim]" \
        if len(question_text) > 60 else f"[bold]Q{num}/{total} — {answer.question_id}[/bold]  [dim]{question_text}[/dim]"

    console.print(Panel(table, title=title, border_style=confidence_color))


def display_architecture_recommendation(rec: ArchitectureRecommendation) -> None:
    console.print()
    console.print(Rule("[bold green]Architecture Recommendation[/bold green]", style="green"))
    console.print()
    console.print(f"[bold cyan]Strategy:[/bold cyan] {rec.deployment_strategy}")
    console.print()
    console.print(Markdown(rec.recommendation))

    if rec.key_considerations:
        console.print()
        console.print("[bold]Key considerations:[/bold]")
        for item in rec.key_considerations:
            console.print(f"  [dim]•[/dim] {item}")

    if rec.immediate_action_items:
        console.print()
        console.print("[bold]Immediate action items:[/bold]")
        for i, item in enumerate(rec.immediate_action_items, 1):
            console.print(f"  [cyan]{i}.[/cyan] {item}")

    console.print()
    console.print(Rule(style="green"))


def display_write_diff(path: str, diff: str, is_new: bool) -> None:
    text = Text()
    for line in diff.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            text.append(line + "\n", style="green")
        elif line.startswith("-") and not line.startswith("---"):
            text.append(line + "\n", style="red")
        elif line.startswith("@@"):
            text.append(line + "\n", style="cyan")
        elif line.startswith(("+++", "---")):
            text.append(line + "\n", style="bold dim")
        else:
            text.append(line + "\n", style="dim")
    label = "New file" if is_new else "Changes"
    console.print(Panel(text, title=f"[bold yellow]{label}: {path}[/bold yellow]", border_style="yellow"))


def display_tool_result(tool_name: str, result: str) -> None:
    lines = result.splitlines()
    preview = "\n".join(lines[:40])
    truncated = len(lines) > 40
    text = Text(preview + ("\n[…truncated]" if truncated else ""), style="dim")
    console.print(Panel(text, title=f"[dim]← {tool_name}[/dim]", border_style="dim", padding=(0, 1)))


def display_generation_plan(
    proposed_files: list[dict],
    open_questions: list[str],
    architecture_assumptions: list[str],
) -> None:
    console.print()
    table = Table(box=box.SIMPLE, show_header=True, padding=(0, 2))
    table.add_column("artifact", style="bold", width=32)
    table.add_column("decision", width=8)
    table.add_column("reason / evidence")

    for f in proposed_files:
        path = f.get("path", "")
        include = f.get("include", True)
        reason = f.get("reason", "")
        evidence = f.get("evidence", "")
        body = reason
        if evidence:
            body += f"\n[dim]{evidence}[/dim]"
        if include:
            decision = Text("include", style="bold green")
            path_text = Text(path, style="bold")
        else:
            decision = Text("skip", style="dim")
            path_text = Text(path, style="dim strikethrough")
        table.add_row(path_text, decision, body)

    console.print(Panel(table, title="[bold yellow]Generation Plan[/bold yellow]", border_style="yellow"))

    if architecture_assumptions:
        console.print("[bold dim]Architecture decisions:[/bold dim]")
        for a in architecture_assumptions:
            console.print(f"  [dim]•[/dim] {a}")

    if open_questions:
        console.print("[bold dim]Open questions (will investigate during generation):[/bold dim]")
        for q in open_questions:
            console.print(f"  [yellow]?[/yellow] {q}")

    console.print()


def display_generate_start() -> None:
    console.print()
    console.print(Rule("[bold cyan]Artifact Generation[/bold cyan]", style="cyan"))
    console.print("[dim]Generating deployment artifacts. Each file will be shown for review before writing.[/dim]")
    console.print()


def display_generation_summary(
    files_created: list[str],
    verification_passed: bool,
    verification_command: str,
    notes: str,
) -> None:
    console.print()
    color = "green" if verification_passed else "yellow"
    status_text = "Build passed" if verification_passed else "Build not verified"

    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    table.add_column("key", style="bold dim", width=16)
    table.add_column("value")

    table.add_row("Status", Text(status_text, style=f"bold {color}"))
    if verification_command:
        table.add_row("Verified with", Text(verification_command, style="dim"))
    if files_created:
        table.add_row("Files written", "\n".join(files_created))
    if notes:
        table.add_row("Notes", notes)

    console.print(Panel(table, title="[bold]Generation Complete[/bold]", border_style=color))


def display_verify_start() -> None:
    console.print()
    console.print(Rule("[bold cyan]Artifact Verification[/bold cyan]", style="cyan"))
    console.print("[dim]Checking existing deployment artifacts.[/dim]")
    console.print()


def display_verify_summary(passed: bool, results: list[str], missing: list[str]) -> None:
    console.print()
    color = "green" if passed else "red"
    status_text = "All checks passed" if passed else "Some checks failed"

    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    table.add_column("key", style="bold dim", width=16)
    table.add_column("value")

    table.add_row("Status", Text(status_text, style=f"bold {color}"))
    if results:
        table.add_row("Checks", "\n".join(results))
    if missing:
        table.add_row("Missing", Text("\n".join(f"  • {m}" for m in missing), style="red"))

    console.print(Panel(table, title="[bold]Verification Result[/bold]", border_style=color))


def display_agent_response(text: str) -> None:
    console.print()
    console.print(Rule(style="cyan dim"))
    console.print(Markdown(text))
    console.print(Rule(style="cyan dim"))


def display_dir_tree(file_paths: list[str]) -> None:
    if not file_paths:
        console.print("[dim](no files found)[/dim]")
        return

    tree = Tree("[bold cyan].[/bold cyan]")
    nodes: dict[str, Tree] = {"": tree}

    for path_str in file_paths:
        parts = Path(path_str).parts
        for i in range(len(parts)):
            parent_key = str(Path(*parts[:i])) if i > 0 else ""
            current_key = str(Path(*parts[: i + 1]))
            if current_key not in nodes:
                is_file = i == len(parts) - 1
                label = parts[i] if is_file else f"[bold blue]{parts[i]}[/bold blue]"
                nodes[current_key] = nodes[parent_key].add(label)

    console.print(Panel(tree, title="[bold]Directory Structure[/bold]", border_style="dim"))
    console.print(f"[dim]{len(file_paths)} files[/dim]")
