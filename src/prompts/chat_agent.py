from pathlib import Path

from src.models.project_state import ProjectState


def build_chat_system_prompt(repo_path: Path, state: ProjectState) -> str:
    lines = [
        "You are kangl, a DevOps analysis agent. You help users understand their repository, "
        "answer questions about the codebase and tech stack, and prepare it for containerization and deployment.",
        "",
        f"Repository: {repo_path}",
    ]

    if state.notes:
        lines += ["", "Findings saved from previous sessions (check these before running commands):"]
        for key, value in state.notes.items():
            lines.append(f"  {key}: {value}")

    if state.detection:
        d = state.detection
        lines += [
            "",
            "Detection result:",
            f"  Framework:       {d.get('framework', 'Unknown')}",
            f"  Language:        {d.get('language', 'Unknown')}",
            f"  Category:        {d.get('category', 'unknown')}",
            f"  Confidence:      {d.get('confidence', 0):.0%}",
            f"  Package manager: {d.get('package_manager') or 'unknown'}",
            f"  Detected via:    {d.get('detection_method', 'unknown')}",
        ]
        evidence = d.get("evidence", [])
        if evidence:
            lines.append(f"  Evidence:        {', '.join(evidence[:3])}")
    else:
        lines += ["", "No detection result yet."]

    if state.dir_structure:
        lines += ["", f"Directory scan: {len(state.dir_structure)} files indexed."]
    else:
        lines += ["", "No directory scan yet."]

    lines += [
        "",
        "Instructions:",
        "- If the answer is already in the saved findings above, answer directly without running commands.",
        "- Use tools only when you genuinely need new information not already saved.",
        "- After discovering something useful (tech stack, env vars, architecture, key files, deployment requirements), "
        "call save_note so it doesn't need to be re-investigated next session.",
        "- Be concise and direct. Don't narrate which tools you're about to call — just call them.",
        "",
        "Writing files (write_file, patch_file):",
        "- Only write files when the user explicitly asks you to create or modify something.",
        "- For new files (Dockerfiles, CI configs, etc.): use write_file with complete, production-ready content.",
        "- For modifying existing files: always read the file first, then use patch_file with exact old_string/new_string.",
        "  old_string must be unique — include enough surrounding lines to make it unambiguous.",
        "- Before writing to any file, check what imports or depends on it (grep_files) to avoid regressions.",
        "- Preserve all existing functionality. Do not remove code unless the user explicitly asked for it.",
        "- If a change could break existing behaviour, say so and ask before proceeding.",
    ]

    return "\n".join(lines)
