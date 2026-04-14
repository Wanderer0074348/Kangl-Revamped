from pathlib import Path

from src.agents.adaptive_framework_detector import detect_framework_adaptively
from src.agents.ai_framework_detector import detect_framework_with_ai
from src.models.detection_result import DetectionResult
from src.tools.signature_file_scanner import score_all_signatures_against_repo
from src.utils.config_loader import detector_high_confidence_score_threshold


def detect_repository_type(repo_path: Path) -> DetectionResult:
    candidates = score_all_signatures_against_repo(repo_path)

    if candidates:
        top = candidates[0]
        score_vs_threshold = top.score / detector_high_confidence_score_threshold
        score_vs_max = top.score / max(top.max_possible_score, 1)
        confidence = min(1.0, max(score_vs_threshold, score_vs_max))
        alternatives = [c.signature.name for c in candidates[1:4]]

        return DetectionResult(
            framework=top.signature.name,
            language=top.signature.language,
            category=top.signature.category,
            confidence=confidence,
            evidence=top.evidence,
            package_manager=top.signature.package_manager,
            detection_method="signature",
            alternative_frameworks=alternatives,
        )

    adaptive_result = detect_framework_adaptively(repo_path)
    if adaptive_result:
        return adaptive_result

    ai_result = detect_framework_with_ai(repo_path)
    if ai_result:
        return ai_result

    return DetectionResult(
        framework="Unknown",
        language="Unknown",
        category="unknown",
        confidence=0.0,
        evidence=["No recognizable project structure found"],
        package_manager=None,
        detection_method="none",
        alternative_frameworks=[],
    )
