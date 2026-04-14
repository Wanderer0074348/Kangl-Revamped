from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ProjectState:
    name: str
    repo_path: str
    dir_structure: list[str] = field(default_factory=list)
    detection: dict | None = None
    notes: dict[str, str] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
