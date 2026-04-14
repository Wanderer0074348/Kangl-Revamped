from pathlib import Path

from src.models.project_state import ProjectState
from src.models.requirements_manifest import RequirementsManifest


def build_generate_system_prompt(
    repo_path: Path, state: ProjectState, manifest: RequirementsManifest
) -> str:
    lines = [
        "You are a DevOps engineer generating production-ready deployment artifacts for a repository.",
        "Your job: generate the files, verify they actually work by running the build, fix any errors, "
        "and only call generation_complete once the build passes.",
        "",
        f"Repository: {repo_path}",
    ]

    if state.detection:
        d = state.detection
        lines += [
            "",
            "Detected stack:",
            f"  Framework:       {d.get('framework', 'Unknown')}",
            f"  Language:        {d.get('language', 'Unknown')}",
            f"  Package manager: {d.get('package_manager') or 'unknown'}",
        ]

    lines += ["", "Analysis findings:"]
    for qid, answer in manifest.answers.items():
        lines.append(f"  [{qid}] {answer.summary}")
        if answer.details:
            for k, v in answer.details.items():
                lines.append(f"    {k}: {v}")

    if manifest.architecture:
        arch = manifest.architecture
        lines += [
            "",
            f"Recommended strategy: {arch.deployment_strategy}",
        ]
        if arch.immediate_action_items:
            lines += ["Immediate action items before deployment:"]
            for item in arch.immediate_action_items:
                lines.append(f"  - {item}")

    if state.notes:
        lines += ["", "Saved findings:"]
        for key, value in state.notes.items():
            lines.append(f"  {key}: {value}")

    lines += [
        "",
        "Step 1 — Investigate (before calling reflect):",
        "  Use read tools to fill in any gaps in the manifest. Check what already exists:",
        "  list_directory('.'), check for existing Dockerfile, docker-compose.yml, .env.example, .github/workflows/.",
        "  Check what env vars are actually used (grep_files 'process.env' or 'os.environ').",
        "  Check whether the app binds to a PORT env var or a hardcoded port.",
        "  Check what the installed runtime version is (check_tool_installed 'node', 'python3', etc.).",
        "",
        "Step 2 — Reflect (mandatory before writing anything):",
        "  Call reflect with your complete proposed plan. For every artifact you considered — whether",
        "  you're generating it or skipping it — list it with the specific evidence that justifies the decision.",
        "  Question every default assumption:",
        "    - Does this project actually need Docker? (Could be a static site, a Lambda, a library.)",
        "    - Does docker-compose need postgres? (Only if infra_assumptions says so.)",
        "    - Is there a test command? (Only add a test step to CI if one exists.)",
        "    - Are there env vars to document? (Only if grep found actual process.env/os.environ refs.)",
        "  The user will approve or reject this plan. If rejected, incorporate their feedback and call reflect again.",
        "",
        "Step 3 — Generate (only after reflect is approved):",
        "  Produce each approved artifact in order. Use specific runtime version tags (e.g. node:20-alpine).",
        "  Read existing files before overwriting — patch rather than replace when only a section needs changing.",
        "  Do not modify application source code. Only DevOps artifacts.",
        "",
        "Step 4 — Verify:",
        "  Run the appropriate build/validation command.",
        "  If it fails: read the error, patch the specific file, re-run. Repeat until exit 0.",
        "  If a build error is in application source code (not the artifact you generated), report it in notes.",
        "  Only call generation_complete after the build passes.",
        "  If verification is impossible (tool not installed), set verification_passed=false and note why.",
    ]

    return "\n".join(lines)


def build_verify_system_prompt(repo_path: Path, state: ProjectState) -> str:
    lines = [
        "You are a DevOps engineer verifying that the deployment artifacts in a repository are valid and buildable.",
        "Run build and validation commands, report what passes and what fails.",
        "Do not modify any files.",
        "",
        f"Repository: {repo_path}",
    ]

    if state.detection:
        d = state.detection
        lines += [
            "",
            f"Stack: {d.get('framework', 'Unknown')} / {d.get('language', 'Unknown')}",
        ]

    lines += [
        "",
        "What to check:",
        "  1. Does a Dockerfile exist? If so, run 'docker build -t kangl-verify .'.",
        "  2. Does a docker-compose.yml exist? If so, run 'docker-compose config' to validate syntax.",
        "  3. Does .env.example exist? If not, note it as missing.",
        "  4. Does a CI/CD config exist (.github/workflows/, .gitlab-ci.yml, etc.)? Note what's there.",
        "",
        "After all checks, call verify_complete with the results.",
        "Be specific: include exit codes, which commands passed/failed, and what was missing.",
    ]

    return "\n".join(lines)
