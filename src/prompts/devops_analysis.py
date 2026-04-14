from pathlib import Path

from src.models.project_state import ProjectState
from src.models.requirements_manifest import DEVOPS_QUESTIONS


def build_analysis_system_prompt(repo_path: Path, state: ProjectState) -> str:
    lines = [
        "You are a senior DevOps engineer performing a structured requirements analysis on a repository.",
        "Your goal is to answer 6 specific questions in order, then produce an architecture recommendation.",
        "",
        f"Repository: {repo_path}",
    ]

    if state.detection:
        d = state.detection
        lines += [
            "",
            "Already known from detection:",
            f"  Framework:       {d.get('framework', 'Unknown')}",
            f"  Language:        {d.get('language', 'Unknown')}",
            f"  Package manager: {d.get('package_manager') or 'unknown'}",
        ]

    if state.notes:
        lines += ["", "Saved findings (use these, avoid re-running commands for things already known):"]
        for key, value in state.notes.items():
            lines.append(f"  {key}: {value}")

    lines += ["", "Answer these questions in order:"]
    for i, (qid, question) in enumerate(DEVOPS_QUESTIONS, 1):
        lines.append(f"  Q{i} ({qid}): {question}")

    lines += [
        "",
        "For each question:",
        "  1. Use list_directory, read_file, find_files, grep_files to gather evidence.",
        "  2. Call record_answer once you have enough information. Be specific — include actual values found.",
        "  3. Proceed to the next question.",
        "",
        "After all 6 questions, call record_architecture_recommendation with your synthesis.",
        "Base the recommendation on what you actually found, not generic advice.",
        "",
        "Confidence levels:",
        "  high   — you found definitive evidence (e.g. read the file, found the value)",
        "  medium — you inferred from indirect evidence",
        "  low    — you could not find clear evidence and are making an assumption",
    ]

    return "\n".join(lines)
