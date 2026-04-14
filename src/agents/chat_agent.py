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
from src.prompts.chat_agent import build_chat_system_prompt
from src.terminal.command_approval import prompt_tool_call_approval
from src.utils.config_loader import chat_model

_console = Console()
_MAX_TOOL_ITERATIONS = 15


def _handle_state_tool(tool_name: str, tool_input: dict, state: ProjectState) -> tuple[str, ProjectState]:
    if tool_name == "save_note":
        key = tool_input.get("key", "").strip()
        value = tool_input.get("value", "").strip()
        if key and value:
            state.notes[key] = value
            _console.print(f"  [dim]✓ saved note:[/dim] [cyan]{key}[/cyan]")
            return f"Saved note '{key}'.", state
        return "Error: key and value are required.", state
    return f"Unknown state tool: {tool_name}", state


def send_message(
    user_message: str,
    repo_path: Path,
    state: ProjectState,
    history: list[dict],
) -> tuple[str, list[dict], ProjectState]:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return "ANTHROPIC_API_KEY is not set.", history, state

    system = build_chat_system_prompt(repo_path, state)
    client = anthropic.Anthropic(api_key=api_key)

    messages = history + [{"role": "user", "content": user_message}]

    for _ in range(_MAX_TOOL_ITERATIONS):
        response = client.messages.create(
            model=chat_model,
            max_tokens=4096,
            system=system,
            tools=DEFINITIONS + WRITE_TOOL_DEFINITIONS,
            messages=messages,
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            text = next((b.text for b in response.content if hasattr(b, "text")), "")
            return text, messages, state

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue

                if block.name in STATE_TOOLS:
                    result, state = _handle_state_tool(block.name, block.input, state)
                elif block.name in WRITE_TOOLS:
                    result = dispatch_write(repo_path, block.name, block.input)
                elif prompt_tool_call_approval(block.name, block.input):
                    result = dispatch(repo_path, block.name, block.input)
                    from src.terminal.display import display_tool_result
                    display_tool_result(block.name, result)
                else:
                    result = "User declined to run this command."

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result,
                })
            messages.append({"role": "user", "content": tool_results})

    return "Reached maximum tool iterations without a final response.", messages, state
