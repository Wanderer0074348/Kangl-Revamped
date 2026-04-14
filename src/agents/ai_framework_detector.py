import json
import os
from pathlib import Path

import anthropic

from src.models.detection_result import DetectionResult
from src.prompts.framework_detection import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE
from src.utils.config_loader import (
    ai_key_config_files,
    ai_max_config_file_bytes,
    ai_max_tokens,
    ai_model,
)


def _build_root_directory_listing(repo_path: Path) -> str:
    lines: list[str] = []
    try:
        for entry in sorted(repo_path.iterdir()):
            if entry.name.startswith("."):
                continue
            prefix = "[dir] " if entry.is_dir() else "[file]"
            lines.append(f"  {prefix} {entry.name}")
    except PermissionError:
        pass
    return "\n".join(lines) or "(empty directory)"


def _read_key_config_file_contents(repo_path: Path) -> str:
    sections: list[str] = []
    for filename in ai_key_config_files:
        file_path = repo_path / filename
        if file_path.is_file():
            try:
                content = file_path.read_bytes()[:ai_max_config_file_bytes].decode("utf-8", errors="replace")
                sections.append(f"--- {filename} ---\n{content.strip()}")
            except OSError:
                pass
    return "\n\n".join(sections) if sections else "(no key config files found)"


def detect_framework_with_ai(repo_path: Path) -> DetectionResult | None:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None

    root_listing = _build_root_directory_listing(repo_path)
    config_contents = _read_key_config_file_contents(repo_path)

    user_message = USER_PROMPT_TEMPLATE.format(
        root_listing=root_listing,
        config_file_contents=config_contents,
    )

    client = anthropic.Anthropic(api_key=api_key)
    response = client.messages.create(
        model=ai_model,
        max_tokens=ai_max_tokens,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    raw_text = response.content[0].text.strip()

    try:
        data = json.loads(raw_text)
        return DetectionResult(
            framework=str(data.get("framework", "Unknown")),
            language=str(data.get("language", "Unknown")),
            category=str(data.get("category", "unknown")),
            confidence=float(data.get("confidence", 0.5)),
            evidence=list(data.get("evidence", [])),
            package_manager=data.get("package_manager") or None,
            detection_method="ai",
            alternative_frameworks=[],
        )
    except (json.JSONDecodeError, KeyError, ValueError):
        return None
