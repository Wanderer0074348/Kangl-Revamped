import subprocess
import time
from pathlib import Path

_ALLOWED_COMMANDS = {
    "docker", "docker-compose",
    "npm", "npx", "yarn", "pnpm", "bun",
    "pip", "pip3", "python", "python3", "uv",
    "cargo", "go", "gradle", "./gradlew",
    "mvn", "./mvnw", "make",
    "node", "deno",
    "terraform", "pulumi",
}

_MAX_OUTPUT_LINES = 120
_DEFAULT_TIMEOUT = 120


def execute_run_command(repo_path: Path, command: str, timeout: int = _DEFAULT_TIMEOUT) -> str:
    parts = command.strip().split()
    if not parts:
        return "Error: empty command"

    if parts[0] not in _ALLOWED_COMMANDS:
        return (
            f"Error: '{parts[0]}' is not an allowed command. "
            f"Allowed: {', '.join(sorted(_ALLOWED_COMMANDS))}"
        )

    timeout = min(max(10, timeout), 300)
    lines: list[str] = []

    try:
        with subprocess.Popen(
            parts,
            cwd=repo_path,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        ) as proc:
            start = time.monotonic()
            for line in proc.stdout:
                if time.monotonic() - start > timeout:
                    proc.kill()
                    lines.append(f"[timed out after {timeout}s]")
                    break
                lines.append(line.rstrip())
            proc.wait()
            returncode = proc.returncode
    except FileNotFoundError:
        return f"Error: '{parts[0]}' not found — is it installed?"
    except OSError as e:
        return f"Error: {e}"

    visible = lines[:_MAX_OUTPUT_LINES]
    if len(lines) > _MAX_OUTPUT_LINES:
        visible.append(f"[… {len(lines) - _MAX_OUTPUT_LINES} more lines truncated]")

    output = "\n".join(visible)
    status = "✓ exit 0" if returncode == 0 else f"✗ exit {returncode}"
    return f"{status}\n\n{output}" if output.strip() else status
