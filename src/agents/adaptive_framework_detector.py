import json
import os
from pathlib import Path

import anthropic
from rich.console import Console

from src.agents.repo_tools import DEFINITIONS, dispatch
from src.models.detection_result import DetectionResult
from src.prompts.framework_detection import ADAPTIVE_SYSTEM_PROMPT
from src.terminal.command_approval import prompt_tool_call_approval
from src.utils.config_loader import ai_model

_console = Console()
_MAX_TOOL_ITERATIONS = 10


def detect_framework_adaptively(repo_path: Path) -> DetectionResult | None:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None

    _console.print()
    _console.print("[dim]Signature scan found nothing — switching to AI-guided exploration.[/dim]")
    _console.print("[dim]You will be asked to approve each command before it runs.[/dim]")

    client = anthropic.Anthropic(api_key=api_key)
    messages: list[dict] = [
        {
            "role": "user",
            "content": (
                f"Analyze the repository at '{repo_path}'. "
                "Use the tools to explore its structure and identify the framework. "
                "Start with list_directory on '.'."
            ),
        }
    ]

    for _ in range(_MAX_TOOL_ITERATIONS):
        response = client.messages.create(
            model=ai_model,
            max_tokens=1024,
            system=ADAPTIVE_SYSTEM_PROMPT,
            tools=DEFINITIONS,
            messages=messages,
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            for block in response.content:
                if hasattr(block, "text"):
                    try:
                        data = json.loads(block.text.strip())
                        return DetectionResult(
                            framework=str(data.get("framework", "Unknown")),
                            language=str(data.get("language", "Unknown")),
                            category=str(data.get("category", "unknown")),
                            confidence=float(data.get("confidence", 0.5)),
                            evidence=list(data.get("evidence", [])),
                            package_manager=data.get("package_manager") or None,
                            detection_method="ai-adaptive",
                            alternative_frameworks=[],
                        )
                    except (json.JSONDecodeError, KeyError, ValueError):
                        return None
            return None

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    if prompt_tool_call_approval(block.name, block.input):
                        result = dispatch(repo_path, block.name, block.input)
                    else:
                        result = "User declined to run this command."
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    })
            messages.append({"role": "user", "content": tool_results})

    return None
