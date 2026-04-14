from dataclasses import dataclass


@dataclass
class DetectionResult:
    framework: str
    language: str
    category: str
    confidence: float
    evidence: list[str]
    package_manager: str | None
    detection_method: str
    alternative_frameworks: list[str]
