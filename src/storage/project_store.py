import dataclasses
import json
from datetime import datetime
from pathlib import Path

from src.models.project_state import ProjectState
from src.models.requirements_manifest import QUESTION_INDEX, RequirementsManifest

_PROJECTS_BASE = Path.home() / ".kangl" / "projects"


def project_dir(project_name: str) -> Path:
    return _PROJECTS_BASE / project_name


def load_project_state(project_name: str) -> ProjectState | None:
    state_file = project_dir(project_name) / "project_state.json"
    if not state_file.exists():
        return None
    try:
        data = json.loads(state_file.read_text())
        return ProjectState(**data)
    except (json.JSONDecodeError, TypeError, KeyError):
        return None


def save_project_state(state: ProjectState) -> None:
    dest = project_dir(state.name)
    dest.mkdir(parents=True, exist_ok=True)

    state.updated_at = datetime.now().isoformat()

    (dest / "project_state.json").write_text(
        json.dumps(dataclasses.asdict(state), indent=2)
    )

    if state.dir_structure:
        (dest / "dir_structure.txt").write_text("\n".join(state.dir_structure))

    if state.notes:
        lines = [f"# Notes: {state.name}", ""]
        for key, value in state.notes.items():
            lines += [f"## {key}", "", value, ""]
        (dest / "notes.md").write_text("\n".join(lines))


def save_requirements_manifest(manifest: RequirementsManifest) -> None:
    dest = project_dir(manifest.project_name)
    dest.mkdir(parents=True, exist_ok=True)

    (dest / "requirements_manifest.json").write_text(
        json.dumps(dataclasses.asdict(manifest), indent=2)
    )

    lines = [
        f"# DevOps Analysis: {manifest.project_name}",
        f"Analyzed: {manifest.analyzed_at[:19].replace('T', ' ')}",
        "",
    ]
    for qid, answer in manifest.answers.items():
        num = QUESTION_INDEX.get(qid, "?")
        confidence_marker = {"high": "✓", "medium": "~", "low": "?"}.get(answer.confidence, "")
        lines += [
            f"## Q{num}: {qid}  {confidence_marker}",
            "",
            answer.summary,
            "",
        ]
        if answer.details:
            for k, v in answer.details.items():
                lines.append(f"- **{k}**: {v}")
            lines.append("")
        if answer.gaps:
            lines.append("**Gaps:**")
            for gap in answer.gaps:
                lines.append(f"- {gap}")
            lines.append("")

    if manifest.architecture:
        arch = manifest.architecture
        lines += [
            "## Architecture Recommendation",
            "",
            f"**Strategy:** {arch.deployment_strategy}",
            "",
            arch.recommendation,
            "",
            "**Key considerations:**",
        ]
        for item in arch.key_considerations:
            lines.append(f"- {item}")
        lines += ["", "**Immediate action items:**"]
        for item in arch.immediate_action_items:
            lines.append(f"- {item}")

    (dest / "analysis.md").write_text("\n".join(lines))


def load_requirements_manifest(project_name: str) -> RequirementsManifest | None:
    manifest_file = project_dir(project_name) / "requirements_manifest.json"
    if not manifest_file.exists():
        return None
    try:
        from src.models.requirements_manifest import ArchitectureRecommendation, QuestionAnswer
        data = json.loads(manifest_file.read_text())
        answers = {
            qid: QuestionAnswer(**a)
            for qid, a in data.get("answers", {}).items()
        }
        arch_data = data.get("architecture")
        architecture = ArchitectureRecommendation(**arch_data) if arch_data else None
        return RequirementsManifest(
            project_name=data["project_name"],
            answers=answers,
            architecture=architecture,
            analyzed_at=data.get("analyzed_at", ""),
        )
    except (json.JSONDecodeError, TypeError, KeyError):
        return None
