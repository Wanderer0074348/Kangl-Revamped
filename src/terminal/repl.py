import dataclasses
from pathlib import Path

from rich.prompt import Prompt

from src.agents.chat_agent import send_message
from src.agents.devops_analyzer import run_analysis
from src.agents.generate_agent import run_generate, run_verify
from src.models.project_state import ProjectState
from src.pipeline.repository_type_detector import detect_repository_type
from src.storage.project_store import (
    load_project_state,
    load_requirements_manifest,
    project_dir,
    save_project_state,
    save_requirements_manifest,
)
from src.terminal.display import (
    console,
    display_agent_response,
    display_detection_result,
    display_dir_tree,
    display_help,
    display_project_info,
    display_repl_header,
)
from src.tools.signature_file_scanner import list_all_repo_files


def run_repl(repo_path: Path) -> None:
    project_name = repo_path.name
    existing = load_project_state(project_name)
    state = existing or ProjectState(name=project_name, repo_path=str(repo_path))
    history: list[dict] = []

    display_repl_header(project_name, repo_path, is_new=existing is None)

    while True:
        try:
            raw = Prompt.ask(f"\n[bold cyan]kangl[/bold cyan][dim]({project_name})[/dim]")
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Goodbye.[/dim]")
            break

        raw = raw.strip()
        if not raw:
            continue

        if raw.startswith("/"):
            try:
                state = _handle_command(raw, repo_path, state)
            except SystemExit:
                console.print("[dim]Goodbye.[/dim]")
                break
        else:
            notes_before = len(state.notes)
            response_text, history, state = send_message(raw, repo_path, state, history)
            display_agent_response(response_text)
            if len(state.notes) != notes_before:
                save_project_state(state)
                console.print(f"[dim]Notes saved to {project_dir(state.name)}[/dim]")


def _handle_command(raw: str, repo_path: Path, state: ProjectState) -> ProjectState:
    cmd = raw.strip().split()[0].lower()

    if cmd == "/detect":
        result = detect_repository_type(repo_path)
        display_detection_result(result)
        state.detection = dataclasses.asdict(result)
        save_project_state(state)
        console.print(f"[dim]Saved to {project_dir(state.name)}[/dim]")

    elif cmd == "/analyze":
        manifest = run_analysis(repo_path, state)
        if manifest:
            save_requirements_manifest(manifest)
            if manifest.architecture:
                state.notes["architecture_strategy"] = manifest.architecture.deployment_strategy
            save_project_state(state)
            console.print(f"[dim]Analysis saved to {project_dir(state.name)}[/dim]")

    elif cmd == "/generate":
        manifest = load_requirements_manifest(state.name)
        if not manifest:
            console.print("[yellow]No analysis found. Run [bold]/analyze[/bold] first.[/yellow]")
        else:
            run_generate(repo_path, state, manifest)
            save_project_state(state)

    elif cmd == "/verify":
        run_verify(repo_path, state)

    elif cmd == "/scan":
        file_paths = list_all_repo_files(repo_path)
        state.dir_structure = file_paths
        save_project_state(state)
        display_dir_tree(file_paths)
        console.print(f"[dim]Saved to {project_dir(state.name)}[/dim]")

    elif cmd == "/info":
        display_project_info(state)

    elif cmd == "/help":
        display_help()

    elif cmd in ("/exit", "/quit", "/q"):
        raise SystemExit(0)

    else:
        console.print(f"[red]Unknown command:[/red] {cmd}  →  type [cyan]/help[/cyan]")

    return state
