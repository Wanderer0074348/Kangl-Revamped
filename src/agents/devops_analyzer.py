import os
from pathlib import Path

import anthropic
from rich.console import Console

from src.agents.repo_tools import DEFINITIONS, STATE_TOOLS, dispatch
from src.models.project_state import ProjectState
from src.models.requirements_manifest import (
    ArchitectureRecommendation,
    DEVOPS_QUESTIONS,
    QUESTION_INDEX,
    QuestionAnswer,
    RequirementsManifest,
)
from src.prompts.devops_analysis import build_analysis_system_prompt
from src.terminal.command_approval import prompt_tool_call_approval
from src.utils.config_loader import chat_model

_console = Console()
_MAX_ITERATIONS = 60

_RECORDING_TOOLS: list[dict] = [
    {
        "name": "record_answer",
        "description": (
            "Record your answer to a DevOps question after gathering sufficient evidence. "
            "Call this once per question when you have enough information."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "question_id": {
                    "type": "string",
                    "description": "The question identifier: runtime, run_requirements, containerizability, build_output, health, or infra_assumptions",
                },
                "summary": {
                    "type": "string",
                    "description": "Concise 1-2 sentence answer with specific values found (versions, commands, ports, etc.)",
                },
                "details": {
                    "type": "object",
                    "description": "Structured key-value breakdown of the findings for this question",
                },
                "confidence": {
                    "type": "string",
                    "enum": ["high", "medium", "low"],
                    "description": "How confident you are: high = found definitive evidence, medium = inferred, low = assumption",
                },
                "gaps": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Things you could not determine and why",
                },
            },
            "required": ["question_id", "summary", "details", "confidence"],
        },
    },
    {
        "name": "record_architecture_recommendation",
        "description": (
            "Record the final DevOps architecture recommendation after all 6 questions have been answered. "
            "Call this once, after record_answer has been called for all questions."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "recommendation": {
                    "type": "string",
                    "description": "Full architecture recommendation in markdown. Cover containerization approach, deployment platform, CI/CD, and any blockers to address first.",
                },
                "deployment_strategy": {
                    "type": "string",
                    "description": "One-line summary of the recommended deployment approach, e.g. 'Dockerized Next.js on ECS Fargate behind ALB'",
                },
                "key_considerations": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Important factors that shaped this recommendation",
                },
                "immediate_action_items": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Ordered list of concrete next steps before deployment is possible",
                },
            },
            "required": ["recommendation", "deployment_strategy", "key_considerations", "immediate_action_items"],
        },
    },
]

_ALL_TOOLS = DEFINITIONS + _RECORDING_TOOLS


def _handle_record_answer(
    tool_input: dict,
    manifest: RequirementsManifest,
) -> tuple[str, RequirementsManifest]:
    qid = tool_input.get("question_id", "").strip()
    if qid not in QUESTION_INDEX:
        return f"Unknown question_id '{qid}'.", manifest

    answer = QuestionAnswer(
        question_id=qid,
        summary=tool_input.get("summary", ""),
        details=tool_input.get("details", {}),
        confidence=tool_input.get("confidence", "low"),
        gaps=tool_input.get("gaps", []),
    )
    manifest.answers[qid] = answer

    from src.terminal.display import display_question_answer
    display_question_answer(answer, QUESTION_INDEX[qid], len(DEVOPS_QUESTIONS))

    return f"Answer for '{qid}' recorded.", manifest


def _handle_record_recommendation(
    tool_input: dict,
    manifest: RequirementsManifest,
) -> tuple[str, RequirementsManifest]:
    rec = ArchitectureRecommendation(
        recommendation=tool_input.get("recommendation", ""),
        deployment_strategy=tool_input.get("deployment_strategy", ""),
        key_considerations=tool_input.get("key_considerations", []),
        immediate_action_items=tool_input.get("immediate_action_items", []),
    )
    manifest.architecture = rec

    from src.terminal.display import display_architecture_recommendation
    display_architecture_recommendation(rec)

    return "Architecture recommendation recorded.", manifest


def run_analysis(repo_path: Path, state: ProjectState) -> RequirementsManifest | None:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        _console.print("[red]ANTHROPIC_API_KEY is not set.[/red]")
        return None

    from src.terminal.display import display_analysis_start
    display_analysis_start()

    manifest = RequirementsManifest(project_name=state.name)
    system = build_analysis_system_prompt(repo_path, state)
    client = anthropic.Anthropic(api_key=api_key)

    messages: list[dict] = [
        {
            "role": "user",
            "content": "Begin the DevOps requirements analysis. Start with Q1 (runtime).",
        }
    ]

    analysis_complete = False

    for _ in range(_MAX_ITERATIONS):
        response = client.messages.create(
            model=chat_model,
            max_tokens=2048,
            system=system,
            tools=_ALL_TOOLS,
            messages=messages,
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            break

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue

                if block.name == "record_answer":
                    result, manifest = _handle_record_answer(block.input, manifest)

                elif block.name == "record_architecture_recommendation":
                    result, manifest = _handle_record_recommendation(block.input, manifest)
                    analysis_complete = True

                elif block.name in STATE_TOOLS:
                    state.notes[block.input.get("key", "")] = block.input.get("value", "")
                    _console.print(f"  [dim]✓ saved note:[/dim] [cyan]{block.input.get('key', '')}[/cyan]")
                    result = f"Saved note '{block.input.get('key', '')}'."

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

            if analysis_complete:
                break

    return manifest
