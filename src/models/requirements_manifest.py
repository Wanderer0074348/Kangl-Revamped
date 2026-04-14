from dataclasses import dataclass, field
from datetime import datetime

DEVOPS_QUESTIONS: list[tuple[str, str]] = [
    (
        "runtime",
        "What is the exact runtime environment? "
        "(language and framework version, package manager, lockfile present)",
    ),
    (
        "run_requirements",
        "What does this application need to run? "
        "(env vars — check .env.example, source for process.env/os.environ; ports; external services; volumes)",
    ),
    (
        "containerizability",
        "Is this application containerizable as-is? "
        "(does it bind to PORT env var or a hardcoded port; does it write to local filesystem; "
        "is there an existing health or readiness endpoint)",
    ),
    (
        "build_output",
        "What does the build produce and how is it served? "
        "(build command; output type: static assets / server process / hybrid; start command; output directory)",
    ),
    (
        "health",
        "What does a healthy running instance look like? "
        "(health check route; approximate startup time; readiness signal)",
    ),
    (
        "infra_assumptions",
        "What infrastructure does this application assume exists? "
        "(database engine; cache; message queue; object storage; third-party APIs or services)",
    ),
]

QUESTION_INDEX: dict[str, int] = {qid: i + 1 for i, (qid, _) in enumerate(DEVOPS_QUESTIONS)}
QUESTION_TEXT: dict[str, str] = {qid: text for qid, text in DEVOPS_QUESTIONS}


@dataclass
class QuestionAnswer:
    question_id: str
    summary: str
    details: dict
    confidence: str
    gaps: list[str] = field(default_factory=list)


@dataclass
class ArchitectureRecommendation:
    recommendation: str
    deployment_strategy: str
    key_considerations: list[str]
    immediate_action_items: list[str]


@dataclass
class RequirementsManifest:
    project_name: str
    answers: dict[str, QuestionAnswer] = field(default_factory=dict)
    architecture: ArchitectureRecommendation | None = None
    analyzed_at: str = field(default_factory=lambda: datetime.now().isoformat())
