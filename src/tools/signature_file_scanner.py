import re
from dataclasses import dataclass
from pathlib import Path

from src.utils.config_loader import scanner_max_file_read_bytes, scanner_max_scan_depth
from src.tools.framework_signatures import ALL_SIGNATURES, FrameworkSignature


@dataclass
class ScoredCandidate:
    signature: FrameworkSignature
    score: int
    max_possible_score: int
    evidence: list[str]


def _collect_repo_paths(repo_path: Path) -> tuple[set[str], set[str], set[str]]:
    root_files: set[str] = set()
    all_relative_paths: set[str] = set()
    all_dirs: set[str] = set()

    def walk(current: Path, depth: int) -> None:
        if depth > scanner_max_scan_depth:
            return
        try:
            for entry in current.iterdir():
                if entry.name.startswith("."):
                    continue
                if entry.is_symlink():
                    continue
                rel = str(entry.relative_to(repo_path))
                if entry.is_dir():
                    all_dirs.add(entry.name)
                    all_dirs.add(rel)
                    walk(entry, depth + 1)
                elif entry.is_file():
                    all_relative_paths.add(rel)
                    if depth == 0:
                        root_files.add(entry.name)
        except PermissionError:
            pass

    walk(repo_path, 0)
    return root_files, all_relative_paths, all_dirs


def _read_file_head(repo_path: Path, relative_path: str) -> str | None:
    full_path = repo_path / relative_path
    if not full_path.is_file():
        return None
    try:
        return full_path.read_bytes()[:scanner_max_file_read_bytes].decode("utf-8", errors="replace")
    except OSError:
        return None


def _resolve_rule_filename_to_repo_files(
    rule_filename: str,
    root_files: set[str],
    all_relative_paths: set[str],
) -> list[str]:
    if rule_filename.startswith("*."):
        ext = rule_filename[1:]
        return [f for f in root_files if f.endswith(ext)]
    if "/" in rule_filename:
        return [rule_filename] if rule_filename in all_relative_paths else []
    return [rule_filename] if rule_filename in root_files else []


def _compute_max_possible_score(sig: FrameworkSignature) -> int:
    return (
        sum(r.score for r in sig.file_exists)
        + sum(r.score for r in sig.directories)
        + sum(r.score for r in sig.file_content)
    )


def list_all_repo_files(repo_path: Path) -> list[str]:
    _, all_relative_paths, _ = _collect_repo_paths(repo_path)
    return sorted(all_relative_paths)


def score_all_signatures_against_repo(repo_path: Path) -> list[ScoredCandidate]:
    root_files, all_relative_paths, all_dirs = _collect_repo_paths(repo_path)
    content_cache: dict[str, str | None] = {}

    def read_cached(filename: str) -> str | None:
        if filename not in content_cache:
            content_cache[filename] = _read_file_head(repo_path, filename)
        return content_cache[filename]

    candidates: list[ScoredCandidate] = []

    for sig in ALL_SIGNATURES:
        if sig.qualifying_files:
            qualifying_match = any(
                _resolve_rule_filename_to_repo_files(qf, root_files, all_relative_paths)
                for qf in sig.qualifying_files
            )
            if not qualifying_match:
                continue

        if sig.required_files:
            if not all(rf in root_files for rf in sig.required_files):
                continue

        score = 0
        evidence: list[str] = []

        for rule in sig.file_exists:
            matched = _resolve_rule_filename_to_repo_files(rule.filename, root_files, all_relative_paths)
            if matched:
                score += rule.score
                evidence.append(f"Found {matched[0]}")

        for rule in sig.directories:
            if rule.path in all_dirs:
                score += rule.score
                evidence.append(f"Found directory {rule.path}/")

        for rule in sig.file_content:
            matched_files = _resolve_rule_filename_to_repo_files(rule.filename, root_files, all_relative_paths)
            for filename in matched_files:
                content = read_cached(filename)
                if content and re.search(rule.regex_pattern, content, re.MULTILINE):
                    score += rule.score
                    evidence.append(f"{filename} contains /{rule.regex_pattern[:60]}/")
                    break

        if score >= sig.required_score:
            candidates.append(
                ScoredCandidate(
                    signature=sig,
                    score=score,
                    max_possible_score=_compute_max_possible_score(sig),
                    evidence=evidence,
                )
            )

    return sorted(candidates, key=lambda c: c.score, reverse=True)
