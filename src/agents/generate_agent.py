import os
from pathlib import Path

import anthropic
from rich.console import Console

from src.agents.repo_tools import (
    DEFINITIONS,
    STATE_TOOLS,
    WRITE_TOOL_DEFINITIONS,
    WRITE_TOOLS,
    dispatch,
    dispatch_write,
)
from src.models.project_state import ProjectState
from src.models.requirements_manifest import RequirementsManifest
from src.prompts.generate_agent import build_generate_system_prompt, build_verify_system_prompt
from src.terminal.command_approval import prompt_plan_approval, prompt_tool_call_approval
from src.terminal.display import display_generation_plan, display_tool_result
from src.tools.build_runner import execute_run_command
from src.utils.config_loader import chat_model

_console = Console()
_MAX_ITERATIONS = 80

_RUN_COMMAND_TOOL: dict = {
    "name": "run_command",
    "description": (
        "Run a build or validation command in the repository directory. "
        "Use this to verify generated artifacts: docker build, docker-compose config, npm run build, go build, etc. "
        "The user will approve before it runs. stdout and stderr are combined."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "command": {
                "type": "string",
                "description": "Command to run, e.g. 'docker build -t test .' or 'docker-compose config'",
            },
            "timeout": {
                "type": "integer",
                "description": "Timeout in seconds (default 120, max 300)",
            },
        },
        "required": ["command"],
    },
}

_GENERATION_COMPLETE_TOOL: dict = {
    "name": "generation_complete",
    "description": (
        "Signal that artifact generation is complete and verified. "
        "Call this ONLY after the build or validation command exits 0. "
        "Do not call this if any build step failed."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "files_created": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Files created or modified",
            },
            "verification_passed": {
                "type": "boolean",
                "description": "True only if the build/validation command exited 0",
            },
            "verification_command": {
                "type": "string",
                "description": "The command that was run to verify",
            },
            "notes": {
                "type": "string",
                "description": "Any remaining manual steps or caveats",
            },
        },
        "required": ["files_created", "verification_passed"],
    },
}

_VERIFY_COMPLETE_TOOL: dict = {
    "name": "verify_complete",
    "description": "Report the final verification result after running all checks.",
    "input_schema": {
        "type": "object",
        "properties": {
            "passed": {
                "type": "boolean",
                "description": "True if all checks passed",
            },
            "results": {
                "type": "array",
                "items": {"type": "string"},
                "description": "One entry per check: what was checked and whether it passed or failed",
            },
            "missing": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Expected artifacts that were not found",
            },
        },
        "required": ["passed", "results"],
    },
}

_REFLECT_TOOL: dict = {
    "name": "reflect",
    "description": (
        "Before writing any files, propose your generation plan and justify every artifact. "
        "For each file, cite the specific evidence from the manifest or codebase that makes it necessary. "
        "Mark include=false for anything you considered but decided against. "
        "List open questions you still need to investigate. "
        "The user will review this plan and either approve it or give you feedback to revise it. "
        "Do not call write_file or patch_file until reflect has been approved."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "proposed_files": {
                "type": "array",
                "description": "Every artifact you considered, whether or not you plan to generate it",
                "items": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Relative path, e.g. 'Dockerfile'",
                        },
                        "reason": {
                            "type": "string",
                            "description": "One sentence: why this file is needed (or why it's being skipped)",
                        },
                        "evidence": {
                            "type": "string",
                            "description": "Specific evidence from the manifest/codebase, e.g. 'runtime answer: Node 20, package.json confirms'",
                        },
                        "include": {
                            "type": "boolean",
                            "description": "True to generate this file, false to skip it",
                        },
                    },
                    "required": ["path", "reason", "evidence", "include"],
                },
            },
            "open_questions": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Things still unclear that you will investigate before or during generation",
            },
            "architecture_assumptions": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Key architecture decisions you're making and the evidence behind them",
            },
        },
        "required": ["proposed_files"],
    },
}

_BUILD_TOOLS = {"run_command"}


def _handle_run_command(repo_path: Path, tool_input: dict) -> str:
    command = tool_input.get("command", "").strip()
    timeout = tool_input.get("timeout", 120)
    if not command:
        return "Error: command is required"
    result = execute_run_command(repo_path, command, timeout)
    display_tool_result("run_command", result)
    return result


def run_generate(repo_path: Path, state: ProjectState, manifest: RequirementsManifest) -> None:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        _console.print("[red]ANTHROPIC_API_KEY is not set.[/red]")
        return

    from src.terminal.display import display_generate_start, display_generation_summary
    display_generate_start()

    system = build_generate_system_prompt(repo_path, state, manifest)
    client = anthropic.Anthropic(api_key=api_key)
    all_tools = DEFINITIONS + WRITE_TOOL_DEFINITIONS + [_REFLECT_TOOL, _RUN_COMMAND_TOOL, _GENERATION_COMPLETE_TOOL]

    messages: list[dict] = [
        {
            "role": "user",
            "content": (
                "Begin artifact generation. "
                "First, use read tools to gather any information you need, then call reflect to propose your plan. "
                "Do not write any files until reflect has been approved."
            ),
        }
    ]

    for _ in range(_MAX_ITERATIONS):
        response = client.messages.create(
            model=chat_model,
            max_tokens=4096,
            system=system,
            tools=all_tools,
            messages=messages,
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            break

        if response.stop_reason == "tool_use":
            tool_results = []
            done = False

            for block in response.content:
                if block.type != "tool_use":
                    continue

                if block.name == "reflect":
                    inp = block.input
                    display_generation_plan(
                        proposed_files=inp.get("proposed_files", []),
                        open_questions=inp.get("open_questions", []),
                        architecture_assumptions=inp.get("architecture_assumptions", []),
                    )
                    approved, feedback = prompt_plan_approval()
                    if approved:
                        result = (
                            "Plan approved. Proceed with generation in the order listed. "
                            "Remember: only call generation_complete after the build passes."
                        )
                    else:
                        result = f"User rejected this plan. Their feedback: {feedback}. Revise and call reflect again."

                elif block.name == "generation_complete":
                    inp = block.input
                    display_generation_summary(
                        files_created=inp.get("files_created", []),
                        verification_passed=inp.get("verification_passed", False),
                        verification_command=inp.get("verification_command", ""),
                        notes=inp.get("notes", ""),
                    )
                    result = "Generation complete recorded."
                    done = True

                elif block.name in STATE_TOOLS:
                    state.notes[block.input.get("key", "")] = block.input.get("value", "")
                    _console.print(f"  [dim]✓ saved note:[/dim] [cyan]{block.input.get('key', '')}[/cyan]")
                    result = f"Saved note '{block.input.get('key', '')}'."

                elif block.name in WRITE_TOOLS:
                    result = dispatch_write(repo_path, block.name, block.input)

                elif block.name in _BUILD_TOOLS:
                    if prompt_tool_call_approval(block.name, block.input):
                        result = _handle_run_command(repo_path, block.input)
                    else:
                        result = "User declined to run this command."

                elif prompt_tool_call_approval(block.name, block.input):
                    result = dispatch(repo_path, block.name, block.input)
                    display_tool_result(block.name, result)

                else:
                    result = "User declined to run this command."

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result,
                })

            messages.append({"role": "user", "content": tool_results})

            if done:
                break


def run_verify(repo_path: Path, state: ProjectState) -> None:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        _console.print("[red]ANTHROPIC_API_KEY is not set.[/red]")
        return

    from src.terminal.display import display_verify_start, display_verify_summary
    display_verify_start()

    system = build_verify_system_prompt(repo_path, state)
    client = anthropic.Anthropic(api_key=api_key)
    all_tools = DEFINITIONS + [_RUN_COMMAND_TOOL, _VERIFY_COMPLETE_TOOL]

    messages: list[dict] = [
        {
            "role": "user",
            "content": "Run the verification checks.",
        }
    ]

    for _ in range(_MAX_ITERATIONS):
        response = client.messages.create(
            model=chat_model,
            max_tokens=2048,
            system=system,
            tools=all_tools,
            messages=messages,
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            break

        if response.stop_reason == "tool_use":
            tool_results = []
            done = False

            for block in response.content:
                if block.type != "tool_use":
                    continue

                if block.name == "verify_complete":
                    inp = block.input
                    display_verify_summary(
                        passed=inp.get("passed", False),
                        results=inp.get("results", []),
                        missing=inp.get("missing", []),
                    )
                    result = "Verification complete."
                    done = True

                elif block.name in _BUILD_TOOLS:
                    if prompt_tool_call_approval(block.name, block.input):
                        result = _handle_run_command(repo_path, block.input)
                    else:
                        result = "User declined to run this command."

                elif prompt_tool_call_approval(block.name, block.input):
                    result = dispatch(repo_path, block.name, block.input)
                    display_tool_result(block.name, result)

                else:
                    result = "User declined to run this command."

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result,
                })

            messages.append({"role": "user", "content": tool_results})

            if done:
                break
